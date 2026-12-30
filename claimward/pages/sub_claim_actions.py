"""Subcontractor claim quantities, deductions, submission, and certification."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any, cast

from .. import importing
from ..domain import from_jsonable, to_jsonable
from ..field_names import noncanonical_numbered_field_error, numbered_field
from ..money import ZERO, Rounding, fmt, fmt_qty, parse_decimal
from ..store_contracts import reason_too_long
from .common import PageHost, Response, _first, error_page, redirect


def over_allocation_lines(
    store: Any, sub: dict[str, Any], result: dict[str, Any]
) -> list[tuple[str, Decimal, Decimal]]:
    """Main items where cumulative sub certified would pass the owner.

    Per main item: every subcontractor's already-certified quantity
    plus this claim's certified quantity, against the main claim's
    certified cumulative. Returns (main item code, sub cumulative,
    owner certified cumulative) for each item that would go above.
    """
    _, per_item = store.previous_position(sub["contract_id"])
    allocated: dict[str, Decimal] = {}
    for other_sub in store.list_subcontracts(sub["contract_id"]):
        for other in store.list_sub_claims(other_sub["id"]):
            if other["status"] != "certified":
                continue
            snap = from_jsonable(json.loads(other["snapshot_json"]))
            for line in snap["lines"]:
                allocated[line["main_item_code"]] = allocated.get(line["main_item_code"], ZERO) + Decimal(
                    line["certified_qty"]
                )
    over: list[tuple[str, Decimal, Decimal]] = []
    for line in result["lines"]:
        main_code = line["main_item_code"]
        main_cum = per_item.get(main_code, {}).get("cum_qty", ZERO)
        new_alloc = allocated.get(main_code, ZERO) + line["certified_qty"]
        if new_alloc > main_cum:
            over.append((main_code, new_alloc, main_cum))
    return over


def over_allocation_warning(main_code: str, sub_cum: Decimal, owner_cum: Decimal) -> str:
    """Warning naming both quantities, Arabic and English."""
    return (
        f"تحذير: بند {main_code} — الكمية التراكمية للباطن هتبقى "
        f"{fmt_qty(sub_cum)}، فوق الكمية التراكمية المعتمدة من المالك "
        f"{fmt_qty(owner_cum)}، بزيادة {fmt_qty(sub_cum - owner_cum)} — "
        f"warning: main item {main_code} subcontractor cumulative "
        f"quantity would be {fmt_qty(sub_cum)}, above the owner "
        f"certified cumulative quantity {fmt_qty(owner_cum)}, "
        f"excess {fmt_qty(sub_cum - owner_cum)}"
    )


class SubClaimActionsMixin(PageHost):
    def sub_quantities(self, claim_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        if claim["status"] != "draft":
            return error_page(
                ["رفض — كميات مستخلص الباطن تتكتب في المسودة بس. quantities are entered only on a draft sub-claim"],
                f"/subclaims/{claim_id}",
            )
        quantities: dict[int, tuple[Decimal, str]] = {}
        errors: list[str] = []
        items = self.store.list_sub_items(claim["subcontract_id"])
        known_ids = {str(item["id"]) for item in items}
        # A quantity/sheet field for an item that is not on this
        # subcontract (qty_999385=7), or under a noncanonical
        # spelling of a real one (qty_01, sheet_١), must never
        # vanish silently, the same guard the main claim form has.
        # A blank such field entered nothing, so it stays harmless.
        # Ids compare as text, so a 5000-digit field is refused by
        # name instead of crashing int() conversion.
        for field in sorted(form):
            parsed = numbered_field(field, ("qty", "sheet"))
            if parsed is None:
                continue
            entered = _first(form, field).strip()
            spelling_error = noncanonical_numbered_field_error(field, entered, ("qty", "sheet"), "quantity")
            if spelling_error:
                errors.append(spelling_error)
                continue
            if not entered or parsed[1] in known_ids:
                continue
            errors.append(
                f"خانة {field} فيها قيمة {entered} لبند "
                f"{parsed[1]}، والبند ده مش موجود في تعاقد "
                f"الباطن ده — quantity field {field}={entered} "
                f"names item {parsed[1]}, which does not "
                "exist on this subcontract; the quantity would "
                "vanish unnamed. Nothing was saved."
            )
        for item in items:
            raw = _first(form, f"qty_{item['id']}").strip()
            if not raw:
                errors.append(
                    f"{item['code']}: الكمية المقاسة مطلوبة والخانة الفاضية ما بتتملاش من البرنامج — "
                    "measured quantity required, empty is never filled"
                )
                continue
            try:
                qty = parse_decimal(raw, item["code"])
                if qty < 0:
                    errors.append(f"{item['code']}: الكمية ما تكونش سالبة — quantity cannot be negative")
                quantities[item["id"]] = (qty, _first(form, f"sheet_{item['id']}"))
            except ValueError as exc:
                errors.append(str(exc))
        penalty_raw = _first(form, "delay_damages_amount").strip()
        penalty = None
        if penalty_raw:
            try:
                penalty = parse_decimal(penalty_raw, "delay_damages_amount")
                if penalty < 0:
                    errors.append("غرامة التأخير ماينفعش تكون سالبة — delay damages cannot be negative")
            except ValueError as exc:
                errors.append(str(exc))
        if errors:
            return error_page(errors, f"/subclaims/{claim_id}")
        try:
            self.store.set_sub_quantities(claim_id, quantities)
            if penalty is not None:
                self.store.set_sub_claim_delay_damages(claim_id, penalty)
        except ValueError as exc:
            return error_page([str(exc)], f"/subclaims/{claim_id}")
        return redirect(f"/subclaims/{claim_id}")

    def sub_deduction(self, claim_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        if claim["status"] not in ("draft", "submitted"):
            return error_page(
                ["رفض — خصم مستخلص الباطن قبل الاعتماد بس. a deduction is recorded only before certification"],
                f"/subclaims/{claim_id}",
            )
        errors: list[str] = []
        fields: dict[str, Any] = {}
        for name in ("kind", "item_code", "reason", "notice_date", "remedial_action", "reference"):
            fields[name] = _first(form, name).strip()
        for name in ("kind", "reason", "notice_date", "remedial_action", "reference"):
            if not fields[name]:
                errors.append(f"{name} مطلوب — required")
        too_long = reason_too_long("deduction reason", fields["reason"])
        if too_long:
            errors.append(too_long)
        try:
            fields["qty"] = parse_decimal(_first(form, "qty"), "qty")
            fields["amount"] = parse_decimal(_first(form, "amount"), "amount")
            fields["notice_date"] = importing.parse_date(fields["notice_date"], "notice_date")
        except ValueError as exc:
            errors.append(str(exc))
        if fields.get("kind") not in ("certification_deduction", "back_charge"):
            errors.append(
                "رفض — نوع الخصم kind لازم يكون certification_deduction أو back_charge. kind must be certification_deduction or back_charge"
            )
        if isinstance(fields.get("amount"), Decimal) and fields["amount"] <= 0:
            errors.append("رفض — مبلغ الخصم لازم يكون موجب. deduction amount must be positive")
        if isinstance(fields.get("qty"), Decimal) and fields["qty"] < 0:
            errors.append("رفض — كمية الخصم ما تكونش سالبة. deduction quantity cannot be negative")
        if fields.get("kind") == "back_charge" and (
            fields.get("item_code") or (isinstance(fields.get("qty"), Decimal) and fields["qty"] != 0)
        ):
            errors.append(
                "رفض — خصم المستحقات back_charge مالوش بند ولا كمية؛ استخدم خصم اعتماد certification_deduction للكمية. back-charge has no item/quantity; use a certification deduction for quantity"
            )
        if fields.get("kind") == "certification_deduction":
            items = {i["code"]: i for i in self.store.list_sub_items(claim["subcontract_id"])}
            item = items.get(fields["item_code"])
            if not item:
                errors.append("رفض — item_code مش بند معروف في تعاقد الباطن ده. item_code unknown subcontract item")
            elif fields.get("qty") is not None and fields.get("amount") is not None:
                sub = self.store.get_subcontract(claim["subcontract_id"])
                expected = Rounding(sub["rounding_rule"]).line_amount(fields["qty"], item["rate"])
                if fields["amount"] != expected:
                    errors.append(
                        f"رفض — الكمية × الفئة = {expected}، مش {fields['amount']}؛ الخصم مش متطابق. "
                        f"quantity x rate = {expected}, not {fields['amount']}; deduction does not reconcile"
                    )
        if errors:
            return error_page(errors, f"/subclaims/{claim_id}")
        fields["duplicate_confirmed"] = _first(form, "duplicate_confirmed") == "1"
        fields["duplicate_note"] = _first(form, "duplicate_note").strip()
        try:
            self.store.add_sub_deduction(claim_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/subclaims/{claim_id}")
        return redirect(f"/subclaims/{claim_id}")

    def sub_deduction_delete(
        self, claim_id: int, deduction_id: int, form: dict[str, Any] | None = None
    ) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        row = next((d for d in self.store.list_sub_deductions(claim_id) if d["id"] == deduction_id), None)
        if not claim or row is None:
            return error_page(
                [
                    "رفض — الخصم ده مش من مستخلص الباطن ده ومفيش حاجة اتغيرت. deduction does not belong to this sub-claim; nothing changed"
                ],
                f"/subclaims/{claim_id}",
            )
        if claim["status"] == "certified":
            return error_page(
                [
                    "رفض — بعد اعتماد مستخلص الباطن التصحيح بنسخة مصححة بس. after certification, correction is by a superseding version only"
                ],
                f"/subclaims/{claim_id}",
            )
        try:
            self.store.delete_sub_deduction(deduction_id, _first(form or {}, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/subclaims/{claim_id}")
        return redirect(f"/subclaims/{claim_id}")

    def sub_submit(self, claim_id: int, form: dict[str, Any] | None = None) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        if claim["status"] != "draft":
            return error_page(
                ["رفض — مستخلص الباطن مش مسودة، فمش هيتقدّم. sub-claim is not a draft, so it cannot be submitted"],
                f"/subclaims/{claim_id}",
            )
        earlier = [
            c
            for c in self.store.list_sub_claims(claim["subcontract_id"])
            if c["number"] < claim["number"] and c["status"] not in ("certified", "superseded", "cancelled")
        ]
        if earlier:
            return error_page(
                [
                    f"رفض — مستخلص الباطن {earlier[0]['number']} لسه مش معتمد؛ الترتيب بالتسلسل ومفيش حاجة اتحفظت. "
                    f"sub-claim {earlier[0]['number']} is not certified yet; sequence order; nothing was saved"
                ],
                f"/subclaims/{claim_id}",
            )
        if not self.store.sub_claim_lines(claim_id) and _first(form or {}, "confirm_no_work") != "1":
            return error_page(
                [
                    "رفض — مفيش كميات مقاسة متدخلة؛ دخّل الكميات أو أكّد صراحة إن مفيش شغل. no measured quantities entered; enter quantities or confirm no work explicitly"
                ],
                f"/subclaims/{claim_id}",
            )
        try:
            sub, result = self._sub_compute(claim)
        except ValueError as exc:
            return error_page([str(exc)], f"/subclaims/{claim_id}")
        stated = Decimal(sub["stated_price"])
        if (
            stated > 0
            and result["summary"]["measured_gross"] > stated * 10
            and _first(form or {}, "confirm_sanity") != "1"
        ):
            return error_page(
                [
                    f"رفض — إجمالي المقاس {fmt(result['summary']['measured_gross'])} "
                    f"بيعدّي 10 مرات سعر تعاقد الباطن المعلن {fmt(stated)}؛ "
                    "راجع الأصفار الزيادة أو أكّد confirm_sanity صراحة ومفيش حاجة اتحفظت. "
                    f"measured gross {fmt(result['summary']['measured_gross'])} "
                    f"exceeds 10x subcontract stated price {fmt(stated)}; "
                    "check extra zeros or confirm_sanity explicitly; nothing was saved"
                ],
                f"/subclaims/{claim_id}",
            )
        self.store.set_sub_claim_status(claim_id, "submitted")
        return redirect(f"/subclaims/{claim_id}")

    def sub_certify(self, claim_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        if claim["status"] != "submitted":
            return error_page(
                ["رفض — اعتماد مستخلص الباطن بعد التقديم بس. a sub-claim is certified only after submission"],
                f"/subclaims/{claim_id}",
            )
        certified_date = _first(form, "certified_date").strip()
        main_received = _first(form, "main_received_date").strip()
        certifier = _first(form, "certifier").strip()
        errors: list[str] = []
        try:
            certified_date = importing.parse_date(certified_date, "certified_date")
            if main_received:
                main_received = importing.parse_date(main_received, "main_received_date")
        except ValueError as exc:
            errors.append(str(exc))
        else:
            if certified_date < claim["period_from"]:
                errors.append(
                    f"رفض — تاريخ الاعتماد {certified_date} قبل بداية فترة "
                    f"المستخلص {claim['period_from']} ومفيش حاجة اتحفظت. "
                    f"certified_date {certified_date} is before the claim period "
                    f"start {claim['period_from']}; nothing was saved"
                )
        if not certifier:
            errors.append("certifier مطلوب — required")
        sub, result = None, None
        try:
            sub, result = self._sub_compute(claim)
        except ValueError as exc:
            errors.append(str(exc))
        over: list[tuple[str, Decimal, Decimal]] = []
        over_reason = _first(form, "over_allocation_reason").strip()
        if result and sub is not None:
            # Sub cumulative above the owner certified cumulative is a
            # warning, not a silent pass and not a dead end: it
            # proceeds only with the confirm checkbox AND a written
            # reason, which is saved on the claim; without both it is
            # refused naming both quantities, Arabic and English.
            over = over_allocation_lines(self.store, sub, result)
            if over:
                too_long = reason_too_long("over-allocation reason", over_reason)
                if too_long:
                    errors.append(too_long)
                if _first(form, "confirm_over_allocation") != "1" or not over_reason:
                    for main_code, sub_cum, owner_cum in over:
                        errors.append(
                            "رفض — "
                            + over_allocation_warning(main_code, sub_cum, owner_cum)
                            + f". التخصيص على البند الرئيسي {main_code} "
                            f"هيبقى {sub_cum}، فوق التراكمي المعتمد الرئيسي "
                            f"{owner_cum}؛ الزيادة {sub_cum - owner_cum}. "
                            f"allocation for main item {main_code} would be "
                            f"{sub_cum}, above main certified cumulative "
                            f"{owner_cum}; excess {sub_cum - owner_cum}. "
                            "الاعتماد فوق كمية المالك محتاج تعليم تأكيد "
                            "التجاوز وسبب مكتوب؛ مفيش حاجة اتحفظت — "
                            "refused: certifying above the owner quantity "
                            "needs the confirm_over_allocation checkbox and "
                            "a written over_allocation_reason; nothing was saved"
                        )
        if result:
            paid_on_claim = sum(
                (Decimal(pay["amount"]) for pay in self.store.list_sub_payments(claim_id) if not pay["reversed"]), ZERO
            )
            overpaid = max(ZERO, paid_on_claim - result["summary"]["net_payable"])
            result["summary"]["paid_on_claim"] = paid_on_claim
            result["summary"]["overpaid"] = overpaid
            if overpaid > 0:
                rule = (sub or {}).get("overpayment_rule") or ""
                figures = (
                    f"paid {fmt(paid_on_claim)}, corrected net "
                    f"{fmt(result['summary']['net_payable'])}, "
                    f"overpaid {fmt(overpaid)}"
                )
                figures_ar = (
                    f"المدفوع {fmt(paid_on_claim)}، الصافي المصحح "
                    f"{fmt(result['summary']['net_payable'])}، "
                    f"المدفوع زيادة {fmt(overpaid)}"
                )
                if not rule:
                    errors.append(
                        "رفض — قاعدة المدفوع زيادة overpayment_rule مش مختارة من صاحب الشغل؛ "
                        f"اعتماد أقل من المدفوع مرفوض ({figures_ar}). "
                        "اختار offset_next_claim أو recoverable_due أو "
                        "refuse_below_paid الأول ومفيش حاجة هتتفترض. "
                        "overpayment_rule not chosen by the owner; "
                        f"certifying below paid refused ({figures}). "
                        "Choose offset_next_claim, recoverable_due or "
                        "refuse_below_paid first; nothing assumed"
                    )
                elif rule == "refuse_below_paid":
                    errors.append(
                        f"رفض — refuse_below_paid: اعتماد نسخة مصححة أقل من المدفوع مرفوض ({figures_ar}). "
                        f"refuse_below_paid: certifying a corrected version below paid refused ({figures})"
                    )
                elif _first(form, "confirm_overpaid") != "1":
                    errors.append(
                        f"رفض — مدفوع زيادة {fmt(overpaid)} مستحق الرد ({figures_ar})؛ "
                        "أكّد confirm_overpaid صراحة عشان تعتمد ومفيش حاجة اتحفظت. "
                        f"overpaid {fmt(overpaid)} recoverable ({figures}); "
                        "confirm_overpaid explicitly to certify; nothing saved"
                    )
        if errors:
            return error_page(errors, f"/subclaims/{claim_id}")
        snapshot = json.dumps(to_jsonable(result))
        self.store.set_sub_claim_status(
            claim_id,
            "certified",
            certified_date=certified_date,
            main_received_date=main_received,
            certifier=certifier,
            snapshot_json=snapshot,
            over_allocation_reason=over_reason if over else "",
        )
        assert sub is not None  # errors above return before this point
        detail = f"{sub['code']} claim {claim['number']}"
        if over:
            warnings = "; ".join(over_allocation_warning(code, sub_cum, owner_cum) for code, sub_cum, owner_cum in over)
            detail += f"; over-allocation confirmed — {warnings}; reason: {over_reason}"
        self.store.audit(sub["contract_id"], "sub_claim_certified", detail)
        return redirect(f"/subclaims/{claim_id}")

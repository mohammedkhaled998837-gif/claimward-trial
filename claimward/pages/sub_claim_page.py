"""Subcontractor claim items, creation, and claim page."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from .. import importing
from ..domain import compute_sub_claim, from_jsonable
from ..money import ZERO, fmt, fmt_plain, fmt_qty, parse_decimal
from .common import PageHost, _first, _select, error_page, esc, page, redirect
from .sub_claim_actions import over_allocation_lines, over_allocation_warning
from .sub_statement import sub_due_date


class SubClaimPageMixin(PageHost):
    def _ghost_sub_claim(self, claim_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        return error_page(
            [f"مستخلص الباطن {claim_id} غير موجود — sub-claim {claim_id} not found; nothing was saved"], status=404
        )

    def delete_sub_item(self, sub_id: int, item_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        sub = self.store.get_subcontract(sub_id)
        item = next((i for i in self.store.list_sub_items(sub_id) if i["id"] == item_id), None) if sub else None
        if not sub or item is None:
            return error_page(
                [
                    f"بند الباطن {item_id} غير موجود في تعاقد {sub_id} — "
                    f"subcontract item {item_id} not found on subcontract "
                    f"{sub_id}; nothing was deleted"
                ],
                status=404,
            )
        used = self.store.conn.execute(
            "SELECT COUNT(*) AS n FROM sub_claim_lines WHERE sub_item_id=?", (item_id,)
        ).fetchone()["n"]
        if used:
            return error_page(
                [
                    "رفض — بند الباطن مستخدم في مستخلص باطن فما يتمسحش. subcontract item is used in a sub-claim and cannot be deleted"
                ],
                f"/subcontractors/{sub_id}",
            )
        self.store.delete_sub_item(sub_id, item_id)
        return redirect(f"/subcontractors/{sub_id}")

    def add_sub_item(self, sub_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        sub = self.store.get_subcontract(sub_id)
        if not sub:
            return error_page(
                ["رفض — السجل مش موجود ومفيش حاجة اتحفظت. record not found; nothing was saved"], status=404
            )
        errors: list[str] = []
        fields: dict[str, Any] = {}
        for name in ("code", "description_ar", "description_en", "unit", "main_item_code"):
            fields[name] = _first(form, name).strip()
            if not fields[name]:
                errors.append(f"{name} مطلوب — required")
        for name in ("contract_qty", "rate"):
            try:
                fields[name] = parse_decimal(_first(form, name), name)
            except ValueError as exc:
                errors.append(str(exc))
        if isinstance(fields.get("contract_qty"), Decimal) and fields["contract_qty"] <= 0:
            errors.append("رفض — كمية التعاقد contract_qty لازم تكون موجبة. contract_qty must be positive")
        if isinstance(fields.get("rate"), Decimal) and fields["rate"] <= 0:
            errors.append("رفض — الفئة rate لازم تكون موجبة. rate must be positive")
        main_codes = {i["code"] for i in self.store.list_items(sub["contract_id"])}
        if fields.get("main_item_code") not in main_codes:
            errors.append("main_item_code مش من بنود المقايسة — unknown main item")
        if errors:
            return error_page(errors, f"/subcontractors/{sub_id}")
        try:
            self.store.add_sub_item(sub_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/subcontractors/{sub_id}")
        return redirect(f"/subcontractors/{sub_id}")

    def create_sub_claim(self, sub_id: int, form: dict[str, Any]) -> tuple[int, str, bytes, dict[str, str]]:
        if not self.store.get_subcontract(sub_id):
            return error_page(
                ["رفض — تعاقد الباطن مش موجود ومفيش حاجة اتحفظت. subcontract not found; nothing was saved"], status=404
            )
        period_from = _first(form, "period_from").strip()
        period_to = _first(form, "period_to").strip()
        try:
            period_from = importing.parse_date(period_from, "period_from")
            period_to = importing.parse_date(period_to, "period_to")
            if period_from > period_to:
                raise ValueError(
                    "رفض — بداية الفترة period_from بعد نهاية الفترة period_to ومفيش حاجة اتحفظت. period_from is after period_to; nothing was saved"
                )
            claim_id = self.store.create_sub_claim(sub_id, period_from, period_to)
        except ValueError as exc:
            return error_page([str(exc)], f"/subcontractors/{sub_id}")
        return redirect(f"/subclaims/{claim_id}")

    def _sub_compute(self, claim: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
        sub: dict[str, Any] = self.store.get_subcontract(claim["subcontract_id"])
        lines = [
            {
                "code": line["code"],
                "rate": line["rate"],
                "measured_qty": line["measured_qty"],
                "main_item_code": line["main_item_code"],
                "sheet_ref": line["sheet_ref"],
            }
            for line in self.store.sub_claim_lines(claim["id"])
        ]
        live = [d for d in self.store.list_sub_deductions(claim["id"]) if not d.get("withdrawn_reason")]
        deductions = [d for d in live if d["kind"] == "certification_deduction"]
        backs = [d for d in live if d["kind"] == "back_charge"]
        previous = self.store._sub_previous(sub["id"], claim["number"])
        result: dict[str, Any] = compute_sub_claim(
            sub,
            lines,
            deductions,
            backs,
            previous,
            delay_damages_amount=Decimal(claim.get("delay_damages_amount") or ZERO),
        )
        return sub, result

    def sub_claim_page(self, claim_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return error_page(
                ["رفض — السجل مش موجود ومفيش حاجة اتحفظت. record not found; nothing was saved"], status=404
            )
        sub = self.store.get_subcontract(claim["subcontract_id"])
        items = self.store.list_sub_items(sub["id"])
        lines = {line["sub_item_id"]: line for line in self.store.sub_claim_lines(claim_id)}
        try:
            _, result = self._sub_compute(claim)
            summary = result["summary"]
            if claim["status"] == "certified" and claim.get("snapshot_json"):
                # Certified print is the frozen snapshot, to the
                # piastre, even for claims certified before the
                # penalty moved onto the claim.
                summary = {
                    k: Decimal(v) if not isinstance(v, Decimal) else v
                    for k, v in from_jsonable(json.loads(claim["snapshot_json"]))["summary"].items()
                }
                summary.setdefault("carried_forward_prev", ZERO)
            summary_rows = "".join(
                f"<tr><td>{esc(label)}</td><td class='num'>{fmt(summary[key])}</td></tr>"
                for label, key in (
                    ("مقاس Measured gross", "measured_gross"),
                    ("خصم اعتماد Certification deductions", "certification_deductions"),
                    ("معتمد Certified gross", "certified_gross"),
                    ("محتجز Retention", "retention_withheld"),
                    ("استرداد دفعة Advance recovery", "advance_recovery"),
                    ("خصم مستحقات Back-charges", "back_charges"),
                    ("استقطاع ضريبي Tax withholding", "tax_withholding"),
                    ("غرامة تأخير هذا المستخلص Delay damages this claim", "delay_damages"),
                    ("صافي محسوب Computed net", "computed_net"),
                    ("مرحّل سابق Carried forward previous", "carried_forward_prev"),
                    ("مرحّل Carried forward", "carried_forward_cum"),
                    ("خصم مدفوع زيادة Overpayment offset", "overpayment_offset"),
                    ("صافي مستحق Net payable", "net_payable"),
                )
            )
            paid_live = sum(
                (Decimal(pay["amount"]) for pay in self.store.list_sub_payments(claim_id) if not pay["reversed"]), ZERO
            )
            overpaid_live = max(ZERO, paid_live - summary["net_payable"])
            if overpaid_live > 0:
                summary_rows += (
                    f"<tr><td>مدفوع زيادة Overpaid — recoverable</td><td class='num'>{fmt(overpaid_live)}</td></tr>"
                )
            summary_block = f"<table>{summary_rows}</table>"
            if claim["status"] == "certified":
                # The statement handed out is the frozen certified
                # snapshot, so the screen balance reads the same copy.
                frozen = from_jsonable(json.loads(claim["snapshot_json"]))["summary"]
                balance = Decimal(frozen["net_payable"]) - paid_live
                due = sub_due_date(sub, claim)
                summary_block += (
                    "<div class='card'><h2>كشف الدفع Payment statement</h2>"
                    f"<p>الرصيد المستحق Balance due: {fmt(balance)} {esc(sub['currency'])}"
                    f" | تاريخ الاستحقاق Due date: "
                    f"{esc(due) if due else 'مش قابل للحساب لسه — not yet computable, base date not recorded'}"
                    f" | <a href='/subclaims/{claim_id}/statement.csv'>تصدير كشف الدفع CSV</a></p></div>"
                )
        except ValueError as exc:
            summary_block = f"<div class='err'>{esc(exc)}</div>"
        legacy = claim.get("legacy_delay_damages_amount") or ""
        legacy_warning = (
            "<div class='err'>تحذير ملف قديم legacy: غرامة التأخير كانت "
            f"ثابتة على التعاقد {fmt(Decimal(legacy))} وبتتخصم كل شهر. "
            "مش متخصمة هنا في السر: اكتبها في خانة غرامة هذا المستخلص "
            "لو شهر التأخير ده، أو سيبها صفر. Legacy fixed penalty "
            f"{fmt(Decimal(legacy))} is not deducted silently; write it "
            "on this claim or leave zero.</div>"
            if legacy and Decimal(legacy) != ZERO and claim["status"] != "certified"
            else ""
        )
        over_block = ""
        if claim["status"] == "submitted":
            try:
                sub_row, live_result = self._sub_compute(claim)
                warnings = [
                    over_allocation_warning(code, sub_cum, owner_cum)
                    for code, sub_cum, owner_cum in over_allocation_lines(self.store, sub_row, live_result)
                ]
            except ValueError:
                warnings = []
            if warnings:
                items_html = "".join(f"<li>{esc(w)}</li>" for w in warnings)
                over_block = (
                    "<div class='warn' role='alert'><ul>"
                    + items_html
                    + "</ul><p>الاعتماد فوق كمية المالك بيتم بس بتعليم تأكيد التجاوز "
                    "وكتابة سبب، والسبب بيتحفظ ويظهر هنا وفي السجل — certifying "
                    "above the owner quantity proceeds only with the confirm "
                    "checkbox and a written reason, saved and shown here and "
                    "in the history.</p></div>"
                )
        saved_reason = (claim.get("over_allocation_reason") or "").strip()
        if saved_reason:
            over_block += (
                "<div class='warn'><p>سبب الاعتماد فوق كمية المالك — "
                "over-allocation reason: "
                f"{esc(saved_reason)}</p></div>"
            )
        qty_inputs = "".join(
            f"<div><label>{esc(i['code'])} كمية مقاسة measured qty *</label>"
            f"<input name='qty_{i['id']}' value='{esc(lines.get(i['id'], {}).get('measured_qty', ''))}'>"
            f"<label>كشف حصر sheet</label>"
            f"<input name='sheet_{i['id']}' value='{esc(lines.get(i['id'], {}).get('sheet_ref', ''))}'></div>"
            for i in items
        )
        ded_rows = "".join(
            f"<tr><td>{esc(d['kind'])}</td><td>{esc(d['item_code'])}</td>"
            f"<td class='num'>{fmt_qty(d['qty'])}</td>"
            f"<td class='num'>{fmt(d['amount'])}</td><td>{esc(d['reason'])}</td>"
            f"<td>{esc(d['reference'])}</td>"
            f"<td><form method='post' action='/subclaims/{claim_id}/deductions/{d['id']}/delete'>"
            "<input name='reason' placeholder='سبب السحب'><button class='secondary'>سحب</button></form></td></tr>"
            for d in self.store.list_sub_deductions(claim_id)
        )
        pay_rows = "".join(
            f"<tr><td>{esc(p['paid_date'])}</td><td class='num'>{fmt(p['amount'])}</td>"
            f"<td>{esc(p['reference'])}</td><td>{'معكوس reversed: ' + esc(p['reverse_reason']) if p['reversed'] else ''}"
            f"<form method='post' action='/subclaims/{claim_id}/payments/{p['id']}/reverse'>"
            "<input name='reason' placeholder='سبب العكس'><button class='secondary'>عكس</button></form></td></tr>"
            for p in self.store.list_sub_payments(claim_id)
        )
        body = f"""
<p><a href='/subcontractors/{sub["id"]}'>← {esc(sub["code"])}</a></p>
<h1>مستخلص باطن {claim["number"]} — {esc(sub["name_ar"])}</h1>
<p>{esc(claim["period_from"])} ← {esc(claim["period_to"])} | {esc(claim["status"])}
| قاعدة الصافي السالب {esc(sub["negative_net_rule"])}</p>
<p>الاستحقاق Due: {esc(sub["due_rule"])} + {esc(fmt_plain(sub["due_days"]))} يوم
| تاريخ الاعتماد {esc(claim["certified_date"] or "—")}
| استلام دفعة الرئيسي {esc(claim["main_received_date"] or "مش مسجل — not recorded, due date not yet computable")}
| المدفوع {fmt(sum((Decimal(pay["amount"]) for pay in self.store.list_sub_payments(claim_id) if not pay["reversed"]), ZERO))} | قاعدة المدفوع زيادة {esc(sub.get("overpayment_rule") or "not chosen")}</p>
{summary_block}
{legacy_warning}
{over_block}
<div class='card'><h2>الكميات المقاسة Measured quantities</h2>
<form method='post' action='/subclaims/{claim_id}/quantities'>
<div class='grid'>{qty_inputs}
<div><label>غرامة تأخير شهر هذا المستخلص بس Delay damages for this claim month only (0 = none)</label>
<input name='delay_damages_amount' value='{esc(claim.get("delay_damages_amount") or "0")}'></div></div>
<button>حفظ الكميات</button></form></div>
<h2>خصم اعتماد / مستحقات Deductions & back-charges</h2>
<table><tr><th>النوع</th><th>البند</th><th>كمية</th><th>مبلغ</th><th>سبب</th><th>مرجع</th><th></th></tr>{ded_rows}</table>
<div class='card'><form method='post' action='/subclaims/{claim_id}/deductions'>
<div class='grid'>
<div><label>النوع *</label>{_select("kind", [("certification_deduction", "خصم اعتماد"), ("back_charge", "خصم مستحقات")])}</div>
<div><label>بند (لخصم الاعتماد)</label><input name='item_code'></div>
<div><label>كمية *</label><input name='qty' required></div>
<div><label>مبلغ *</label><input name='amount' required></div>
<div><label>سبب مكتوب *</label><input name='reason' required></div>
<div><label>تاريخ إخطار *</label><input name='notice_date' required></div>
<div><label>إجراء تصحيحي *</label><input name='remedial_action' required></div>
<div><label>مرجع فريد *</label><input name='reference' required></div><div><label><input type='checkbox' name='duplicate_confirmed' value='1'> خصم مكرر مؤكد</label><input name='duplicate_note' placeholder='مستند مختلف distinct document'></div>
</div><button>تسجيل</button></form></div>
<div class='card'><h2>التقديم والاعتماد</h2>
<form method='post' action='/subclaims/{claim_id}/submit'>
<label><input type='checkbox' name='confirm_no_work' value='1'> لا شغل — confirm no work</label>
<label><input type='checkbox' name='confirm_sanity' value='1'> أؤكد القيمة حتى لو أكبر من 10 أضعاف التعاقد — confirm over 10x</label>
<button>تقديم Submit</button></form>
<form method='post' action='/subclaims/{claim_id}/certify'>
<label>تاريخ الاعتماد *</label><input name='certified_date' required>
<label>تاريخ استلام دفعة الرئيسي</label><input name='main_received_date'>
<label>المعتمِد *</label><input name='certifier' required><label><input type='checkbox' name='confirm_overpaid' value='1'> أؤكد المدفوع زيادة — confirm overpaid</label>
<label><input type='checkbox' name='confirm_over_allocation' value='1'> أؤكد الاعتماد فوق كمية المالك المعتمدة — confirm certifying above the owner certified quantity</label>
<label>سبب الاعتماد فوق كمية المالك (مطلوب عند التجاوز) — over-allocation reason (required when above)</label><input name='over_allocation_reason' value='{esc(saved_reason)}'>
<button>اعتماد Certify</button></form>
<form method='post' action='/subclaims/{claim_id}/withdraw'><button class='secondary'>سحب التقديم Withdraw</button></form>
<form method='post' action='/subclaims/{claim_id}/supersede'>
<label>سبب التصحيح *</label><input name='reason' required>
<button class='secondary'>نسخة مصححة Supersede</button></form>
<form method='post' action='/subclaims/{claim_id}/cancel'><button class='secondary'>إلغاء مسودة Cancel draft</button></form></div>
<h2>الدفعات Payments</h2>
<table><tr><th>تاريخ</th><th>مبلغ</th><th>مرجع</th><th></th></tr>{pay_rows}</table>
<div class='card'><form method='post' action='/subclaims/{claim_id}/payments'>
<label>مبلغ *</label><input name='amount' required>
<label>تاريخ الدفع *</label><input name='paid_date' required>
<label>مرجع فريد *</label><input name='reference' required>
<button>تسجيل دفعة</button></form></div>"""
        return page(f"مستخلص باطن {claim['number']}", body)

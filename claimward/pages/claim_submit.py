"""Claim submission and certification transitions."""

from __future__ import annotations

from decimal import Decimal

from .. import importing
from ..domain import stale_price_index_errors
from ..money import ZERO, fmt, fmt_qty
from .common import Form, PageHost, Response, Row, _first, error_page, redirect


class ClaimSubmitMixin(PageHost):
    def _sheet_mismatch_errors(self, claim: Row, form: Form | None, action: str) -> list[str]:
        """Sheets are the measurement evidence behind a quantity.

        When the sheets attached to this claim for an item do not
        total the claim's current quantity for that item, the
        evidence and the money disagree: refuse by name -- item,
        sheet total, claimed current quantity -- until the user
        confirms the difference explicitly (only part sheeted, or
        more measured than claimed).  Items with no sheets are
        untouched; evidence stays optional.
        """
        sheets = self.store.list_measurement_sheets(claim["id"])
        if not sheets or _first(form or {}, "confirm_sheet_mismatch") == "1":
            return []
        totals: dict[int, Decimal] = {}
        for sheet in sheets:
            totals[sheet["item_id"]] = totals.get(sheet["item_id"], ZERO) + Decimal(sheet["quantity"])
        try:
            _, result = self.compute_for_claim(claim)
        except Exception as exc:
            return [
                "حساب المستخلص فشل، فمقارنة كشوف الحصر واقفة: "
                f"{exc} — claim calculation failed ({exc}); "
                f"nothing was {action}."
            ]
        errors = []
        for line in result["lines"]:
            total = totals.get(line["item_id"])
            if total is not None and total != line["current_qty"]:
                errors.append(
                    f"كشوف حصر البند {line['code']} مجموعها "
                    f"{fmt_qty(total)} {line['unit']}، وكمية "
                    f"المستخلص الحالية للبند "
                    f"{fmt_qty(line['current_qty'])} {line['unit']} — "
                    "الدليل والفلوس مش متطابقين. صلّح الكمية أو "
                    "الكشوف، ولو الفرق مقصود (جزء بس اتحصر، أو "
                    "اتقاس أكتر من المطلوب) علّم "
                    "confirm_sheet_mismatch صراحة. Measurement "
                    f"sheets for item {line['code']} total "
                    f"{fmt_qty(total)} {line['unit']} but the claim's "
                    f"current quantity is "
                    f"{fmt_qty(line['current_qty'])} {line['unit']}; "
                    "correct the quantity or the sheets, or confirm "
                    "the difference explicitly with "
                    f"confirm_sheet_mismatch. Nothing was {action}."
                )
        return errors

    @staticmethod
    def _manual_price_sanity_errors(claim: Row, revised_value: Decimal, form: Form | None, outcome: str) -> list[str]:
        """Named refusal for a manual price adjustment larger than
        the whole revised contract value, without confirm_sanity.

        The claim-gross guard only fires past 10x the contract
        value, so one manual amount several times the contract
        (999,999 on a 200,000 contract, item gross 40,000)
        submitted and certified silently.  Same extra-zero sanity
        class as claim gross / variation order / prolongation: the
        amount may be real, but the engineer confirms it explicitly
        at submit and again at certify, where it enters the money.
        A draft may hold it; an ordinary amount needs no confirm.
        """
        manual = Decimal(claim.get("price_adjustment_manual") or ZERO)
        if revised_value <= 0 or abs(manual) <= revised_value or _first(form or {}, "confirm_sanity") == "1":
            return []
        return [
            f"مبلغ فروق الأسعار اليدوي {fmt(manual)} أكبر من قيمة "
            f"العقد المعدّلة كلها {fmt(revised_value)} — راجع "
            "الأصفار، ولو المبلغ صحيح أكّد صراحة confirm_sanity. "
            f"Manual price adjustment {fmt(manual)} exceeds the "
            f"whole revised contract value {fmt(revised_value)}; "
            "check extra zeros or confirm_sanity explicitly. "
            f"Nothing was {outcome}."
        ]

    def submit_claim(self, claim_id: int, form: Form | None = None) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim:
            return error_page(
                [f"المستخلص {claim_id} غير موجود — claim {claim_id} not found; nothing was submitted"], status=404
            )
        if claim["status"] != "draft":
            return error_page(["المستخلص مش مسودة"], f"/claims/{claim_id}")
        claimed = self._snapshot(claim, "claimed") or {}
        contract = claimed.get("meta", {}).get("contract_snapshot") or self.store.get_contract(claim["contract_id"])
        self._ensure_defect_deduction_lines(claim)
        errors = self._sequence_errors(claim)
        errors += self.store.legacy_mismatch_errors(
            claim["contract_id"],
            before_number=claim["number"],
            codes={item["code"] for item in self.store.list_items(claim["contract_id"])},
        )
        errors += stale_price_index_errors(
            self.store.get_contract(claim["contract_id"]), claim["period_from"], claim["period_to"]
        )
        errors += self._kind_errors(
            contract,
            claim["is_final"],
            claim["period_from"],
            exclude_claim_id=claim_id,
            supersedes_id=claim.get("supersedes_id"),
            require_defect_deductions=True,
        )
        errors += self._manual_amount_errors(
            contract,
            Decimal(claim["retention_release_manual"]),
            Decimal(claim["advance_recovery_manual"]),
            claim["is_final"],
            quantities=self.store.claim_quantities(claim_id),
            before_number=claim["number"],
            period_to=claim["period_to"],
        )
        errors += self._claim_delay_errors(claim, contract)
        if not (claim.get("prepared_by") or "").strip():
            errors.append(
                "اسم مهندس المكتب الفني اللي أعدّ المستخلص مطلوب — "
                "prepared_by (the engineer who prepared this claim) is "
                "required; enter it on the draft. Nothing was submitted."
            )
        if not (claim.get("consultant_name") or "").strip():
            errors.append(
                "اسم استشاري المالك على المستخلص مطلوب — "
                "consultant_name is required; enter it on the draft. "
                "Nothing was submitted."
            )
        errors += self._negative_correction_errors(
            contract,
            self.store.claim_quantities(claim_id),
            (claim.get("correction_reason") or "").strip(),
            before_number=claim["number"],
        )
        try:
            _, live = self.compute_for_claim(claim)
            gross_current = Decimal(live["summary"]["gross_current"])
        except Exception as exc:
            # A failed calculation must stop submission by name: treating
            # the claim value as zero would silently disable the 10x
            # sanity guard below and submit unchecked figures.
            gross_current = None
            errors.append(
                "حساب المستخلص فشل، فالتقديم واقف لحد ما الحساب "
                f"يتصلّح: {exc} — claim calculation failed ({exc}); "
                "submission is refused until the figures compute, "
                "nothing was submitted."
            )
        revised_value = self.store.revised_contract_value(self.store.get_contract(claim["contract_id"]))
        if (
            gross_current is not None
            and revised_value > 0
            and gross_current > revised_value * 10
            and _first(form or {}, "confirm_sanity") != "1"
        ):
            errors.append(
                f"قيمة المستخلص {fmt(gross_current)} أكبر من 10 أضعاف "
                f"قيمة العقد {fmt(revised_value)} — راجع الأصفار، ولو "
                "صحيحة أكّد صراحة confirm_sanity. Claim gross exceeds "
                "10x contract value; confirm explicitly. Nothing submitted."
            )
        errors += self._manual_price_sanity_errors(claim, revised_value, form, "submitted")
        submitted_date = _first(form or {}, "submitted_date").strip()
        if not submitted_date:
            errors.append(
                "تاريخ التقديم المسجل مطلوب — submitted_date is "
                "required; record the date the claim was actually "
                "submitted. Nothing was submitted."
            )
        else:
            try:
                submitted_date = importing.parse_date(submitted_date, "submitted date")
            except ValueError as exc:
                errors.append(str(exc))
            else:
                if submitted_date < claim["period_from"]:
                    errors.append(
                        f"تاريخ التقديم المسجل {submitted_date} قبل "
                        f"بداية فترة المستخلص {claim['period_from']} — "
                        f"submitted_date {submitted_date} is before the "
                        f"claim period start {claim['period_from']}; "
                        "correct the recorded date. Nothing was "
                        "submitted."
                    )
        missing = self._missing_quantity_codes(claim)
        if missing and _first(form or {}, "confirm_no_work") != "1":
            errors.append(
                f"بنود كميتها مش مدخلة: {', '.join(missing)} — اكتب "
                f"كميتها (0 لو مفيش شغل الشهر ده) أو أكّد إنها من غير "
                f"شغل عند التقديم. Quantities not entered for items "
                f"{', '.join(missing)}; enter them (0 for no work) or "
                f"confirm no work. Nothing was submitted."
            )
        errors += self._sheet_mismatch_errors(claim, form, "submitted")
        if errors:
            return error_page(errors, f"/claims/{claim_id}")
        _, result = self.compute_for_claim(claim)
        if result["summary"]["ld_this"] < 0 and not (claim.get("delay_days_reason") or "").strip():
            return error_page(
                [
                    f"المستخلص ده بيرجّع {fmt(-result['summary']['ld_this'])} "
                    f"{contract['currency']} من غرامة تأخير اتخصمت واعتمدت "
                    f"قبل كده من غير سبب مكتوب — اكتب سبب التصحيح (مدّ "
                    f"معتمد EOT مثلًا) في خانة سبب تصحيح أيام التأخير. "
                    f"This claim refunds "
                    f"{fmt(-result['summary']['ld_this'])} of delay damages "
                    f"already deducted, with no written reason; nothing was "
                    f"submitted."
                ],
                f"/claims/{claim_id}",
            )
        if (
            Decimal(result["summary"].get("bonus_this") or ZERO) < 0
            and not (claim.get("delay_days_reason") or "").strip()
        ):
            return error_page(
                [
                    "المستخلص ده بيقلل مكافأة إنهاء مبكر اعتمدت قبل كده من غير سبب "
                    "تصحيح مكتوب — اكتب السبب في خانة سبب تصحيح أيام التأخير/المكافأة. "
                    "This claim reduces an already-certified early-completion bonus "
                    "with no written correction reason; nothing was submitted."
                ],
                f"/claims/{claim_id}",
            )
        result["meta"]["submitted_date"] = submitted_date
        try:
            self.store.set_claim_status(claim_id, "submitted", snapshot=result, submitted_date=submitted_date)
        except ValueError as exc:
            # Loser of a race with another copy: named 400, no audit.
            return error_page([str(exc)], f"/claims/{claim_id}")
        self.store.audit(
            claim["contract_id"], "claim_submitted", f"claim {claim['number']} net {result['summary']['net_current']}"
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def certify_claim(self, claim_id: int, form: Form | None = None) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim:
            return error_page(
                [f"المستخلص {claim_id} غير موجود — claim {claim_id} not found; nothing was certified"], status=404
            )
        if claim["status"] != "submitted":
            return error_page(["الاعتماد بعد التقديم — submit before certifying"], f"/claims/{claim_id}")
        claimed = self._snapshot(claim, "claimed") or {}
        contract = claimed.get("meta", {}).get("contract_snapshot") or self.store.get_contract(claim["contract_id"])
        errors = self._sequence_errors(claim)
        errors += self.store.legacy_mismatch_errors(
            claim["contract_id"],
            before_number=claim["number"],
            codes={item["code"] for item in self.store.list_items(claim["contract_id"])},
        )
        errors += stale_price_index_errors(contract, claim["period_from"], claim["period_to"])
        errors += self._kind_errors(
            contract,
            claim["is_final"],
            claim["period_from"],
            exclude_claim_id=claim_id,
            supersedes_id=claim.get("supersedes_id"),
            require_defect_deductions=True,
        )
        errors += self._manual_amount_errors(
            contract,
            Decimal(claim["retention_release_manual"]),
            Decimal(claim["advance_recovery_manual"]),
            claim["is_final"],
            quantities=self.store.claim_quantities(claim_id),
            before_number=claim["number"],
            period_to=claim["period_to"],
        )
        errors += self._claim_delay_errors(
            claim,
            contract,
            revised=Decimal(claimed.get("meta", {}).get("revised_contract_value") or contract["contract_amount"]),
        )
        errors += self._sheet_mismatch_errors(claim, form, "certified")
        revised_value = Decimal(
            claimed.get("meta", {}).get("revised_contract_value")
            or self.store.revised_contract_value(self.store.get_contract(claim["contract_id"]))
        )
        errors += self._manual_price_sanity_errors(claim, revised_value, form, "certified")
        certificate_date = _first(form or {}, "certificate_date").strip()
        if not certificate_date:
            errors.append(
                "تاريخ الشهادة المسجل مطلوب — certificate_date is "
                "required; payment due is counted from the recorded "
                "certificate date, never from a button press. "
                "Nothing was certified."
            )
        else:
            try:
                certificate_date = importing.parse_date(certificate_date, "certificate date")
            except ValueError as exc:
                errors.append(str(exc))
            else:
                recorded_submitted = claim.get("submitted_date") or ""
                if recorded_submitted and certificate_date < recorded_submitted:
                    errors.append(
                        f"تاريخ الشهادة المسجل {certificate_date} قبل "
                        f"تاريخ التقديم المسجل {recorded_submitted} — "
                        f"certificate_date {certificate_date} is before "
                        f"the recorded submitted_date "
                        f"{recorded_submitted}; correct the recorded "
                        "date. Nothing was certified."
                    )
        if errors:
            return error_page(errors, f"/claims/{claim_id}")
        try:
            _, result = self.compute_for_claim(claim, certified=True)
        except ValueError as exc:
            return error_page([str(exc)], f"/claims/{claim_id}")
        # A certified cumulative quantity below zero means the deduction
        # exceeded the claimed work: stop and say so, never certify it.
        if result["summary"]["ld_this"] < 0 and not (claim.get("delay_days_reason") or "").strip():
            return error_page(
                [
                    f"المستخلص ده بيرجّع {fmt(-result['summary']['ld_this'])} "
                    f"{contract['currency']} من غرامة تأخير اتخصمت واعتمدت "
                    f"قبل كده من غير سبب مكتوب — اكتب سبب التصحيح (مدّ "
                    f"معتمد EOT مثلًا) قبل الاعتماد. This claim refunds "
                    f"{fmt(-result['summary']['ld_this'])} of delay damages "
                    f"already deducted, with no written reason; nothing was "
                    f"certified."
                ],
                f"/claims/{claim_id}",
            )
        if (
            Decimal(result["summary"].get("bonus_this") or ZERO) < 0
            and not (claim.get("delay_days_reason") or "").strip()
        ):
            return error_page(
                [
                    "المستخلص ده بيقلل مكافأة إنهاء مبكر اعتمدت قبل كده من غير سبب "
                    "تصحيح مكتوب — اكتب السبب قبل الاعتماد. This claim reduces an "
                    "already-certified early-completion bonus with no written "
                    "correction reason; nothing was certified."
                ],
                f"/claims/{claim_id}",
            )
        # A deduction larger than the claim certifies a negative net:
        # never silently — the user confirms the negative net by name
        # or corrects the deduction first.
        net_current = Decimal(result["summary"]["net_current"])
        if net_current < 0 and _first(form or {}, "confirm_negative_net") != "1":
            return error_page(
                [
                    f"صافي المستخلص المعتمد سالب {fmt(net_current)} "
                    f"{contract['currency']} — الخصم أكبر من قيمة "
                    "المستخلص. راجع الخصم، ولو الصافي السالب مقصود "
                    "علّم confirm_negative_net في نموذج الاعتماد. "
                    f"Certified net is negative ({fmt(net_current)}); "
                    "confirm_negative_net explicitly or correct the "
                    "deduction. Nothing was certified."
                ],
                f"/claims/{claim_id}",
            )
        # A corrected version certifying below what was already paid
        # against the original leaves money owed back: never
        # silently -- the user confirms the overpayment by name
        # or corrects the quantities first.  The
        # allocations themselves move to the corrected version in
        # supersede_claim, so the balance can never be paid twice.
        if claim.get("supersedes_id"):
            paid_on_original = sum(
                (
                    a["amount"]
                    for pay in self.store.list_payments(claim["contract_id"])
                    if not pay["reversed"]
                    for a in pay["allocations"]
                    if a["claim_id"] == claim["supersedes_id"]
                ),
                ZERO,
            )
            if paid_on_original > net_current and _first(form or {}, "confirm_overpaid") != "1":
                return error_page(
                    [
                        f"اتدفع {fmt(paid_on_original)} "
                        f"{contract['currency']} على النسخة الأصلية، "
                        f"والصافي المصحح {fmt(net_current)} بس — يعني "
                        f"مدفوع زيادة {fmt(paid_on_original - net_current)} "
                        "مستحق الرد. راجع الكميات، ولو التصحيح مقصود "
                        "علّم confirm_overpaid في نموذج الاعتماد. "
                        f"Already paid {fmt(paid_on_original)} against "
                        f"the original; the corrected net is "
                        f"{fmt(net_current)}, overpaid by "
                        f"{fmt(paid_on_original - net_current)}; "
                        "confirm_overpaid explicitly or correct the "
                        "quantities. Nothing was certified."
                    ],
                    f"/claims/{claim_id}",
                )
        negative = [line["code"] for line in result["lines"] if line["cum_qty"] < 0]
        if negative:
            return error_page(
                [f"خصم الكمية عدّى الكمية المطلوبة في بنود: {', '.join(negative)} — deduction exceeds claimed quantity"],
                f"/claims/{claim_id}",
            )
        try:
            return self._certify_transition(claim, claim_id, result, certificate_date)
        except ValueError as exc:
            # Loser of a race with another copy: named 400, no audit.
            return error_page([str(exc)], f"/claims/{claim_id}")

    def _certify_transition(self, claim: Row, claim_id: int, result: Row, certificate_date: str) -> Response:
        if claim.get("supersedes_id"):
            self.store.supersede_claim(claim["supersedes_id"], claim_id, result, certificate_date=certificate_date)
            # Later submitted claims stood on the old certified figures:
            # send them back to draft so their previous column recomputes
            # visibly from the corrected certified position.
            for later in self.store.list_claims(claim["contract_id"]):
                if later["number"] > claim["number"] and later["status"] == "submitted":
                    self.store.return_claim_to_draft(later["id"])
        else:
            self.store.set_claim_status(
                claim_id, "certified", certified_snapshot=result, certificate_date=certificate_date
            )
        self.store.audit(
            claim["contract_id"], "claim_certified", f"claim {claim['number']} net {result['summary']['net_current']}"
        )
        return redirect(f"/claims/{claim_id}?saved=1")

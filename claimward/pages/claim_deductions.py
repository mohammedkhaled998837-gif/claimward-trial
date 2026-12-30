"""Deductions recorded against a claim."""

from __future__ import annotations

from decimal import Decimal

from .. import importing
from ..domain import cumulative_line_amount
from ..money import ZERO, Rounding, fmt, fmt_qty, parse_optional_decimal
from ..store_contracts import reason_too_long
from .common import Files, Form, PageHost, Response, Row, _first, error_page, redirect


class ClaimDeductionsMixin(PageHost):
    def _claimed_cum_by_code(self, claim: Row) -> dict[str, Decimal]:
        claimed = self._snapshot(claim, "claimed")
        if not claimed:
            return {}
        return {line["code"]: Decimal(str(line["cum_qty"])) for line in claimed["lines"]}

    def _deducted_qty_by_code(self, claim_id: int) -> dict[str, Decimal]:
        totals: dict[str, Decimal] = {}
        for d in self.store.list_deductions(claim_id):
            if d["item_code"]:
                totals[d["item_code"]] = totals.get(d["item_code"], ZERO) + Decimal(d["qty_deducted"])
        return totals

    @staticmethod
    def _overqty_message(code: str, already: Decimal, attempted: Decimal, claimed_cum: Decimal) -> str:
        total = already + attempted
        return (
            f"خصم كمية بند {code}: اتخصم قبل كده "
            f"{fmt_qty(already)} + الخصم ده {fmt_qty(attempted)} "
            f"= {fmt_qty(total)}، والمطلوب التراكمي في المستخلص "
            f"المقدّم {fmt_qty(claimed_cum)}، يعني زيادة "
            f"{fmt_qty(total - claimed_cum)} — quantity deduction "
            f"for item {code} totals {fmt_qty(total)} "
            f"(already {fmt_qty(already)} + attempted "
            f"{fmt_qty(attempted)}), exceeding the claimed "
            f"cumulative quantity {fmt_qty(claimed_cum)} by "
            f"{fmt_qty(total - claimed_cum)}; nothing was recorded"
        )

    def _deduction_expected(self, claim: Row, code: str, already: Decimal, qty: Decimal, rnd: Rounding) -> Decimal:
        """Value of a quantity deduction: the cumulative-amount
        movement on the submitted claim line (cumulative rounding can
        differ from qty x rate by a piastre), after deductions already
        recorded against the same item."""
        claimed = self._snapshot(claim, "claimed")
        if claimed:
            for entry in claimed["lines"]:
                if entry["code"] == code:
                    line = self._line_with_prev_parts(claim, entry)
                    cum = Decimal(str(line["cum_qty"]))
                    return cumulative_line_amount(rnd, line, cum - already) - cumulative_line_amount(
                        rnd, line, cum - already - qty
                    )
        item = next((i for i in self.store.list_items(claim["contract_id"]) if i["code"] == code), None)
        if item is None:
            return ZERO
        # No claimed snapshot line: still the cumulative movement
        # from the certified parts, never qty x rate alone.
        _, per_item = self.store.previous_position(claim["contract_id"], before_number=claim["number"])
        prev = per_item.get(code, {})
        prev_qty = Decimal(prev.get("cum_qty", ZERO))
        cum = self.store.claim_quantities(claim["id"]).get(item["id"], prev_qty)
        line = {
            "code": code,
            "rate": Decimal(item["rate"]),
            "prev_cum_qty": prev_qty,
            "cum_qty": cum,
            "prev_rate_parts": prev.get("rate_parts") or [],
        }
        return cumulative_line_amount(rnd, line, cum - already) - cumulative_line_amount(rnd, line, cum - already - qty)

    def add_deductions(self, claim_id: int, form: Form, files: Files) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "submitted":
            return error_page(
                [
                    "خصم الاستشاري يتسجل على مستخلص مقدّم ولسه ما اعتمدش — "
                    "deductions are recorded on a submitted, uncertified claim"
                ],
                f"/claims/{claim_id}",
            )
        items = self.store.list_items(claim["contract_id"])
        by_code = {i["code"]: i for i in items}
        filename, data = files.get("deductions_file", ("", b""))
        if filename:
            encoding = _first(form, "encoding")
            if not filename.lower().endswith(".xlsx") and encoding not in importing.ENCODINGS:
                return error_page(
                    ["اختر ترميز الملف صراحة: UTF-8 أو Windows-1256", "0 imported — ما دخلش حاجة"],
                    f"/claims/{claim_id}",
                )
            sha256 = importing.file_hash(data)
            if self.store.file_already_imported(claim["contract_id"], "deductions", sha256):
                return error_page(
                    [
                        "الملف ده اتستورد قبل كده — already imported; applying it again would deduct twice",
                        "0 imported — ما دخلش حاجة جديدة",
                    ],
                    f"/claims/{claim_id}",
                )
            rows, errors, info = importing.parse_deductions(
                filename,
                data,
                by_code.keys(),
                encoding=encoding or "utf-8",
                expected_claim_no=claim["number"],
                rates={code: item["rate"] for code, item in by_code.items()},
            )
            contract = self.store.get_contract(claim["contract_id"])
            rnd = Rounding(contract["rounding_rule"])
            claimed = self._snapshot(claim, "claimed")
            claimed_codes = {line["code"] for line in claimed["lines"]} if claimed else set(by_code)
            claimed_cum = self._claimed_cum_by_code(claim)
            running = self._deducted_qty_by_code(claim_id)
            for row in rows:
                too_long = reason_too_long("deduction reason", row["reason"])
                if too_long:
                    errors.append({"row": row["row"], "message": too_long})
                if row["qty_deducted"] and row["code"] in claimed_cum:
                    already = running.get(row["code"], ZERO)
                    attempted = Decimal(str(row["qty_deducted"]))
                    if already + attempted > claimed_cum[row["code"]]:
                        errors.append(
                            {
                                "row": row["row"],
                                "message": self._overqty_message(
                                    row["code"], already, attempted, claimed_cum[row["code"]]
                                ),
                            }
                        )
                    running[row["code"]] = already + attempted
                if row["qty_deducted"] and row["code"] not in claimed_codes:
                    errors.append(
                        {
                            "row": row["row"],
                            "message": f"quantity deduction item {row['code']} is not in the submitted claim",
                        }
                    )
                if row["qty_deducted"] and row["amount_deducted"] and row["code"] in by_code:
                    expected = self._deduction_expected(
                        claim,
                        row["code"],
                        running.get(row["code"], ZERO) - Decimal(str(row["qty_deducted"])),
                        Decimal(str(row["qty_deducted"])),
                        rnd,
                    )
                    if row["amount_deducted"] != expected:
                        errors.append(
                            {
                                "row": row["row"],
                                "message": (
                                    f"amount_deducted {row['amount_deducted']}"
                                    f" ≠ quantity_deducted "
                                    f"{row['qty_deducted']} cumulative value = "
                                    f"{expected}"
                                ),
                            }
                        )
            if errors:
                return error_page(
                    [f"سطر {e['row']}: {e['message']}" for e in errors] + ["0 imported — ما اتسجلش أي خصم"],
                    f"/claims/{claim_id}",
                )
            seen = {
                (d["item_id"], Decimal(d["qty_deducted"]), Decimal(d["amount_deducted"]), d["reason"])
                for d in self.store.list_deductions(claim_id)
            }
            for row in rows:
                item_id = by_code[row["code"]]["id"] if row["code"] else None
                key = (item_id, Decimal(row["qty_deducted"]), Decimal(row["amount_deducted"]), row["reason"])
                if key in seen:
                    return error_page(
                        [
                            "the same deduction (item, quantity, amount and "
                            "reason) is already recorded or duplicated in "
                            "the file; recording it again would deduct twice",
                            "0 imported — ما اتسجلش خصم جديد",
                        ],
                        f"/claims/{claim_id}",
                    )
                seen.add(key)
            for row in rows:
                item_id = by_code[row["code"]]["id"] if row["code"] else None
                self.store.add_deduction(claim_id, item_id, row["qty_deducted"], row["amount_deducted"], row["reason"])
            self.store.record_imported_file(claim["contract_id"], "deductions", sha256, filename, claim_id=claim_id)
            self.store.audit(
                claim["contract_id"],
                "deductions_imported",
                f"claim {claim['number']}: {len(rows)} deductions from {filename}",
            )
            return redirect(f"/claims/{claim_id}?saved=1")
        form_errors: list[str] = []
        reason = _first(form, "reason").strip()
        if not reason:
            form_errors.append("سبب الخصم لازم يتكتب — a deduction needs a written reason")
        too_long = reason_too_long("deduction reason", reason)
        if too_long:
            form_errors.append(too_long)
        try:
            qty = parse_optional_decimal(_first(form, "qty_deducted"), "quantity deducted") or ZERO
            amount = parse_optional_decimal(_first(form, "amount_deducted"), "amount deducted") or ZERO
        except ValueError as exc:
            form_errors.append(str(exc))
            qty = amount = ZERO
        if qty < 0 or amount < 0:
            form_errors.append("الخصم لا يكون سالبًا")
        if qty == 0 and amount == 0:
            form_errors.append("الخصم من غير كمية ولا مبلغ — deduction has neither quantity nor amount")
        item_raw = _first(form, "item_id")
        item_id = int(item_raw) if item_raw.isdigit() else None
        item = next((i for i in items if i["id"] == item_id), None)
        if item_id is not None and item is None:
            form_errors.append("البند مش من بنود العقد ده — item does not belong to this contract")
        if qty > 0 and item_id is None:
            form_errors.append("خصم الكمية لازم يتربط ببند — a quantity deduction must name its item")
        if qty > 0 and item is not None:
            claimed = self._snapshot(claim, "claimed")
            if claimed and item["code"] not in {line["code"] for line in claimed["lines"]}:
                form_errors.append(
                    f"بند {item['code']} مش في المستخلص المقدّم — quantity deduction item is not in the submitted claim"
                )
            claimed_cum = self._claimed_cum_by_code(claim)
            if item["code"] in claimed_cum:
                already = self._deducted_qty_by_code(claim_id).get(item["code"], ZERO)
                if already + qty > claimed_cum[item["code"]]:
                    form_errors.append(self._overqty_message(item["code"], already, qty, claimed_cum[item["code"]]))
        if qty > 0 and amount and item is not None:
            contract = self.store.get_contract(claim["contract_id"])
            expected = self._deduction_expected(
                claim,
                item["code"],
                self._deducted_qty_by_code(claim_id).get(item["code"], ZERO),
                qty,
                Rounding(contract["rounding_rule"]),
            )
            if amount != expected:
                form_errors.append(
                    f"خصم بند {item['code']}: الكمية {qty} قيمتها "
                    f"من القيمة التراكمية {fmt(expected)} مش "
                    f"{fmt(amount)} — الكمية والمبلغ لازم يتطابقوا، "
                    f"وإلا هيتخصم رقم ويظهر رقم تاني. Quantity and "
                    f"amount deduction do not reconcile; nothing was "
                    f"recorded."
                )
        if form_errors:
            return error_page(form_errors, f"/claims/{claim_id}")
        try:
            self.store.add_deduction(claim_id, item_id, qty, amount, reason)
        except ValueError as exc:
            return error_page([str(exc)], f"/claims/{claim_id}")
        self.store.audit(
            claim["contract_id"], "deduction_recorded", f"claim {claim['number']}: qty {qty} amount {amount} — {reason}"
        )
        return redirect(f"/claims/{claim_id}?saved=1")

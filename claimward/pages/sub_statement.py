"""Subcontractor payment statement: the copy handed to the subcontractor.

Built from the certified claim's frozen snapshot (lines and summary),
the live deduction register (withdrawn rows named and excluded), and
the live payments. Retention percent and due days are the values the
owner entered on the subcontract; nothing is assumed here.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, cast

from ..domain import from_jsonable
from ..money import ZERO, fmt_plain
from .common import PageHost, Response, _safe_csv_cell, error_page


def sub_due_date(sub: dict[str, Any], claim: dict[str, Any]) -> str:
    """Due date from the subcontract's named rule, or '' if the base
    date it counts from is not recorded yet."""
    base = claim.get("certified_date") if sub["due_rule"] == "after_certification" else claim.get("main_received_date")
    if not base:
        return ""
    return (date.fromisoformat(base) + timedelta(days=int(Decimal(sub["due_days"])))).isoformat()


class SubStatementMixin(PageHost):
    def sub_statement_csv(self, claim_id: int) -> tuple[int, str, bytes, dict[str, str]]:
        claim = self.store.get_sub_claim(claim_id)
        if not claim:
            return cast(Response, self._ghost_sub_claim(claim_id))
        if claim["status"] != "certified":
            return error_page(
                [
                    f"رفض — كشف الدفع لمستخلص الباطن المعتمد بس؛ المستخلص ده حالته {claim['status']} "
                    "ومفيش حاجة اتصدّرت. payment statement is for a "
                    f"certified sub-claim; this one is {claim['status']}, nothing exported"
                ],
                f"/subclaims/{claim_id}",
                status=400,
            )
        sub = self.store.get_subcontract(claim["subcontract_id"])
        result = from_jsonable(json.loads(claim["snapshot_json"]))
        summary = result["summary"]
        payments = self.store.list_sub_payments(claim_id)
        paid = sum((Decimal(p["amount"]) for p in payments if not p["reversed"]), ZERO)
        balance = Decimal(summary["net_payable"]) - paid
        due = sub_due_date(sub, claim)
        out = io.StringIO()
        writer = csv.writer(out)

        def row(*cells: object) -> None:
            writer.writerow([_safe_csv_cell(cell) for cell in cells])

        row("subcontractor", sub["code"])
        row("subcontractor_name", sub["name_en"])
        row("currency", sub["currency"])
        row("claim_number", claim["number"])
        row("period_from", claim["period_from"])
        row("period_to", claim["period_to"])
        row("certified_date", claim["certified_date"] or "")
        row("due_rule", sub["due_rule"])
        row("due_days", fmt_plain(sub["due_days"]))
        row("due_date", due or "not yet computable — base date not recorded")
        row("item_code", "main_item_code", "measured_qty", "certified_qty", "rate", "measured_amount", "sheet_ref")
        for line in result["lines"]:
            row(
                line["code"],
                line.get("main_item_code") or "",
                str(line["measured_qty"]),
                str(line["certified_qty"]),
                str(line["rate"]),
                str(line["measured_amount"]),
                line.get("sheet_ref") or "",
            )
        row("deduction_kind", "reference", "item_code", "qty", "amount", "reason", "notice_date", "state")
        for ded in self.store.list_sub_deductions(claim_id):
            row(
                ded["kind"],
                ded["reference"],
                ded["item_code"] or "",
                str(ded["qty"]),
                str(ded["amount"]),
                ded["reason"],
                ded["notice_date"],
                f"withdrawn: {ded['withdrawn_reason']}" if ded.get("withdrawn_reason") else "standing",
            )
        row("measured_gross", str(summary["measured_gross"]))
        row("certification_deductions", str(summary["certification_deductions"]))
        row("certified_gross", str(summary["certified_gross"]))
        row("retention_pct", fmt_plain(sub["retention_pct"]))
        row("retention_withheld", str(summary["retention_withheld"]))
        row("retention_held_cum", str(summary["retention_held_cum"]))
        row("advance_recovery", str(summary["advance_recovery"]))
        row("advance_balance", str(summary["advance_balance"]))
        row("back_charges", str(summary["back_charges"]))
        row("tax_withholding", str(summary["tax_withholding"]))
        row("delay_damages", str(summary["delay_damages"]))
        row("computed_net", str(summary["computed_net"]))
        row("carried_forward_prev", str(summary.get("carried_forward_prev") or "0"))
        row("carried_forward_cum", str(summary["carried_forward_cum"]))
        row("overpayment_offset", str(summary["overpayment_offset"]))
        row("net_payable", str(summary["net_payable"]))
        row("payment_date", "reference", "amount", "state")
        for pay in payments:
            row(
                pay["paid_date"],
                pay["reference"],
                str(pay["amount"]),
                f"reversed: {pay['reverse_reason']}" if pay["reversed"] else "standing",
            )
        row("paid", str(paid))
        row("balance_due", str(balance))
        if balance < 0:
            row("overpaid_recoverable", str(-balance))
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8"),
            {"Content-Disposition": f"attachment; filename=subclaim-{claim['number']}-statement.csv"},
        )

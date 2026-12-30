"""Claim calendar screen: monthly milestones and overdue steps."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_claim_calendar import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import open_as_of_text_page

_FIELDS = ENTRY_FIELDS
_LABELS = {
    "submission": "Submission",
    "certification": "Certification",
    "payment": "Payment",
}
_ACTUALS = {
    "submission": "actual_submitted",
    "certification": "actual_certified",
    "payment": "actual_paid",
}


def _late_text(late: int | None) -> str:
    if late is None:
        return "not yet"
    if late > 0:
        return f"{late} days late"
    if late < 0:
        return f"{-late} days early"
    return "on time"


class ClaimCalendarMixin(PageHost):
    def claim_calendar_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, error = open_as_of_text_page(self.store, contract_id, query)
        if error is not None:
            return error
        rows = self.store.list_claim_calendar(contract_id)
        totals = self.store.claim_calendar_totals(contract_id, as_of or None)
        blocks = []
        for r in rows:
            lines = []
            for milestone in ("submission", "certification", "payment"):
                actual = r[_ACTUALS[milestone]] or "—"
                lines.append(
                    f"{_LABELS[milestone]}: due {esc(r[f'{milestone}_due'])} |"
                    f" actual {esc(actual)} | {_late_text(r[f'{milestone}_late_days'])}"
                )
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/claim-calendar/{r["id"]}/correct'>
<input name='period_end' value='{esc(r["period_end"])}' required>
<input name='submission_days' value='{r["submission_days"]}' required>
<input name='certification_days' value='{r["certification_days"]}' required>
<input name='payment_days' value='{r["payment_days"]}' required>
<input name='actual_submitted' value='{esc(r["actual_submitted"] or "")}'
 placeholder='Actual submitted YYYY-MM-DD'>
<input name='actual_certified' value='{esc(r["actual_certified"] or "")}'
 placeholder='Actual certified YYYY-MM-DD'>
<input name='actual_paid' value='{esc(r["actual_paid"] or "")}'
 placeholder='Actual paid YYYY-MM-DD'>
<input name='reason' placeholder='Correction reason' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/claim-calendar/{r["id"]}/cancel'>
<input name='reason' placeholder='Cancellation reason' required>
<button class='secondary'>Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/claim-calendar/{r["id"]}/restore'>
<input name='reason' placeholder='Restore reason' required>
<button class='secondary'>Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["month"])}</h2>
<p>{f"(cancelled — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
Period end: {esc(r["period_end"])} |
Days: submission {r["submission_days"]}, certification {r["certification_days"]},
payment {r["payment_days"]}<br>
{"<br>".join(lines)}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        if as_of:
            overdue = (
                ", ".join(f"{esc(m)} {_LABELS[s]} {d} days overdue" for m, s, d in totals["overdue"]) or "none overdue"
            )
            overdue_line = f"Overdue as of {esc(as_of)}: {overdue}"
        else:
            overdue_line = "enter an as-of date to judge overdue steps"
        next_due = totals["next_due"]
        next_line = f"{esc(next_due[0])} {_LABELS[next_due[1]]} due {esc(next_due[2])}" if next_due else "—"
        body = f"""
<h1>Monthly claim calendar</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/claim-calendar.csv'>CSV — Export</a></p>
<p>The monthly claim, its certification and its payment are the
GCC 44/45 chain in the World Bank Small Works contract mentioned
in the README, and the number of days for each step is written in
the contract, so the engineer writes it for each month himself:
submission is due the submission days after the period end,
certification is due the certification days after the submission
due date, and payment is due the payment days after the
certification due date. The program does not invent a duration,
and a blank field is refused by its name. A blank actual date
means it has not happened yet, overdue is judged only at an
as-of date the user writes, and the first standing step in each
month is the one named overdue. Correction, cancellation and
restore require a reason and the history is preserved.
(The engineer writes the submission, certification and payment day
counts from the contract for every month; due dates chain from the
period end, actual dates are recorded as they happen, and overdue
is judged only at a user-entered as-of date.)</p>
<form method='get' action='/contracts/{contract_id}/claim-calendar'>
<label>As of <input name='as_of' placeholder='YYYY-MM-DD'
value='{esc(as_of)}' required></label>
<button class='secondary'>Judge overdue</button></form>
<p>Standing months: {totals["standing"]} |
Cancelled: {totals["cancelled"]} |
Next due: {next_line}<br>{overdue_line}</p>
{"".join(blocks) or "<p>No calendar months recorded yet.</p>"}
<div class='card'><h2>New month</h2>
<form method='post' action='/contracts/{contract_id}/claim-calendar'>
<div class='grid'>
<div><label>Month *</label>
<input name='month' placeholder='YYYY-MM' required></div>
<div><label>Period end *</label>
<input name='period_end' placeholder='YYYY-MM-DD' required></div>
<div><label>Submission days *</label>
<input name='submission_days' required></div>
<div><label>Certification days *</label>
<input name='certification_days' required></div>
<div><label>Payment days *</label>
<input name='payment_days' required></div>
<div><label>Actual submitted</label>
<input name='actual_submitted' placeholder='YYYY-MM-DD'></div>
<div><label>Actual certified</label>
<input name='actual_certified' placeholder='YYYY-MM-DD'></div>
<div><label>Actual paid</label>
<input name='actual_paid' placeholder='YYYY-MM-DD'></div>
</div><button>Record</button></form></div>"""
        return page("Claim calendar", body)

    def create_claim_calendar(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_claim_calendar(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/claim-calendar")
        self.store.audit(contract_id, "claim_calendar", fields["month"])
        return redirect(f"/contracts/{contract_id}/claim-calendar")

    def claim_calendar_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_claim_calendar(record_id)
        if not record:
            return error_page(["claim calendar record not found"], status=404)
        back = f"/contracts/{record['contract_id']}/claim-calendar"
        try:
            if action == "correct":
                self.store.correct_claim_calendar(
                    record_id,
                    {k: _first(form, k) for k in (*_FIELDS[1:], "reason")},
                )
            elif action == "cancel":
                self.store.set_claim_calendar_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_claim_calendar_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown claim calendar action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"claim_calendar_{action}", record["month"])
        return redirect(back)

    def claim_calendar_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "month",
                "period_end",
                "submission_days",
                "certification_days",
                "payment_days",
                "submission_due",
                "actual_submitted",
                "submission_late_days",
                "certification_due",
                "actual_certified",
                "certification_late_days",
                "payment_due",
                "actual_paid",
                "payment_late_days",
                "status",
            ]
        )
        for r in self.store.list_claim_calendar(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["month"]),
                    r["period_end"],
                    r["submission_days"],
                    r["certification_days"],
                    r["payment_days"],
                    r["submission_due"],
                    r["actual_submitted"] or "",
                    "" if r["submission_late_days"] is None else r["submission_late_days"],
                    r["certification_due"],
                    r["actual_certified"] or "",
                    "" if r["certification_late_days"] is None else r["certification_late_days"],
                    r["payment_due"],
                    r["actual_paid"] or "",
                    "" if r["payment_late_days"] is None else r["payment_late_days"],
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=claim-calendar-{contract_id}.csv"},
        )

"""Document transmittal register screen."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_transmittals import ENTRY_FIELDS
from .common import Form, PageHost, Query, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_STATE_AR = {
    "acknowledged": "acknowledged",
    "awaiting": "awaiting acknowledgement",
    "overdue": "acknowledgement overdue",
    "cancelled": "cancelled",
}


class TransmittalsMixin(PageHost):
    def transmittals_page(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = (query.get("as_of") or "").strip()
        try:
            rows = self.store.list_transmittals(contract_id, as_of)
            totals = self.store.transmittal_totals(contract_id, as_of)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/transmittals")
        blocks = []
        for r in rows:
            late = ""
            if r["days_late"]:
                late = f"<br>acknowledged {r['days_late']} day(s) late"
            overdue = ""
            if r["state"] == "overdue":
                overdue = f"<br><strong>overdue {r['days_overdue']} day(s) as of {esc(as_of)}</strong>"
            ack = ""
            if r["acknowledged"]:
                ack = f"<br>Acknowledged: {esc(r['ack_date'])} — {esc(r['ack_by'])}"
            forms = ""
            if r["status"] == "standing":
                ack_form = (
                    f"""
<form method='post' action='/transmittals/{r["id"]}/withdraw-ack'>
<input name='reason' placeholder='reason for withdrawing the acknowledgement' required>
<button class='secondary'>Withdraw acknowledgement</button></form>"""
                    if r["acknowledged"]
                    else f"""
<form method='post' action='/transmittals/{r["id"]}/acknowledge'>
<input name='ack_date' placeholder='acknowledgement date YYYY-MM-DD' required>
<input name='ack_by' placeholder='acknowledged by' required>
<button>Record acknowledgement</button></form>"""
                )
                forms = (
                    ack_form
                    + f"""
<form method='post' action='/transmittals/{r["id"]}/correct'>
<input name='sent_date' placeholder='corrected sent date YYYY-MM-DD' required>
<input name='ack_days' placeholder='corrected ack days' required>
<input name='reason' placeholder='reason for the correction' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/transmittals/{r["id"]}/cancel'>
<input name='reason' placeholder='reason for cancelling' required>
<button class='secondary'>Cancel</button></form>"""
                )
            else:
                forms = f"""
<form method='post' action='/transmittals/{r["id"]}/restore'>
<input name='reason' placeholder='reason for restoring' required>
<button class='secondary'>Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["subject"])}</h2>
<p>To: {esc(r["recipient"])} | Sent: {esc(r["sent_date"])} |
acknowledgement
within {r["ack_days"]} written day(s), due {esc(r["ack_due_date"])}<br>
<strong>{_STATE_AR[r["state"]]}</strong>{ack}{late}{overdue}
{f"<br>{esc(r['notes'])}" if r["notes"] else ""}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        judged = (
            f" | Overdue as of {esc(as_of)}: {totals['overdue']}"
            + (f" ({esc(', '.join(totals['overdue_references']))})" if totals["overdue_references"] else "")
            if as_of
            else " | declare an as-of date to judge overdue"
        )
        body = f"""
<h1>Document transmittals</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/transmittals.csv?as_of={esc(as_of)}'>Export CSV</a></p>
<p>The engineer records each transmittal as it was sent: the
reference, subject, recipient and sent date, and writes the
acknowledgement period in days on each transmittal — the program
does not invent a period or choose one, and a blank field is
rejected by name and nothing is recorded. The acknowledgement due
date is the sent date plus the written days. Acknowledgement is
recorded with its date and who acknowledged it, and an
acknowledgement before the sent date or a second acknowledgement
is rejected by name. Overdue is judged only at an as-of date you
write, and an acknowledgement after its due date is named late by
its days. The same reference standing twice is rejected, and
correcting the sent date or the days, cancelling, restoring and
withdrawing an acknowledgement are done with a written reason and
the history is kept.
(Every transmittal as sent, with the acknowledgement period in days
written by the engineer on each one; due date is sent date plus the
written days, acknowledgement recorded with date and by whom, overdue
judged only at a declared as-of date, late acknowledgements named by
their days, CSV export.)</p>
<form method='get' action='/contracts/{contract_id}/transmittals'>
<label>As of <input name='as_of' placeholder='YYYY-MM-DD'
value='{esc(as_of)}'></label>
<button class='secondary'>Judge overdue</button></form>
<p>Standing: {totals["standing"]} |
Acknowledged: {totals["acknowledged"]} |
Awaiting: {totals["awaiting"]} |
Acknowledged late: {totals["acknowledged_late"]} |
Cancelled: {totals["cancelled"]}{judged}</p>
{"".join(blocks) or "<p>No transmittals recorded yet.</p>"}
<div class='card'><h2>New transmittal</h2>
<form method='post' action='/contracts/{contract_id}/transmittals'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Subject *</label><input name='subject' required></div>
<div><label>Recipient *</label><input name='recipient' required></div>
<div><label>Sent date *</label>
<input name='sent_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Acknowledgement within (days) *</label>
<input name='ack_days' required></div>
<div><label>Notes</label><input name='notes'></div>
</div><button>Record transmittal</button></form></div>"""
        return page("Document transmittals", body)

    def create_transmittal(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_transmittal(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/transmittals")
        self.store.audit(contract_id, "transmittal", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/transmittals")

    def transmittal_action(self, transmittal_id: int, form: Form, action: str) -> Response:
        row = self.store.get_transmittal(transmittal_id)
        if not row:
            return error_page(["transmittal not found"], status=404)
        back = f"/contracts/{row['contract_id']}/transmittals"
        try:
            if action == "acknowledge":
                self.store.acknowledge_transmittal(
                    transmittal_id,
                    {k: _first(form, k) for k in ("ack_date", "ack_by")},
                )
            elif action == "withdraw-ack":
                self.store.withdraw_transmittal_ack(transmittal_id, _first(form, "reason"))
            elif action == "correct":
                self.store.correct_transmittal(
                    transmittal_id,
                    {k: _first(form, k) for k in ("sent_date", "ack_days", "reason")},
                )
            elif action == "cancel":
                self.store.set_transmittal_status(transmittal_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_transmittal_status(transmittal_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown transmittal action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(row["contract_id"], f"transmittal_{action}", row["reference"])
        return redirect(back)

    def transmittals_csv(self, contract_id: int, query: Query) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        as_of = (query.get("as_of") or "").strip()
        if not as_of:
            return error_page(
                ["as_of is required: declare the date overdue is judged at (YYYY-MM-DD) — nothing was exported"],
                status=400,
            )
        try:
            rows = self.store.list_transmittals(contract_id, as_of)
        except ValueError as exc:
            return error_page([str(exc)], status=400)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "subject",
                "recipient",
                "sent_date",
                "ack_days",
                "ack_due_date",
                "ack_date",
                "ack_by",
                "state",
                "days_overdue",
                "days_late",
                "status",
                "notes",
            ]
        )
        for r in rows:
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    _safe_csv_cell(r["subject"]),
                    _safe_csv_cell(r["recipient"]),
                    r["sent_date"],
                    r["ack_days"],
                    r["ack_due_date"],
                    r["ack_date"],
                    _safe_csv_cell(r["ack_by"]),
                    r["state"],
                    "" if r["days_overdue"] is None else r["days_overdue"],
                    "" if r["days_late"] is None else r["days_late"],
                    r["status"],
                    _safe_csv_cell(r["notes"]),
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=transmittals-{contract_id}.csv"},
        )

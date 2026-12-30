"""Management meeting register page (SPD GCC 34)."""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from ..store_fields import iso_or_compact_date
from ..store_meetings import ENTRY_FIELDS
from .common import Form, PageHost, Query, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import open_register_page

_REQUIRED_LABELS = {
    "project_manager": "required by the Project Manager",
    "contractor": "required by the Contractor",
}
_RESPONSIBLE_LABELS = {
    "project_manager": "Project Manager",
    "contractor": "Contractor",
    "employer": "Employer",
    "other_named": "other party named in the action",
}
_FIELDS = ENTRY_FIELDS


class MeetingsMixin(PageHost):
    def meetings_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "meetings")
        if error is not None:
            return error
        rows = self.store.list_meetings(contract_id)
        counts = self.store.meeting_action_counts(contract_id, as_of)
        owner_lines = "".join(
            f"<p>{esc(o['owner'])}: open {o['open']} | done {o['done']} | "
            + (f"overdue {o['overdue']} as of {as_of.isoformat()}" if as_of else "overdue not counted")
            + "</p>"
            for o in self.store.meeting_action_owner_counts(contract_id, as_of)
        )
        overdue = (
            f"overdue {counts['overdue']} as of {as_of.isoformat()}"
            if as_of is not None
            else "overdue not counted (choose an as-of date)"
        )
        blocks = [self._meeting_block(m, as_of) for m in rows]
        required_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _REQUIRED_LABELS.items())
        body = f"""
<h1>Management meetings</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Project Manager or the Contractor may require the other to
attend a management meeting, whose business is to review the
plans for the remaining work and to deal with matters raised by
the early warning procedure (GCC 34.1). The Project Manager
records the business of the meetings and gives copies of the
record to those who attended and to the Employer, and the
responsibility of the parties for the actions to be taken is
decided by the Project Manager at the meeting or after it and
told in writing to all who attended (GCC 34.2).
Source: SPD Small Works Sep 2025 GCC 34
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
There is no default choice: choose who required the meeting and
who is responsible for each action, and record everything as it
happened. Each action has an owner named by name, written by you,
and may be linked to one BOQ item of the contract (a code that
does not exist is refused by name, and blank means not linked and
is named as such). Overdue is judged only at an as-of date you
write, and the CSV export requires that date.</p>
<p>Actions: open {counts["open"]} | done {counts["done"]} | {overdue}</p>
{owner_lines}
<p><a href='/contracts/{contract_id}/meetings.csv?as_of={esc(as_of_raw)}'>Export actions</a></p>
<form method='get' action='/contracts/{contract_id}/meetings'>
<label>As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>Show</button></form>
{"".join(blocks) or "<p>no management meetings recorded yet.</p>"}
<div class='card'><h2>New management meeting</h2>
<form method='post' action='/contracts/{contract_id}/meetings'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Required by *</label>
<select name='required_by' required><option value=''>— choose —</option>{required_options}</select></div>
<div><label>Meeting date *</label>
<input name='meeting_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Business *</label><input name='business' required></div>
</div><button>Record meeting</button></form></div>"""
        return page("Management meetings", body)

    def _meeting_block(self, m: dict[str, Any], as_of: date | None) -> str:
        standing = m["status"] == "standing"
        if m["record_provided_date"]:
            record = f"record copy provided to those who attended and the Employer {esc(m['record_provided_date'])}"
        elif as_of is not None:
            waited = (as_of - date.fromisoformat(m["meeting_date"])).days
            record = f"awaiting record copy {waited} days as of {as_of.isoformat()}"
        else:
            record = "awaiting record copy (choose an as-of date to count the wait)"
        actions = "".join(self._meeting_action_block(a, as_of) for a in self.store.list_meeting_actions(m["id"]))
        responsible_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _RESPONSIBLE_LABELS.items())
        action = "cancel" if standing else "restore"
        label = "Cancel meeting with reason" if standing else "Restore meeting with reason"
        return f"""
<div class='card'><h2>{esc(m["reference"])}</h2>
<p>Status: <strong>{"standing" if standing else "cancelled with reason"}</strong><br>
{esc(_REQUIRED_LABELS.get(m["required_by"], m["required_by"]))} |
Date: {esc(m["meeting_date"])}<br>
{esc(m["business"])}<br>{record}</p>
{actions}
<form method='post' action='/meetings/{m["id"]}/record'>
<input name='record_provided_date' placeholder='Record copy date YYYY-MM-DD' required>
<button class='secondary'>Record copy provided</button></form>
<form method='post' action='/meetings/{m["id"]}/withdraw-record'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw record copy</button></form>
<form method='post' action='/meetings/{m["id"]}/actions'>
<input name='reference' placeholder='Action reference' required>
<input name='action' placeholder='Action to be taken' required>
<select name='responsible' required><option value=''>— responsible —</option>{responsible_options}</select>
<input name='owner_name' placeholder='Owner (named person)' required>
<input name='boq_item_code' placeholder='BOQ item code (blank = not linked)'>
<input name='decided_date' placeholder='Decided in writing YYYY-MM-DD' required>
<input name='due_date' placeholder='Due date YYYY-MM-DD' required>
<button class='secondary'>Record action</button></form>
<form method='post' action='/meetings/{m["id"]}/correct'>
<input name='business' value='{esc(m["business"])}' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct business</button></form>
<form method='post' action='/meetings/{m["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(m["history"])}</small></p></div>"""

    def _meeting_action_block(self, a: dict[str, Any], as_of: date | None) -> str:
        standing = a["status"] == "standing"
        if a["done_date"]:
            state = f"done {esc(a['done_date'])}"
        elif as_of is not None and a["due_date"] < as_of.isoformat():
            late = (as_of - date.fromisoformat(a["due_date"])).days
            state = f"open — overdue by {late} day(s) as of {as_of.isoformat()}"
        else:
            state = "open"
        action = "cancel" if standing else "restore"
        label = "Cancel action with reason" if standing else "Restore action with reason"
        return f"""
<div class='card'><h3>{esc(a["reference"])}</h3>
<p>{esc(a["action"])}<br>
Responsible: {esc(_RESPONSIBLE_LABELS.get(a["responsible"], a["responsible"]))} |
Owner: {esc(a["owner_name"] or "owner not recorded")} |
BOQ item: {esc(a["boq_item_code"] or "not linked")} |
Decided in writing: {esc(a["decided_date"])} |
Due: {esc(a["due_date"])}<br>
Status: <strong>{"standing" if standing else "cancelled with reason"}</strong> | {state}</p>
<form method='post' action='/meeting-actions/{a["id"]}/correct'>
<input name='owner_name' value='{esc(a["owner_name"] or "")}' placeholder='Owner' required>
<input name='boq_item_code' value='{esc(a["boq_item_code"] or "")}' placeholder='BOQ item code (blank = not linked)'>
<input name='due_date' value='{esc(a["due_date"])}' placeholder='Due YYYY-MM-DD' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct owner/BOQ/due</button></form>
<form method='post' action='/meeting-actions/{a["id"]}/done'>
<input name='done_date' placeholder='Done date YYYY-MM-DD' required>
<button class='secondary'>Mark done</button></form>
<form method='post' action='/meeting-actions/{a["id"]}/withdraw-done'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw done</button></form>
<form method='post' action='/meeting-actions/{a["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(a["history"])}</small></p></div>"""

    def create_meeting(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_meeting(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/meetings")
        self.store.audit(contract_id, "meeting", fields["reference"])
        return redirect(f"/contracts/{contract_id}/meetings")

    def meeting_action(self, meeting_id: int, form: Form, action: str) -> Response:
        row = self.store.get_meeting(meeting_id)
        if not row:
            return error_page(["meeting not found"], status=404)
        try:
            if action == "record":
                self.store.record_meeting_record(
                    meeting_id, {"record_provided_date": _first(form, "record_provided_date")}
                )
            elif action == "withdraw-record":
                self.store.withdraw_meeting_record(meeting_id, {"reason": _first(form, "reason")})
            elif action == "actions":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "reference",
                        "action",
                        "responsible",
                        "owner_name",
                        "boq_item_code",
                        "decided_date",
                        "due_date",
                    )
                }
                self.store.create_meeting_action(meeting_id, fields)
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("business", "reason")}
                self.store.correct_meeting(meeting_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown meeting action {action}"], status=404)
                self.store.set_meeting_status(meeting_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/meetings")
        self.store.audit(row["contract_id"], f"meeting_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/meetings")

    def meeting_action_item(self, action_id: int, form: Form, action: str) -> Response:
        row = self.store.get_meeting_action(action_id)
        if not row:
            return error_page(["meeting action not found"], status=404)
        meeting = self.store.get_meeting(row["meeting_id"])
        contract_id = meeting["contract_id"] if meeting else 0
        try:
            if action == "done":
                self.store.mark_meeting_action_done(action_id, {"done_date": _first(form, "done_date")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("owner_name", "boq_item_code", "due_date", "reason")}
                self.store.correct_meeting_action(action_id, fields)
            elif action == "withdraw-done":
                self.store.withdraw_meeting_action_done(action_id, {"reason": _first(form, "reason")})
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown meeting action {action}"], status=404)
                self.store.set_meeting_action_status(action_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/meetings")
        self.store.audit(contract_id, f"meeting_action_{action}", row["reference"])
        return redirect(f"/contracts/{contract_id}/meetings")

    def meetings_csv(self, contract_id: int, query: Query) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        as_of_raw = str(query.get("as_of") or "").strip()
        if not as_of_raw:
            return error_page(
                ["as_of is required: declare the date overdue is judged at (YYYY-MM-DD) — nothing was exported"],
                status=400,
            )
        try:
            as_of = iso_or_compact_date(as_of_raw)
        except ValueError:
            return error_page([f"as_of {as_of_raw!r} is not a YYYY-MM-DD date — refused"], status=400)
        as_of_raw = as_of.isoformat()  # compact 20270112 judges/writes as 2027-01-12
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "meeting_reference",
                "meeting_date",
                "action_reference",
                "action",
                "responsible",
                "owner_name",
                "boq_item_code",
                "decided_date",
                "due_date",
                "done_date",
                "state",
                "days_overdue",
                "as_of",
                "status",
            ]
        )
        for m in self.store.list_meetings(contract_id):
            for a in self.store.list_meeting_actions(m["id"]):
                if a["done_date"]:
                    state, overdue_days = "done", ""
                elif m["status"] == "standing" and a["status"] == "standing" and a["due_date"] < as_of_raw:
                    state = "overdue"
                    overdue_days = str((as_of - date.fromisoformat(a["due_date"])).days)
                else:
                    state, overdue_days = "open", ""
                writer.writerow(
                    [
                        _safe_csv_cell(m["reference"]),
                        m["meeting_date"],
                        _safe_csv_cell(a["reference"]),
                        _safe_csv_cell(a["action"]),
                        a["responsible"],
                        _safe_csv_cell(a["owner_name"] or ""),
                        _safe_csv_cell(a["boq_item_code"] or ""),
                        a["decided_date"],
                        a["due_date"],
                        a["done_date"] or "",
                        state,
                        overdue_days,
                        as_of_raw,
                        a["status"],
                    ]
                )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=meeting-actions-{contract_id}.csv"},
        )

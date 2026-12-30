"""Commencement and approved Program register page (SPD GCC 16.1)."""

from __future__ import annotations

from typing import Any

from ..store_commencement import (
    COMMENCEMENTS,
    ENTRY_FIELDS,
    PROGRAM_STATES,
    commencement_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "program_state",
    "approval_reference",
    "approval_date",
    "commencement",
    "commenced_date",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _state_inputs() -> str:
    return f"""
<div><label>Program state *</label>
<select name='program_state' required>
<option value=''>choose</option>{_options(PROGRAM_STATES)}
</select></div>
<div><label>Approval reference</label>
<input name='approval_reference'></div>
<div><label>Approval date</label>
<input name='approval_date' placeholder='YYYY-MM-DD'></div>
<div><label>Commencement *</label>
<select name='commencement' required>
<option value=''>choose</option>{_options(COMMENCEMENTS)}
</select></div>
<div><label>Commenced date</label>
<input name='commenced_date' placeholder='YYYY-MM-DD'></div>"""


class CommencementMixin(PageHost):
    def commencement_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_commencement(contract_id)
        totals = self.store.commencement_totals(contract_id)
        blocks = [self._commencement_block(row) for row in rows]
        body = f"""
<h1>Commencement &amp; Program</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor may commence execution of the Works on the
Start Date and shall carry them out in accordance with the
Program submitted by the Contractor, as updated with the
approval of the Project Manager, and complete them by the
Intended Completion Date (GCC 16.1). Program state and
commencement are chosen explicitly, and commencement after
the Start Date is named with the number of days without
inventing a breach, because the clause sets no last day for
commencing.
Source: World Bank SPD Small Works GCC 16.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor may commence execution of the Works on the
Start Date and shall carry out the Works in accordance with
the Program submitted by the Contractor, as updated with the
approval of the Project Manager, and complete them by the
Intended Completion Date.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Commenced</th>
<th>Not commenced</th><th>Program approved</th>
<th>Awaiting approval</th>
<th>On Start Date</th>
<th>After Start Date</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["commenced"]}</td>
<td class='num'>{totals["not_commenced"]}</td>
<td class='num'>{totals["program_approved"]}</td>
<td class='num'>{totals["awaiting_approval"]}</td>
<td class='num'>{totals["on_start_date"]}</td>
<td class='num'>{totals["after_start_date"]}</td></tr></table></div>
{"".join(blocks) or "<p>no commencement entries yet.</p>"}
<div class='card'><h2>New commencement entry</h2>
<form method='post' action='/contracts/{contract_id}/commencement'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Section *</label><input name='section' required></div>
<div><label>Start Date *</label>
<input name='start_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Intended Completion Date *</label>
<input name='intended_completion_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Program reference *</label>
<input name='program_reference' required></div>
<div><label>Program submitted date *</label>
<input name='program_submitted_date' placeholder='YYYY-MM-DD' required></div>
{_state_inputs()}
</div>
<button>Record commencement</button></form></div>"""
        return page("Commencement and approved Program", body)

    def _commencement_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["section"])}</h2>
<p>Start Date: {esc(row["start_date"])} |
Intended Completion: {esc(row["intended_completion_date"])}<br>
Program: {esc(row["program_reference"])}
submitted {esc(row["program_submitted_date"])} —
{esc(PROGRAM_STATES[row["program_state"]])}
{esc(row["approval_reference"])} {esc(row["approval_date"])}<br>
Commencement: {esc(COMMENCEMENTS[row["commencement"]])}
{esc(row["commenced_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(commencement_standing(row))}</strong></p>
<form method='post' action='/commencement/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct state</button></form>
<form method='post' action='/commencement/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_commencement(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_commencement(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/commencement")
        self.store.audit(contract_id, "commencement", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/commencement")

    def commencement_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_commencement(entry_id)
        if not row:
            return error_page(["commencement entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_commencement(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_commencement_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown commencement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/commencement")
        self.store.audit(row["contract_id"], f"commencement_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/commencement")

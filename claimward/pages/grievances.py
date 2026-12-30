"""Contractor's Personnel grievance register page (SPD GCC 9.4.19)."""

from __future__ import annotations

from typing import Any

from ..store_grievances import ENTRY_FIELDS, MECHANISM_BASES, RAISED_BY, grievance_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class GrievancesMixin(PageHost):
    def grievances_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_grievances(contract_id)
        totals = self.store.grievance_totals(contract_id)
        blocks = [self._grievance_block(row) for row in rows]
        body = f"""
<h1>Personnel grievances</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall have a grievance mechanism for his
Personnel, and for workers' organizations where relevant
(GCC 9.4.17), to raise workplace concerns. The mechanism
addresses concerns promptly through an understandable and
transparent process that gives timely feedback in a language
those concerned understand, without any retribution, and
independently and objectively. Personnel are informed of the
mechanism at engagement and of the measures to protect them
against any reprisal for using it, and the mechanism does
not prevent access to other judicial or administrative
remedies; an existing mechanism may be used, supplemented by
contract-specific arrangements (GCC 9.4.19). Missing feedback
is named as awaiting feedback, and no day count is invented
for "promptly".
Source: World Bank SPD Small Works GCC 9.4.19
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Awaiting feedback</th>
<th>Feedback given</th><th>Personnel</th>
<th>Workers' organization</th>
<th>Not informed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["awaiting_feedback"]}</td>
<td class='num'>{totals["feedback_given"]}</td>
<td class='num'>{totals["contractor_personnel"]}</td>
<td class='num'>{totals["workers_organization"]}</td>
<td class='num'>{totals["not_informed"]}</td></tr></table></div>
{"".join(blocks) or "<p>No grievances yet.</p>"}
<div class='card'><h2>New grievance</h2>
<form method='post' action='/contracts/{contract_id}/grievances'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Raised by *</label>
<select name='raised_by' required>
<option value=''>Choose</option>{_options(RAISED_BY)}
</select></div>
<div><label>Concern *</label><input name='concern' required></div>
<div><label>Raised date *</label>
<input name='raised_date' type='date' required></div>
<div><label>Feedback language *</label>
<input name='feedback_language' required></div>
<div><label>Informed at engagement *</label>
<select name='informed_at_engagement' required>
<option value=''>Choose</option>
<option value='yes'>Yes</option>
<option value='no'>No</option></select></div>
<div><label>Mechanism basis *</label>
<select name='mechanism_basis' required>
<option value=''>Choose</option>{_options(MECHANISM_BASES)}
</select></div>
<div><label>Reprisal protection *</label>
<input name='reprisal_protection' required></div>
<div><label>Feedback date</label>
<input name='feedback_date' type='date'></div>
<div><label>Outcome</label><input name='outcome'></div>
</div>
<button>Record grievance</button></form></div>"""
        return page("Personnel grievances", body)

    def _grievance_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>Grievance {esc(row["reference"])} — {esc(row["concern"])}</h2>
<p>Raised by: {esc(RAISED_BY[row["raised_by"]])} |
{esc(row["raised_date"])}<br>
Basis: {esc(MECHANISM_BASES[row["mechanism_basis"]])}<br>
Reprisal protection: {esc(row["reprisal_protection"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(grievance_standing(row))}</strong></p>
<form method='post' action='/grievances/{row["id"]}/correct'>
<div class='grid'>
<div><label>Feedback date</label>
<input name='feedback_date' type='date'></div>
<div><label>Outcome</label><input name='outcome'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct feedback</button></form>
<form method='post' action='/grievances/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_grievance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_grievance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/grievances")
        self.store.audit(contract_id, "grievance", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/grievances")

    def grievance_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_grievance(entry_id)
        if not row:
            return error_page(["grievance entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("feedback_date", "outcome", "reason")}
                self.store.correct_grievance(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_grievance_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown grievance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/grievances")
        self.store.audit(row["contract_id"], f"grievance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/grievances")

"""Sectional completion register page (SPD GCC 2.2)."""

from __future__ import annotations

from typing import Any

from ..store_sectional_completion import ENTRY_FIELDS, sectional_completion_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("completion_state", "completion_date", "certificate_reference", "reason")


class SectionalCompletionMixin(PageHost):
    def sectional_completion_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sectional_completion(contract_id)
        totals = self.store.sectional_completion_totals(contract_id)
        blocks = [self._sectional_completion_block(row) for row in rows]
        body = f"""
<h1>Sectional completion</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If sectional completion is specified in the PCC, references in
the GCC to the Works, the Completion Date and the Intended
Completion Date apply to any Section of the Works, other than
references to the Completion Date and the Intended Completion
Date for the whole Works (GCC 2.2). Each record is one Section of
the Works: the section name and its scope as written, the PCC
reference in which sectional completion is specified as written
with no text invented, and the section's own Intended Completion
Date. A standing record named for the whole Works is refused,
naming GCC 2.2, because the whole-Works dates are the stated
exception, not a Section. Completion is chosen explicitly with
no default: completed, with its Completion Date and certificate
reference together, or not yet completed, with neither field, and
named as awaiting its own Completion Date. A completed Section is
named on time if its date is on or before the Intended Completion
Date, and late by the exact number of days if after it, and no
compensation amount is invented.
Source: World Bank SPD Small Works GCC 2.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Completed</th>
<th>Not yet completed</th><th>On time</th>
<th>Late</th><th>Late days</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["completed"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["on_time"]}</td>
<td class='num'>{totals["late"]}</td>
<td class='num'>{totals["late_days"]}</td></tr></table></div>
{"".join(blocks) or "<p>no sections yet.</p>"}
<div class='card'><h2>New section</h2>
<form method='post' action='/contracts/{contract_id}/sectional-completion'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Section name *</label><input name='section_name' required></div>
<div><label>Scope *</label><input name='scope' required></div>
<div><label>PCC reference *</label>
<input name='pcc_reference' required></div>
<div><label>Intended Completion Date *</label>
<input name='intended_completion_date' type='date' required></div>
<div><label>Completion *</label>
<select name='completion_state' required>
<option value=''>choose</option>
<option value='completed'>completed</option>
<option value='not_yet'>not yet completed</option></select></div>
<div><label>Completion Date</label>
<input name='completion_date' type='date'></div>
<div><label>Certificate reference</label>
<input name='certificate_reference'></div>
</div>
<button>Record section</button></form></div>"""
        return page("Sectional completion", body)

    def _sectional_completion_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>Section {esc(row["reference"])} — {esc(row["section_name"])}</h2>
<p>{esc(row["scope"])}<br>
PCC reference: {esc(row["pcc_reference"])}<br>
Intended {esc(row["intended_completion_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(sectional_completion_standing(row))}</strong></p>
<form method='post' action='/sectional-completion/{row["id"]}/correct'>
<div class='grid'>
<div><label>Completion *</label>
<select name='completion_state' required>
<option value=''>choose</option>
<option value='completed'>completed</option>
<option value='not_yet'>not yet completed</option></select></div>
<div><label>Completion Date</label>
<input name='completion_date' type='date'></div>
<div><label>Certificate reference</label>
<input name='certificate_reference'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct completion</button></form>
<form method='post' action='/sectional-completion/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sectional_completion(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sectional_completion(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sectional-completion")
        self.store.audit(contract_id, "sectional_completion", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sectional-completion")

    def sectional_completion_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sectional_completion(entry_id)
        if not row:
            return error_page(["sectional completion entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_sectional_completion(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sectional_completion_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown sectional completion action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sectional-completion")
        self.store.audit(row["contract_id"], f"sectional_completion_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sectional-completion")

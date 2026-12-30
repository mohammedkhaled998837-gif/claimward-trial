"""Forced labor register page (SPD GCC 9.4.14)."""

from __future__ import annotations

from typing import Any

from ..store_forced_labor import EMPLOYERS, ENTRY_FIELDS, INCIDENT_FORMS, forced_labor_standing
from .common import Form, PageHost, Response, _first, _incident_fields, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "review_state",
    "review_date",
    "review_outcome",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class ForcedLaborMixin(PageHost):
    def forced_labor_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_forced_labor(contract_id)
        totals = self.store.forced_labor_totals(contract_id)
        blocks = [self._forced_labor_block(row) for row in rows]
        body = f"""
<h1>Forced labor</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor, including Subcontractors, shall not employ
forced labor: work that is not voluntary and is imposed under
threat of force or penalty, including bonded or debt-linked
labor. Nor shall anyone be employed who has been a victim of
trafficking in persons as the clause defines it (GCC 9.4.14).
Each entry is one employment control measure: the employer is
chosen explicitly (Contractor or Subcontractor) with no
default, and the work group, place and control measure are
written as they are. The review state is chosen explicitly:
reviewed, with a date and outcome, or not yet reviewed and
named as such, and no review period is invented. The incident
state is chosen explicitly: none, or occurred, with its form
from the clause's two words (forced labor or trafficking), its
date, description and action taken, and named against the
clause.
Source: World Bank SPD Small Works GCC 9.4.14
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor, including its Subcontractors, shall not employ
or engage forced labor, and no persons shall be employed who
have been subject to trafficking, GCC 9.4.14.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Reviewed</th>
<th>Not yet reviewed</th>
<th>Incidents</th><th>No incident</th>
<th>Contractor</th><th>Subcontractor</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["reviewed"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["incidents"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["subcontractor"]}</td></tr></table></div>
{"".join(blocks) or "<p>no controls yet.</p>"}
<div class='card'><h2>New control</h2>
<form method='post' action='/contracts/{contract_id}/forced-labor'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Employer *</label>
<select name='employer' required>
<option value=''>choose</option>{_options(EMPLOYERS)}
</select></div>
<div><label>Work group *</label><input name='work_group' required></div>
<div><label>Place *</label><input name='place' required></div>
<div><label>Control measure *</label>
<input name='control_measure' required></div>
<div><label>Effective date *</label>
<input name='effective_date' type='date' required></div>
<div><label>Review state *</label>
<select name='review_state' required>
<option value=''>choose</option>
<option value='reviewed'>reviewed</option>
<option value='not_yet'>not yet reviewed</option></select></div>
<div><label>Review date</label>
<input name='review_date' type='date'></div>
<div><label>Review outcome</label><input name='review_outcome'></div>
{_incident_fields(INCIDENT_FORMS)}
<div><label>Action taken</label><input name='incident_action'></div>
</div>
<button>Record control</button></form></div>"""
        return page("Forced labor", body)

    def _forced_labor_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>Control {esc(row["reference"])} — {esc(row["work_group"])}</h2>
<p>Employer: {esc(EMPLOYERS[row["employer"]])} |
{esc(row["place"])}<br>
Control measure: {esc(row["control_measure"])}<br>
Effective: {esc(row["effective_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(forced_labor_standing(row))}</strong></p>
<form method='post' action='/forced-labor/{row["id"]}/correct'>
<div class='grid'>
<div><label>Review state *</label>
<select name='review_state' required>
<option value=''>choose</option>
<option value='reviewed'>reviewed</option>
<option value='not_yet'>not yet reviewed</option></select></div>
<div><label>Review date</label>
<input name='review_date' type='date'></div>
<div><label>Review outcome</label><input name='review_outcome'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct review state</button></form>
<form method='post' action='/forced-labor/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_forced_labor(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_forced_labor(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/forced-labor")
        self.store.audit(contract_id, "forced_labor", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/forced-labor")

    def forced_labor_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_forced_labor(entry_id)
        if not row:
            return error_page(["forced labor entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_forced_labor(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_forced_labor_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown forced labor action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/forced-labor")
        self.store.audit(row["contract_id"], f"forced_labor_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/forced-labor")

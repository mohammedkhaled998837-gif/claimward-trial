"""Disorderly conduct prevention register page (SPD GCC 9.4.5)."""

from __future__ import annotations

from typing import Any

from ..store_disorderly_conduct import CONDUCT_TYPES, ENTRY_FIELDS, disorderly_conduct_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import review_inputs

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "review_state",
    "review_date",
    "review_result",
    "incident_state",
    "incident_date",
    "incident_description",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class DisorderlyConductMixin(PageHost):
    def disorderly_conduct_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_disorderly_conduct(contract_id)
        totals = self.store.disorderly_conduct_totals(contract_id)
        blocks = [self._disorderly_conduct_block(row) for row in rows]
        body = f"""
<h1>Disorderly conduct prevention</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall at all times during the Contract use its
best endeavors to prevent any unlawful, riotous or disorderly
conduct by or amongst its Personnel (GCC 9.4.5). Each record is
one prevention measure: the conduct type chosen explicitly from
the clause's three words with no default, the measure, the
personnel group, the place, the responsible person and the date
the measure takes effect. The review state is chosen explicitly:
reviewed with a date and a result, or not yet reviewed and named
as such, and no review period is invented for the words "at all
times". The incident state is chosen explicitly: no incident
recorded, or one occurred with its date and description, so a
measure that failed is named, not hidden.
Source: World Bank SPD Small Works GCC 9.4.5
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall at all times during the progress of the
Contract use its best endeavors to prevent any unlawful,
riotous or disorderly conduct or behavior by or amongst the
Contractor's Personnel, GCC 9.4.5.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Unlawful</th>
<th>Riotous</th><th>Disorderly</th>
<th>Reviewed</th><th>Not yet reviewed</th>
<th>No incident</th><th>Incident occurred</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["unlawful"]}</td>
<td class='num'>{totals["riotous"]}</td>
<td class='num'>{totals["disorderly"]}</td>
<td class='num'>{totals["reviewed"]}</td>
<td class='num'>{totals["not_reviewed"]}</td>
<td class='num'>{totals["no_incident"]}</td>
<td class='num'>{totals["incident_occurred"]}</td></tr></table></div>
{"".join(blocks) or "<p>no measures yet.</p>"}
<div class='card'><h2>New prevention measure</h2>
<form method='post' action='/contracts/{contract_id}/disorderly-conduct'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Conduct type *</label>
<select name='conduct_type' required>
<option value=''>choose</option>{_options(CONDUCT_TYPES)}
</select></div>
<div><label>Measure *</label><input name='measure' required></div>
<div><label>Personnel group *</label>
<input name='personnel_group' required></div>
<div><label>Place *</label><input name='place' required></div>
<div><label>Responsible *</label><input name='responsible' required></div>
<div><label>Effective date *</label>
<input name='effective_date' type='date' required></div>
{review_inputs()}
<div><label>Incident state *</label>
<select name='incident_state' required>
<option value=''>choose</option>
<option value='none'>no incident recorded</option>
<option value='occurred'>incident occurred</option></select></div>
<div><label>Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>Incident description</label>
<input name='incident_description'></div>
</div>
<button>Record measure</button></form></div>"""
        return page("Disorderly conduct prevention", body)

    def _disorderly_conduct_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>Measure {esc(row["reference"])} — {esc(row["measure"])}</h2>
<p>Conduct: {esc(CONDUCT_TYPES[row["conduct_type"]])} |
{esc(row["personnel_group"])} | {esc(row["place"])}<br>
Responsible: {esc(row["responsible"])} |
Effective {esc(row["effective_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(disorderly_conduct_standing(row))}</strong></p>
<form method='post' action='/disorderly-conduct/{row["id"]}/correct'>
<div class='grid'>
{review_inputs()}
<div><label>Incident state *</label>
<select name='incident_state' required>
<option value=''>choose</option>
<option value='none'>no incident recorded</option>
<option value='occurred'>incident occurred</option></select></div>
<div><label>Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>Incident description</label>
<input name='incident_description'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct review and incident</button></form>
<form method='post' action='/disorderly-conduct/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_disorderly_conduct(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_disorderly_conduct(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/disorderly-conduct")
        self.store.audit(contract_id, "disorderly_conduct", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/disorderly-conduct")

    def disorderly_conduct_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_disorderly_conduct(entry_id)
        if not row:
            return error_page(["disorderly conduct entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_disorderly_conduct(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_disorderly_conduct_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown disorderly conduct action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/disorderly-conduct")
        self.store.audit(row["contract_id"], f"disorderly_conduct_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/disorderly-conduct")

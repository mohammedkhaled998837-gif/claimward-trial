"""Alcoholic liquor or drugs register page (SPD GCC 9.4.11)."""

from __future__ import annotations

from typing import Any

from ..store_alcohol_drugs import (
    ACTOR_GROUPS,
    ACTS,
    ENTRY_FIELDS,
    INCIDENT_STATES,
    REVIEW_STATES,
    SUBSTANCE_TYPES,
    alcohol_drugs_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class AlcoholDrugsMixin(PageHost):
    def alcohol_drugs_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_alcohol_drugs(contract_id)
        totals = self.store.alcohol_drugs_totals(contract_id)
        blocks = [self._control_block(row) for row in rows]
        body = f"""
<h1>Alcoholic liquor or drugs</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall not import, sell, give, barter, or otherwise
dispose of any alcoholic liquor or drugs, nor allow the Contractor's
Personnel to do so, otherwise than in accordance with the laws of
the Country. The substance, the act, and the actor group are chosen
explicitly, with no default, and the place, the control measure, and
the reference to the laws of the Country are written as they are,
and no law is invented. The review state is explicit, and "not yet
reviewed" is called that without an invented review period, and an
incident that occurred is called that against GCC 9.4.11.
Source: World Bank SPD Small Works GCC 9.4.11
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall not, otherwise than in accordance with
the laws of the Country, import, sell, give, barter or
otherwise dispose of any alcoholic liquor or drugs, or permit
or allow the same by Contractor's Personnel, GCC 9.4.11.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Alcoholic liquor</th>
<th>Drugs</th><th>Reviewed</th>
<th>Not yet reviewed</th><th>No incident</th>
<th>Incident occurred</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["alcoholic_liquor"]}</td>
<td class='num'>{totals["drugs"]}</td>
<td class='num'>{totals["reviewed"]}</td>
<td class='num'>{totals["not_yet_reviewed"]}</td>
<td class='num'>{totals["no_incident"]}</td>
<td class='num'>{totals["incident_occurred"]}</td></tr></table></div>
{"".join(blocks) or "<p>no prohibition controls yet.</p>"}
<div class='card'><h2>New prohibition control</h2>
<form method='post' action='/contracts/{contract_id}/alcohol-drugs'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Substance *</label>
<select name='substance_type' required>
<option value=''>choose</option>{_options(SUBSTANCE_TYPES)}
</select></div>
<div><label>Act *</label>
<select name='act' required>
<option value=''>choose</option>{_options(ACTS)}
</select></div>
<div><label>Actor group *</label>
<select name='actor_group' required>
<option value=''>choose</option>{_options(ACTOR_GROUPS)}
</select></div>
<div><label>Place *</label><input name='place' required></div>
<div><label>Control measure *</label>
<input name='control_measure' required></div>
<div><label>Laws-of-the-Country reference *</label>
<input name='law_reference' required></div>
<div><label>Effective date *</label>
<input name='effective_date' type='date' required></div>
<div><label>Review state *</label>
<select name='review_state' required>
<option value=''>choose</option>{_options(REVIEW_STATES)}
</select></div>
<div><label>Review date</label>
<input name='review_date' type='date'></div>
<div><label>Review outcome</label>
<input name='review_outcome'></div>
<div><label>Incident state *</label>
<select name='incident_state' required>
<option value=''>choose</option>{_options(INCIDENT_STATES)}
</select></div>
<div><label>Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>Incident description</label>
<input name='incident_description'></div>
<div><label>Action taken</label>
<input name='incident_action'></div>
</div>
<button>Record control</button></form></div>"""
        return page("Alcoholic liquor or drugs", body)

    def _control_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["place"])}</h2>
<p>{esc(SUBSTANCE_TYPES.get(row["substance_type"], row["substance_type"]))} |
{esc(ACTS.get(row["act"], row["act"]))} |
{esc(ACTOR_GROUPS.get(row["actor_group"], row["actor_group"]))}<br>
Control measure: {esc(row["control_measure"])}<br>
Law reference: {esc(row["law_reference"])}<br>
From: {esc(row["effective_date"])}<br>
Review: {esc(REVIEW_STATES.get(row["review_state"], row["review_state"]))}
{esc(row["review_date"])} {esc(row["review_outcome"])}<br>
Incident: {esc(INCIDENT_STATES.get(row["incident_state"], row["incident_state"]))}
{esc(row["incident_date"])} {esc(row["incident_description"])}
{esc(row["incident_action"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(alcohol_drugs_standing(row))}</strong></p>
<form method='post' action='/alcohol-drugs/{row["id"]}/correct'>
<div class='grid'>
<div><label>Review state *</label>
<select name='review_state' required>
<option value=''>choose</option>{_options(REVIEW_STATES)}
</select></div>
<div><label>Review date</label>
<input name='review_date' type='date'></div>
<div><label>Review outcome</label>
<input name='review_outcome'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct review state</button></form>
<form method='post' action='/alcohol-drugs/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_alcohol_drugs(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_alcohol_drugs(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/alcohol-drugs")
        self.store.audit(contract_id, "alcohol_drugs", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/alcohol-drugs")

    def alcohol_drugs_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_alcohol_drugs(entry_id)
        if not row:
            return error_page(["alcohol/drugs entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("review_state", "review_date", "review_outcome", "reason")}
                self.store.correct_alcohol_drugs(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_alcohol_drugs_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown alcohol/drugs action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/alcohol-drugs")
        self.store.audit(row["contract_id"], f"alcohol_drugs_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/alcohol-drugs")

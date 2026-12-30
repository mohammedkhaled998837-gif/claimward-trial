"""Repatriation register page (SPD GCC 9.4.4)."""

from __future__ import annotations

from typing import Any

from ..store_repatriation import (
    DEPARTURE_STATES,
    ENTRY_FIELDS,
    MAINTENANCE_STATES,
    PROVIDERS,
    repatriation_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_PROVISION_FIELDS = (
    "provider",
    "transport_means",
    "maintenance",
    "maintenance_description",
    "departure_state",
    "departure_date",
    "cost_amount",
    "cost_currency",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _provision_inputs() -> str:
    return f"""
<div><label>Provider *</label>
<select name='provider' required>
<option value=''>choose</option>{_options(PROVIDERS)}
</select></div>
<div><label>Transport means</label>
<input name='transport_means'></div>
<div><label>Temporary maintenance *</label>
<select name='maintenance' required>
<option value=''>choose</option>{_options(MAINTENANCE_STATES)}
</select></div>
<div><label>Maintenance description</label>
<input name='maintenance_description'></div>
<div><label>Departure *</label>
<select name='departure_state' required>
<option value=''>choose</option>{_options(DEPARTURE_STATES)}
</select></div>
<div><label>Departure date</label>
<input name='departure_date' type='date'></div>
<div><label>Cost amount</label><input name='cost_amount'></div>
<div><label>Cost currency</label>
<input name='cost_currency'></div>"""


class RepatriationMixin(PageHost):
    def repatriation_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_repatriation(contract_id)
        totals = self.store.repatriation_totals(contract_id)
        recoverable = "; ".join(
            f"{amount} {currency} recoverable" for currency, amount in sorted(totals["recoverable_by_currency"].items())
        )
        blocks = [self._repatriation_block(row) for row in rows]
        body = f"""
<h1>Repatriation</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall at its own expense provide the means of
repatriation to its Personnel at the Site to their home
countries, and suitable temporary maintenance from cessation of
employment to the programmed departure date. If the Contractor
defaults on the transport or the maintenance, the Employer may
provide the same and recover the cost from the Contractor
(GCC 9.4.4). The recoverable cost is recorded in its own
currency and is not mixed with another currency.
Source: World Bank SPD Small Works GCC 9.4.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Departed</th>
<th>Awaiting</th><th>Contractor</th>
<th>Employer on default</th><th>Not yet</th>
<th>Maintenance missing</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["departed"]}</td>
<td class='num'>{totals["awaiting_departure"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["employer_on_default"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["maintenance_missing"]}</td></tr></table>
<p>Recoverable from contractor:
<strong>{esc(recoverable or "none recorded")}</strong></p></div>
{"".join(blocks) or "<p>no repatriation entries yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/repatriation'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Person name *</label><input name='person_name' required></div>
<div><label>Home country *</label>
<input name='home_country' required></div>
<div><label>Cessation date *</label>
<input name='cessation_date' type='date' required></div>
<div><label>Programmed departure *</label>
<input name='programmed_departure_date' type='date' required></div>
{_provision_inputs()}
</div>
<button>Record entry</button></form></div>"""
        return page("Repatriation", body)

    def _repatriation_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["person_name"])}</h2>
<p>Home country: {esc(row["home_country"])} |
Cessation: {esc(row["cessation_date"])} |
Programmed: {esc(row["programmed_departure_date"])}<br>
Provider: {esc(PROVIDERS[row["provider"]])}<br>
Maintenance: {esc(MAINTENANCE_STATES[row["maintenance"]])}<br>
Departure: {esc(DEPARTURE_STATES[row["departure_state"]])}
{esc(row["departure_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(repatriation_standing(row))}</strong></p>
<form method='post' action='/repatriation/{row["id"]}/correct'>
<div class='grid'>
{_provision_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct provision</button></form>
<form method='post' action='/repatriation/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_repatriation(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_repatriation(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/repatriation")
        self.store.audit(contract_id, "repatriation", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/repatriation")

    def repatriation_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_repatriation(entry_id)
        if not row:
            return error_page(["repatriation entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _PROVISION_FIELDS}
                self.store.correct_repatriation(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_repatriation_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown repatriation action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/repatriation")
        self.store.audit(row["contract_id"], f"repatriation_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/repatriation")

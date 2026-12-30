"""Workers' organizations register page (SPD GCC 9.4.17)."""

from __future__ import annotations

from typing import Any

from ..store_workers_organizations import ENTRY_FIELDS, LAW_STATES, workers_organizations_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import incident_inputs

_FIELDS = ENTRY_FIELDS
_ARRANGEMENT_FIELDS = ("arrangement_state", "arrangement_date", "arrangement_detail", "not_influenced")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _arrangement_inputs() -> str:
    return """
<div><label>Arrangement state *</label>
<select name='arrangement_state' required>
<option value=''>choose</option>
<option value='provided'>provided / enabled</option>
<option value='not_yet'>not yet provided</option>
</select></div>
<div><label>Arrangement date</label>
<input name='arrangement_date' type='date'></div>
<div><label>Arrangement detail</label>
<input name='arrangement_detail'></div>
<div><label>Not influenced or controlled</label>
<select name='not_influenced'>
<option value=''>choose</option>
<option value='yes'>yes</option>
<option value='no'>no</option>
</select></div>"""


class WorkersOrganizationsMixin(PageHost):
    def workers_organizations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_workers_organizations(contract_id)
        totals = self.store.workers_organizations_totals(contract_id)
        blocks = [self._workers_organizations_block(row) for row in rows]
        body = f"""
<h1>Workers' organizations</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Where labor laws recognize workers' right to form organizations
of their choosing, join them, and bargain collectively without
interference, the Contractor shall comply with those laws, and
legally established organizations and legitimate representatives
shall be respected and provided with the information needed for
meaningful negotiation in a timely manner. Where the laws
substantially restrict workers' organizations, the Contractor
shall enable alternative means for expressing grievances and
protecting rights regarding working conditions and terms of
employment, and shall not seek to influence or control them.
Discrimination or retaliation against anyone who participates or
seeks to participate in the organizations, collective bargaining,
or the alternative mechanisms is prohibited. The law state is
chosen explicitly with no default, and the organization or means,
the personnel group, and the labor-law reference are recorded as
they are and no law is invented. The arrangement state is explicit
(provided, with a date and detail, or not yet provided, named
against the clause, with no interval invented for the words
"in a timely manner"), and the discrimination or retaliation
incident state is explicit (none, or occurred with a date, a
description, and the action taken).
Source: World Bank SPD Small Works GCC 9.4.17
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Recognizes</th>
<th>Substantially restricts</th><th>Provided</th>
<th>Not yet provided</th><th>No incident</th>
<th>Occurred</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["recognizes"]}</td>
<td class='num'>{totals["substantially_restricts"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["occurred"]}</td></tr></table></div>
{"".join(blocks) or "<p>no workers' organizations entries yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/workers-organizations'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Law state *</label>
<select name='law_state' required>
<option value=''>choose</option>{_options(LAW_STATES)}
</select></div>
<div><label>Organization or means *</label>
<input name='organization_name' required></div>
<div><label>Personnel group *</label>
<input name='personnel_group' required></div>
<div><label>Labor-law reference *</label>
<input name='law_reference' required></div>
<div><label>Effective date *</label>
<input name='effective_date' type='date' required></div>
{_arrangement_inputs()}
{incident_inputs("Retaliation incident state")}
</div>
<button>Record entry</button></form></div>"""
        return page("Workers' organizations", body)

    def _workers_organizations_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["organization_name"])}</h2>
<p>{esc(row["personnel_group"])} | Law state: {esc(row["law_state"])}<br>
Labor-law reference: {esc(row["law_reference"])}<br>
From: {esc(row["effective_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(workers_organizations_standing(row))}</strong></p>
<form method='post' action='/workers-organizations/{row["id"]}/correct'>
<div class='grid'>
{_arrangement_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct arrangement</button></form>
<form method='post' action='/workers-organizations/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_workers_organizations(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_workers_organizations(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/workers-organizations")
        self.store.audit(contract_id, "workers_organizations", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/workers-organizations")

    def workers_organizations_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_workers_organizations(entry_id)
        if not row:
            return error_page(["workers' organizations entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_ARRANGEMENT_FIELDS, "reason")}
                self.store.correct_workers_organizations(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_workers_organizations_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown workers' organizations action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/workers-organizations")
        self.store.audit(row["contract_id"], f"workers_organizations_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/workers-organizations")

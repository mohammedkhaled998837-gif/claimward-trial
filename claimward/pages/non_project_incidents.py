"""Non-project vehicle incidents page (Appendix B(l)(ii))."""

from __future__ import annotations

from functools import partial
from typing import Any

from ..store_non_project_incidents import ENTRY_FIELDS, non_project_incidents_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import vehicle_incident_inputs

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[2:]


_incident_inputs = partial(
    vehicle_incident_inputs,
    "vehicle_or_property",
    "Vehicle or property",
    "not yet recorded",
)


class NonProjectIncidentsMixin(PageHost):
    def non_project_incidents_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_non_project_incidents(contract_id)
        totals = self.store.non_project_incidents_totals(contract_id)
        blocks = [self._non_project_incidents_block(row) for row in rows]
        body = f"""
<h1>Non-project vehicle incidents</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports give traffic and road safety incidents
and accidents involving non-project vehicles or property
(also reported under immediate metrics): date, location,
damage, cause, follow-up (Appendix B(l)(ii)). Each record is
one incident: the reference, reporting period, vehicle or
property, location, damage and cause are written as they
are, the incident date must be a valid date as written, and
nothing is invented. Follow-up state is explicit, with no
default: done, with the follow-up as written; or not yet
recorded, with no follow-up text, and named as such against
the clause, and as the clause states no period, no period
is invented.
Source: World Bank SPD Small Works Appendix B(l)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Follow-up done</th>
<th>Not yet recorded</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["done"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no non-project vehicle incident records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/non-project-incidents'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_incident_inputs()}
</div>
<button>Record non-project vehicle incident</button></form></div>"""
        return page("Non-project vehicle incidents", body)

    def _non_project_incidents_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(non_project_incidents_standing(row))}</strong></p>
<form method='post' action='/non-project-incidents/{row["id"]}/correct'>
<div class='grid'>
{_incident_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct incident</button></form>
<form method='post' action='/non-project-incidents/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_non_project_incidents(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_non_project_incidents(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/non-project-incidents")
        self.store.audit(contract_id, "non_project_incidents", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/non-project-incidents")

    def non_project_incidents_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_non_project_incidents(entry_id)
        if not row:
            return error_page(["non-project incident entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_non_project_incidents(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_non_project_incidents_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown non-project incident action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/non-project-incidents")
        self.store.audit(row["contract_id"], f"non_project_incidents_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/non-project-incidents")

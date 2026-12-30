"""Project vehicle incidents page (Appendix B(l)(i))."""

from __future__ import annotations

from functools import partial
from typing import Any

from ..store_project_vehicle_incidents import ENTRY_FIELDS, project_vehicle_incident_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import vehicle_incident_inputs

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


_incident_inputs = partial(
    vehicle_incident_inputs,
    "vehicle_equipment",
    "Vehicle/equipment",
    "not yet recorded",
)


class ProjectVehicleIncidentsMixin(PageHost):
    def project_vehicle_incidents_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_project_vehicle_incidents(contract_id)
        totals = self.store.project_vehicle_incidents_totals(contract_id)
        blocks = [self._project_vehicle_incident_block(row) for row in rows]
        body = f"""
<h1>Project vehicle incidents</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>For traffic, road safety and vehicles/equipment, progress
reports include traffic and road safety incidents and
accidents involving project vehicles and equipment: date,
location, damage, cause and follow-up (Appendix B(l)(i)). Each
record is one incident: the reference, reporting period,
vehicle or equipment, location, damage and cause are written
as they are and nothing is invented, and the incident date
must be a valid date in YYYY-MM-DD form as typed. The
follow-up state is explicit with no default: done, with the
follow-up as typed; or not yet done, with no follow-up text,
and it is named as not yet recorded against the item, and the
item stated no period so no period is invented.
Source: World Bank SPD Small Works Appendix B(l)(i)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Follow-up done</th>
<th>Not yet recorded</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["follow_up_done"]}</td>
<td class='num'>{totals["follow_up_not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no project vehicle incident records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/project-vehicle-incidents'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_incident_inputs()}
</div>
<button>Record project vehicle incident</button></form></div>"""
        return page("Project vehicle incidents", body)

    def _project_vehicle_incident_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(project_vehicle_incident_standing(row))}</strong></p>
<form method='post' action='/project-vehicle-incidents/{row["id"]}/correct'>
<div class='grid'>
{_incident_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct incident</button></form>
<form method='post' action='/project-vehicle-incidents/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_project_vehicle_incident(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_project_vehicle_incident(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/project-vehicle-incidents")
        self.store.audit(contract_id, "project_vehicle_incident", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/project-vehicle-incidents")

    def project_vehicle_incident_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_project_vehicle_incident(entry_id)
        if not row:
            return error_page(["project vehicle incident entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_project_vehicle_incident(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_project_vehicle_incident_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown project vehicle incident action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/project-vehicle-incidents")
        self.store.audit(row["contract_id"], f"project_vehicle_incident_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/project-vehicle-incidents")

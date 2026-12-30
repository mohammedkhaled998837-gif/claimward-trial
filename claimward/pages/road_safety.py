"""Road safety register page (SPD GCC 9.3)."""

from __future__ import annotations

from typing import Any

from ..store_road_safety import ENTRY_FIELDS, INCIDENT_FORMS, road_safety_standing
from .common import Form, PageHost, Response, _first, _incident_fields, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "monitoring_state",
    "monitoring_date",
    "monitoring_findings",
    "resolution_state",
    "resolution_date",
    "resolution_measure",
    "reason",
)


class RoadSafetyMixin(PageHost):
    def road_safety_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_road_safety(contract_id)
        totals = self.store.road_safety_totals(contract_id)
        blocks = [self._road_safety_block(row) for row in rows]
        body = f"""
<h1>Road safety</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall take all necessary safety measures to avoid
incidents and injuries to any third party associated with the use
of Equipment, if any, on public roads or other public
infrastructure, and shall monitor road safety incidents and
accidents to identify negative safety issues and establish and
implement the necessary measures to resolve them (GCC 9.3). Each
record is one use of equipment on a public road: the equipment,
the road or place, the third parties exposed and the safety
measure are written as they are. The monitoring state is
explicitly chosen: monitored, with a date and findings, or not
yet monitored and named as such, and no monitoring period is
invented. The incident state is explicitly chosen: none, or
occurred, in its form from the clause's two words (incident or
accident), with its date and description, and the resolution
state is explicitly chosen: implemented, with its date and
measure, or not yet implemented and named against the clause.
Source: World Bank SPD Small Works GCC 9.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Monitored</th>
<th>Not yet monitored</th>
<th>Incidents</th><th>No incident</th>
<th>Resolved</th><th>Unresolved</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["monitored"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["incidents"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["resolved"]}</td>
<td class='num'>{totals["unresolved"]}</td></tr></table></div>
{"".join(blocks) or "<p>no equipment uses yet.</p>"}
<div class='card'><h2>New equipment use</h2>
<form method='post' action='/contracts/{contract_id}/road-safety'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Equipment *</label><input name='equipment' required></div>
<div><label>Road or place *</label><input name='road_place' required></div>
<div><label>Third parties *</label><input name='third_parties' required></div>
<div><label>Safety measure *</label>
<input name='safety_measure' required></div>
<div><label>Effective date *</label>
<input name='effective_date' type='date' required></div>
<div><label>Monitoring state *</label>
<select name='monitoring_state' required>
<option value=''>choose</option>
<option value='monitored'>monitored</option>
<option value='not_yet'>not yet monitored</option></select></div>
<div><label>Monitoring date</label>
<input name='monitoring_date' type='date'></div>
<div><label>Monitoring findings</label><input name='monitoring_findings'></div>
{_incident_fields(INCIDENT_FORMS)}
<div><label>Resolution state</label>
<select name='resolution_state'>
<option value=''>choose</option>
<option value='implemented'>implemented</option>
<option value='not_yet'>not yet implemented</option></select></div>
<div><label>Resolution date</label>
<input name='resolution_date' type='date'></div>
<div><label>Resolution measure</label><input name='resolution_measure'></div>
</div>
<button>Record equipment use</button></form></div>"""
        return page("Road safety", body)

    def _road_safety_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>Use {esc(row["reference"])} — {esc(row["equipment"])}</h2>
<p>{esc(row["road_place"])} | Third parties:
{esc(row["third_parties"])}<br>
Safety measure: {esc(row["safety_measure"])}<br>
Effective: {esc(row["effective_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(road_safety_standing(row))}</strong></p>
<form method='post' action='/road-safety/{row["id"]}/correct'>
<div class='grid'>
<div><label>Monitoring state *</label>
<select name='monitoring_state' required>
<option value=''>choose</option>
<option value='monitored'>monitored</option>
<option value='not_yet'>not yet monitored</option></select></div>
<div><label>Monitoring date</label>
<input name='monitoring_date' type='date'></div>
<div><label>Monitoring findings</label><input name='monitoring_findings'></div>
<div><label>Resolution state</label>
<select name='resolution_state'>
<option value=''>choose</option>
<option value='implemented'>implemented</option>
<option value='not_yet'>not yet implemented</option></select></div>
<div><label>Resolution date</label>
<input name='resolution_date' type='date'></div>
<div><label>Resolution measure</label><input name='resolution_measure'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct monitoring and resolution</button></form>
<form method='post' action='/road-safety/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_road_safety(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_road_safety(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/road-safety")
        self.store.audit(contract_id, "road_safety", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/road-safety")

    def road_safety_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_road_safety(entry_id)
        if not row:
            return error_page(["road safety entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_road_safety(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_road_safety_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown road safety action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/road-safety")
        self.store.audit(row["contract_id"], f"road_safety_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/road-safety")

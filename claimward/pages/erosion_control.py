"""Erosion control register page (SPD Appendix B(m)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_erosion_control import erosion_control_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "location",
    "controls_implemented",
    "water_crossings_status",
    "inspections_results",
    "actions_taken",
    "emergency_repairs_state",
    "emergency_repairs",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>Location *</label>
<input name='location' required></div>
<div><label>Controls implemented *</label>
<input name='controls_implemented' required></div>
<div><label>Status of water crossings *</label>
<input name='water_crossings_status' required></div>
<div><label>Environmentalist inspections and results *</label>
<input name='inspections_results' required></div>
<div><label>Actions taken to resolve issues *</label>
<input name='actions_taken' required></div>
<div><label>Emergency repairs *</label>
<select name='emergency_repairs_state' required>
<option value=''>choose</option>
<option value='needed'>emergency repairs needed</option>
<option value='none_needed'>no emergency repairs needed</option>
</select></div>
<div><label>Emergency repairs needed</label>
<input name='emergency_repairs'></div>"""


class ErosionControlMixin(PageHost):
    def erosion_control_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_erosion_control(contract_id)
        totals = self.store.erosion_control_totals(contract_id)
        blocks = [self._erosion_control_block(row) for row in rows]
        body = f"""
<h1>Erosion control</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Environmental mitigation measures and issues in progress
reports: erosion control — the controls implemented by
location, the status of water crossings, the environmentalist's
inspections and their results, the actions taken to resolve
issues, and the emergency repairs needed to control erosion
and sedimentation (Appendix B(m)(ii)). Each record is one
location in one reporting period: the reference, reporting
period, location, controls implemented, status of water
crossings, environmentalist inspections and their results, and
actions taken are written exactly as they are. The emergency
repairs state is explicit with no default: needed, with its
text exactly as written; or no emergency repairs needed, with
no text, and named as such against the clause.
Source: World Bank SPD Small Works Appendix B(m)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Erosion control: controls implemented by location, status
of water crossings, environmentalist inspections and
results, actions taken to resolve issues, emergency repairs
needed to control erosion/sedimentation, Appendix B(m)(ii).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Repairs needed</th>
<th>None needed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["needed"]}</td>
<td class='num'>{totals["none_needed"]}</td></tr></table></div>
{"".join(blocks) or "<p>no erosion control records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/erosion-control'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>Record erosion control</button></form></div>"""
        return page("Erosion control", body)

    def _erosion_control_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>Location: {esc(row["location"])}, Emergency repairs:
{esc(row["emergency_repairs_state"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(erosion_control_standing(row))}</strong></p>
<form method='post' action='/erosion-control/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct record</button></form>
<form method='post' action='/erosion-control/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_erosion_control(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_erosion_control(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/erosion-control")
        self.store.audit(contract_id, "erosion_control", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/erosion-control")

    def erosion_control_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_erosion_control(entry_id)
        if not row:
            return error_page(["erosion control entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_erosion_control(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_erosion_control_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown erosion control action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/erosion-control")
        self.store.audit(row["contract_id"], f"erosion_control_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/erosion-control")

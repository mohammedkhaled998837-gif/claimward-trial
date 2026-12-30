"""Vehicle/equipment condition page (Appendix B(l)(iii))."""

from __future__ import annotations

from typing import Any

from ..store_vehicle_condition import ENTRY_FIELDS, vehicle_condition_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _condition_inputs() -> str:
    return """
<div><label>Environmentalist *</label>
<input name='environmentalist' required></div>
<div><label>Overall condition of vehicles/equipment *</label>
<input name='overall_condition' required></div>
<div><label>Repairs state *</label>
<select name='repairs_state' required>
<option value=''>choose</option>
<option value='needed'>repairs needed</option>
<option value='none_needed'>none needed</option>
</select></div>
<div><label>Non-routine repairs and maintenance needed</label>
<input name='repairs_needed'></div>"""


class VehicleConditionMixin(PageHost):
    def vehicle_condition_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_vehicle_condition(contract_id)
        totals = self.store.vehicle_condition_totals(contract_id)
        blocks = [self._vehicle_condition_block(row) for row in rows]
        body = f"""
<h1>Vehicle/equipment condition</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include, under traffic, road safety and
vehicles/equipment: the overall condition of vehicles/equipment
(subjective judgment by the environmentalist), and the
non-routine repairs and maintenance needed to improve safety
or environmental performance (to control smoke and the like)
(Appendix B(l)(iii)). Each record is one reporting period: the
reference, reporting period, environmentalist and overall
condition are written as they are and nothing is invented. The
repairs state is explicit with no default: needed, with the
non-routine repairs and maintenance as written; or none needed,
with no text, and it is named that no non-routine repairs or
maintenance are needed against the clause.
Source: World Bank SPD Small Works Appendix B(l)(iii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under traffic, road safety and
vehicles/equipment, the overall condition of
vehicles/equipment (subjective judgment by
environmentalist) and non-routine repairs and maintenance
needed to improve safety and/or environmental performance
(to control smoke, etc.), Appendix B(l)(iii).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Repairs needed</th>
<th>None needed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["needed"]}</td>
<td class='num'>{totals["none_needed"]}</td></tr></table></div>
{"".join(blocks) or "<p>no vehicle/equipment condition records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/vehicle-condition'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_condition_inputs()}
</div>
<button>Record vehicle/equipment condition</button></form></div>"""
        return page("Vehicle/equipment condition", body)

    def _vehicle_condition_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(vehicle_condition_standing(row))}</strong></p>
<form method='post' action='/vehicle-condition/{row["id"]}/correct'>
<div class='grid'>
{_condition_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct condition</button></form>
<form method='post' action='/vehicle-condition/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_vehicle_condition(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_vehicle_condition(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/vehicle-condition")
        self.store.audit(contract_id, "vehicle_condition", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/vehicle-condition")

    def vehicle_condition_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_vehicle_condition(entry_id)
        if not row:
            return error_page(["vehicle condition entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_vehicle_condition(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_vehicle_condition_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown vehicle condition action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/vehicle-condition")
        self.store.audit(row["contract_id"], f"vehicle_condition_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/vehicle-condition")

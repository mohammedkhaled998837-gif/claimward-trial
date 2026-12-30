"""Spill clean-ups page (Appendix B(m)(v))."""

from __future__ import annotations

from typing import Any

from ..store_spill_cleanups import ENTRY_FIELDS, spill_cleanups_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _spill_inputs() -> str:
    return """
<div><label>Material spilled *</label>
<input name='material_spilled' required></div>
<div><label>Location *</label>
<input name='location' required></div>
<div><label>Amount as typed *</label>
<input name='amount' required></div>
<div><label>Actions taken *</label>
<input name='actions_taken' required></div>
<div><label>Material disposal *</label>
<input name='material_disposal' required></div>
<div><label>Contamination *</label>
<select name='contamination' required>
<option value=''>choose</option>
<option value='water'>water contamination</option>
<option value='soil'>soil contamination</option>
<option value='water_and_soil'>water and soil</option>
<option value='no_contamination'>no water or soil contamination</option>
</select></div>"""


class SpillCleanupsMixin(PageHost):
    def spill_cleanups_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_spill_cleanups(contract_id)
        totals = self.store.spill_cleanups_totals(contract_id)
        blocks = [self._spill_cleanups_block(row) for row in rows]
        body = f"""
<h1>Spill clean-ups</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include, under environmental
mitigation measures and their issues: spill clean-ups, if
any: the material spilled, the location, the amount, the
actions taken, and the disposal of the material (all
spills that cause water or soil contamination are
reported) (Appendix B(m)(v)). Each record is one spill
clean-up: the reference, the reporting period, the
material, the location, and the amount as typed (no unit
or conversion is invented), and the actions and disposal
are written as they are. Contamination is explicit with no
default: water, soil, water and soil, or no water or soil
contamination, and it is named as such against the clause.
Source: World Bank SPD Small Works Appendix B(m)(v)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Water</th>
<th>Soil</th><th>Water and soil</th>
<th>No contamination</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["water"]}</td>
<td class='num'>{totals["soil"]}</td>
<td class='num'>{totals["water_and_soil"]}</td>
<td class='num'>{totals["no_contamination"]}</td></tr></table></div>
{"".join(blocks) or "<p>no spill clean-up records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/spill-cleanups'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_spill_inputs()}
</div>
<button>Record spill clean-up</button></form></div>"""
        return page("Spill clean-ups", body)

    def _spill_cleanups_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(spill_cleanups_standing(row))}</strong></p>
<form method='post' action='/spill-cleanups/{row["id"]}/correct'>
<div class='grid'>
{_spill_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct spill clean-up</button></form>
<form method='post' action='/spill-cleanups/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_spill_cleanups(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_spill_cleanups(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/spill-cleanups")
        self.store.audit(contract_id, "spill_cleanups", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/spill-cleanups")

    def spill_cleanups_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_spill_cleanups(entry_id)
        if not row:
            return error_page(["spill clean-up entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_spill_cleanups(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_spill_cleanups_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown spill clean-up action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/spill-cleanups")
        self.store.audit(row["contract_id"], f"spill_cleanups_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/spill-cleanups")

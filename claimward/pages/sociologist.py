"""Sociologist supervision page (Appendix B(j)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_sociologist import ENTRY_FIELDS, sociologist_standing
from .common import Form, PageHost, Response, _first, _supervision_totals, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[3:]


def _count_inputs() -> str:
    return """
<div><label>Days worked *</label>
<input name='days_worked' required></div>
<div><label>Partial inspections *</label>
<input name='partial_inspections' required></div>
<div><label>Full inspections *</label>
<input name='full_inspections' required></div>
<div><label>Inspection areas by area</label>
<input name='inspection_areas'></div>
<div><label>Highlights of activities</label>
<input name='highlights'></div>"""


def _state_inputs() -> str:
    return """
<div><label>Reports state *</label>
<select name='reports_state' required>
<option value=''>choose</option>
<option value='reported'>reports to environmental and/or social specialist/construction/site management recorded</option>
<option value='not_reported'>not yet recorded</option>
</select></div>
<div><label>Reports</label>
<input name='reports'></div>"""


class SociologistMixin(PageHost):
    def sociologist_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sociologist(contract_id)
        totals = self.store.sociologist_totals(contract_id)
        blocks = [self._sociologist_block(row) for row in rows]
        body = f"""
<h1>Sociologist supervision</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include environmental and social
supervision: sociologist — days worked, number of partial
and full site inspections by area, highlights of activities,
and reports to environmental and/or social
specialist/construction/site management (Appendix B(j)(ii)).
Each record is one sociologist in one reporting period: the
reference, the sociologist and the reporting period are
written as they are, the days and the inspections are whole
numbers as written (zero is allowed, and negative and
non-whole numbers are refused by name), and the inspection
areas and the highlights are text as written and nothing is
invented, and the example areas in the source are not a
closed list. The reports state is explicit with no default:
reported, with the reports as written; or not yet recorded,
with no text, named as such against the clause, and the
clause stated no period so no period is invented.
Source: World Bank SPD Small Works Appendix B(j)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
{_supervision_totals(totals)}
{"".join(blocks) or "<p>no sociologist records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/sociologist'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Sociologist *</label>
<input name='sociologist' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_count_inputs()}
{_state_inputs()}
</div>
<button>Record sociologist supervision</button></form></div>"""
        return page("Sociologist supervision", body)

    def _sociologist_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["sociologist"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(sociologist_standing(row))}</strong></p>
<form method='post' action='/sociologist/{row["id"]}/correct'>
<div class='grid'>
{_count_inputs()}
{_state_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct counts and state</button></form>
<form method='post' action='/sociologist/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sociologist(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sociologist(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sociologist")
        self.store.audit(contract_id, "sociologist", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sociologist")

    def sociologist_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sociologist(entry_id)
        if not row:
            return error_page(["sociologist entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_sociologist(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sociologist_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown sociologist action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sociologist")
        self.store.audit(row["contract_id"], f"sociologist_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sociologist")

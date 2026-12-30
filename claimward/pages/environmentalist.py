"""Environmentalist supervision page (Appendix B(j)(i))."""

from __future__ import annotations

from typing import Any

from ..store_environmentalist import ENTRY_FIELDS, environmentalist_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _supervision_inputs() -> str:
    return """
<div><label>Environmentalist *</label>
<input name='environmentalist' required></div>
<div><label>Days worked *</label>
<input name='days_worked' required></div>
<div><label>Areas inspected and numbers of inspections of each *</label>
<input name='areas_inspected' required></div>
<div><label>Highlights of activities/findings *</label>
<input name='highlights' required></div>
<div><label>Reports state *</label>
<select name='reports_state' required>
<option value=''>choose</option>
<option value='reported'>reported</option>
<option value='not_reported'>not yet recorded</option>
</select></div>
<div><label>Reports</label>
<input name='reports'></div>"""


class EnvironmentalistMixin(PageHost):
    def environmentalist_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_environmentalist(contract_id)
        totals = self.store.environmentalist_totals(contract_id)
        blocks = [self._environmentalist_block(row) for row in rows]
        body = f"""
<h1>Environmentalist supervision</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>For environmental and social supervision, progress reports
include the environmentalist: days worked, areas inspected and
numbers of inspections of each (road section, work camp,
accommodation, quarries, borrow areas, spoil areas, wetlands,
forest crossings, and others), highlights of activities/findings
(including violations of sound environmental or social practice
and actions taken), and reports to the environmental or social
specialist or construction/site management (Appendix B(j)(i)).
Each record is one reporting period: the reference, reporting
period and environmentalist are written as they are and nothing
is invented. Days worked is a whole number as written (zero is
allowed, and negative and non-whole values are refused by name).
The areas and numbers of inspections of each and the highlights
are text as written, and the source areas are examples, not a
closed list. The reports state is explicit with no default:
reported, with the reports as written; or not yet reported, with
no reports text, named not yet recorded against the clause, and
the clause states no period, so no period is invented.
Source: World Bank SPD Small Works Appendix B(j)(i)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(For environmental and social supervision, progress
reports give the environmentalist: days worked, areas
inspected and numbers of inspections of each, highlights
of activities/findings, and reports to environmental
and/or social specialist/construction/site management,
Appendix B(j)(i).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Days worked</th>
<th>Reported</th><th>Not yet recorded</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["days_worked"]}</td>
<td class='num'>{totals["reported"]}</td>
<td class='num'>{totals["not_reported"]}</td></tr></table></div>
{"".join(blocks) or "<p>no environmentalist supervision records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/environmentalist'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_supervision_inputs()}
</div>
<button>Record environmentalist supervision</button></form></div>"""
        return page("Environmentalist supervision", body)

    def _environmentalist_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(environmentalist_standing(row))}</strong></p>
<form method='post' action='/environmentalist/{row["id"]}/correct'>
<div class='grid'>
{_supervision_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct supervision</button></form>
<form method='post' action='/environmentalist/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_environmentalist(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_environmentalist(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/environmentalist")
        self.store.audit(contract_id, "environmentalist", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/environmentalist")

    def environmentalist_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_environmentalist(entry_id)
        if not row:
            return error_page(["environmentalist entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_environmentalist(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_environmentalist_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown environmentalist action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/environmentalist")
        self.store.audit(row["contract_id"], f"environmentalist_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/environmentalist")

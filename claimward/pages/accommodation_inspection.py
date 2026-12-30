"""Accommodation inspection page (Appendix B(f)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_accommodation_inspection import ENTRY_FIELDS, accommodation_inspection_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[3:]


def _inspection_inputs() -> str:
    return """
<div><label>Inspection state *</label>
<select name='inspection_state' required>
<option value=''>choose</option>
<option value='inspected'>inspected</option>
<option value='not_yet'>not yet inspected</option>
</select></div>
<div><label>Date of last inspection</label>
<input name='last_inspection_date' type='date'></div>
<div><label>Highlights of inspection</label>
<input name='highlights'></div>
<div><label>Compliance state</label>
<select name='compliance_state'>
<option value=''>choose</option>
<option value='compliant'>compliant</option>
<option value='issues_found'>issues found</option>
</select></div>"""


class AccommodationInspectionMixin(PageHost):
    def accommodation_inspection_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_accommodation_inspection(contract_id)
        totals = self.store.accommodation_inspection_totals(contract_id)
        blocks = [self._accommodation_inspection_block(row) for row in rows]
        body = f"""
<h1>Worker accommodation inspection</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>For worker accommodations, progress reports include the date of
last inspection and the highlights of inspection, including the
status of the accommodation's compliance with national and local
law and good practice, including sanitation, space, and the like
(Appendix B(f)(ii)). Each record is one accommodation in one
reporting period: the reference, the accommodation, and the
reporting period are written as they are, and nothing is invented.
The inspection state is explicit, with no default: inspected, with
the date of last inspection, the highlights of inspection, and an
explicit compliance state (compliant or issues found); or not yet
inspected, with no date, no highlights, and no compliance state,
and it is called not yet inspected against the clause, and the
clause states no period, so no period is invented.
Source: World Bank SPD Small Works Appendix B(f)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(For worker accommodations, progress reports give the date of
last inspection and highlights of inspection including status
of compliance with national and local law and good practice,
including sanitation, space, etc., Appendix B(f)(ii).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Inspected</th>
<th>Not yet</th><th>Compliant</th>
<th>Issues found</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["inspected"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["compliant"]}</td>
<td class='num'>{totals["issues_found"]}</td></tr></table></div>
{"".join(blocks) or "<p>no accommodation inspection records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/accommodation-inspection'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Accommodation *</label><input name='accommodation' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_inspection_inputs()}
</div>
<button>Record accommodation inspection</button></form></div>"""
        return page("Worker accommodation inspection", body)

    def _accommodation_inspection_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["accommodation"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(accommodation_inspection_standing(row))}</strong></p>
<form method='post' action='/accommodation-inspection/{row["id"]}/correct'>
<div class='grid'>
{_inspection_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct inspection</button></form>
<form method='post' action='/accommodation-inspection/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_accommodation_inspection(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_accommodation_inspection(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/accommodation-inspection")
        self.store.audit(contract_id, "accommodation_inspection", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/accommodation-inspection")

    def accommodation_inspection_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_accommodation_inspection(entry_id)
        if not row:
            return error_page(["accommodation inspection entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_accommodation_inspection(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_accommodation_inspection_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown accommodation inspection action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/accommodation-inspection")
        self.store.audit(row["contract_id"], f"accommodation_inspection_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/accommodation-inspection")

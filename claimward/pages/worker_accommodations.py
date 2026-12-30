"""Worker accommodations metric page (Appendix B(f))."""

from __future__ import annotations

from typing import Any

from ..store_worker_accommodations import ENTRY_FIELDS, worker_accommodations_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[3:]


def _metric_inputs() -> str:
    return """
<div><label>Expats housed *</label>
<input name='expats_housed' required></div>
<div><label>Locals housed *</label>
<input name='locals_housed' required></div>
<div><label>Inspection state *</label>
<select name='inspection_state' required>
<option value=''>choose</option>
<option value='inspected'>inspected</option>
<option value='not_inspected'>not inspected yet</option>
</select></div>
<div><label>Date of last inspection</label>
<input name='last_inspection_date' type='date'></div>
<div><label>Inspection highlights and compliance status</label>
<input name='inspection_highlights'></div>
<div><label>Improvement actions state *</label>
<select name='actions_state' required>
<option value=''>choose</option>
<option value='taken'>actions taken</option>
<option value='not_yet'>not yet recorded</option>
<option value='none'>no improvement actions</option>
</select></div>
<div><label>Actions taken</label>
<input name='actions_taken'></div>"""


class WorkerAccommodationsMixin(PageHost):
    def worker_accommodations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_worker_accommodations(contract_id)
        totals = self.store.worker_accommodations_totals(contract_id)
        blocks = [self._worker_accommodations_block(row) for row in rows]
        body = f"""
<h1>Worker accommodations</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include worker accommodations: the number
of expats housed in the accommodation and the number of
locals, and the date of last inspection and inspection
highlights including the accommodation's compliance status
with national and local law and good practice including
sanitation and space, and the actions taken to recommend
better conditions or require them or to improve conditions
(Appendix B(f)). Each record is one accommodation in one
reporting period: the reference, accommodation and reporting
period are written as they are, and expats and locals housed
are whole numbers as written (zero is allowed) and the total
housed is calculated and nothing is invented. The inspection
state is explicit with no default: inspected, with the date
of last inspection and inspection highlights as written; or
not inspected yet, with no date or highlights, and the last
inspection is named not yet recorded against the clause and
the clause did not state a period so no period is invented.
The actions state is explicit: taken, with its text, or not
yet recorded, with no text, or no improvement actions, with
no text, and it is named as such.
Source: World Bank SPD Small Works Appendix B(f)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give worker accommodations: number of
expats housed and number of locals, date of last inspection
and highlights including compliance with national and local
law and good practice including sanitation and space, and
actions taken to recommend or require improved conditions,
or to improve conditions, Appendix B(f); states are
explicit and no period is invented.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Expats housed</th>
<th>Locals housed</th><th>Housed</th>
<th>Inspected</th><th>Not inspected</th>
<th>Actions taken</th><th>Not yet</th>
<th>None</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["expats_housed"]}</td>
<td class='num'>{totals["locals_housed"]}</td>
<td class='num'>{totals["housed"]}</td>
<td class='num'>{totals["inspected"]}</td>
<td class='num'>{totals["not_inspected"]}</td>
<td class='num'>{totals["actions_taken"]}</td>
<td class='num'>{totals["actions_not_yet"]}</td>
<td class='num'>{totals["actions_none"]}</td></tr></table></div>
{"".join(blocks) or "<p>no worker accommodations records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/worker-accommodations'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Accommodation *</label><input name='accommodation' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>Record worker accommodations</button></form></div>"""
        return page("Worker accommodations", body)

    def _worker_accommodations_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["accommodation"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(worker_accommodations_standing(row))}</strong></p>
<form method='post' action='/worker-accommodations/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct counts and states</button></form>
<form method='post' action='/worker-accommodations/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_worker_accommodations(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_worker_accommodations(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/worker-accommodations")
        self.store.audit(contract_id, "worker_accommodations", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/worker-accommodations")

    def worker_accommodations_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_worker_accommodations(entry_id)
        if not row:
            return error_page(["worker accommodations entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_worker_accommodations(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_worker_accommodations_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown worker accommodations action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/worker-accommodations")
        self.store.audit(row["contract_id"], f"worker_accommodations_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/worker-accommodations")

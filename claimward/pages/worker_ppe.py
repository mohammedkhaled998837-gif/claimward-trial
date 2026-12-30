"""Worker PPE and violations metric register page (SPD Appendix B(e)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_worker_ppe import _COLUMNS, worker_ppe_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = _COLUMNS
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>Number of workers *</label>
<input name='number_workers' required></div>
<div><label>Work hours *</label>
<input name='work_hours' required></div>
<div><label>Full PPE percent *</label>
<input name='ppe_full_percent' required></div>
<div><label>Partial PPE percent *</label>
<input name='ppe_partial_percent' required></div>
<div><label>Violations state *</label>
<select name='violations_state' required>
<option value=''>choose</option>
<option value='observed'>worker violations observed</option>
<option value='none'>no worker violations observed</option>
</select></div>
<div><label>Violations by type</label>
<input name='violations_by_type'></div>
<div><label>Warnings given *</label>
<input name='warnings_given' required></div>
<div><label>Repeat warnings given *</label>
<input name='repeat_warnings' required></div>
<div><label>Follow-up state *</label>
<select name='follow_up_state' required>
<option value=''>choose</option>
<option value='taken'>follow-up actions taken</option>
<option value='not_yet'>follow-up not yet recorded</option>
<option value='none'>no follow-up actions to take (if any)</option>
</select></div>
<div><label>Follow-up actions</label>
<input name='follow_up_actions'></div>"""


class WorkerPpeMixin(PageHost):
    def worker_ppe_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_worker_ppe(contract_id)
        totals = self.store.worker_ppe_totals(contract_id)
        blocks = [self._worker_ppe_block(row) for row in rows]
        body = f"""
<h1>Workers, PPE and violations</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Health and safety supervision in progress reports: the
number of workers and work hours and the metric of PPE use
(percentage of workers with full PPE, partial PPE and so on)
and worker violations observed by type of violation (PPE or
otherwise) and warnings and repeat warnings and follow-up
actions taken if any (Appendix B(e)(ii)). Each record is one
reporting period: the reference and reporting period are
written as they are, and the number of workers is at least
one and work hours are from zero, and the full and partial
PPE percentages are each from zero to one hundred and their
sum above one hundred is rejected by name, and the
percentage of those with neither full nor partial PPE is
calculated as one hundred minus the two percentages and
nothing is invented. The violations state is explicit with
no default: observed, with their types as written, or no
violations, with no text. Repeat warnings above warnings are
rejected by name. The follow-up state is explicit: taken,
with its text, and it stands only while there are warnings;
or not yet recorded, with no text, and it is named as such
against the clause and the clause did not state a period so
no period is invented; or no follow-up to take, with no
text, and it stands only when there are no warnings. PPE
percentages are not summed across periods.
Source: World Bank SPD Small Works Appendix B(e)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Health and safety supervision: number of workers, work
hours, metric of PPE use (percentage of workers with full
personal protection equipment (PPE), partial, etc.), worker
violations observed (by type of violation, PPE or
otherwise), warnings given, repeat warnings given,
follow-up actions taken (if any), Appendix B(e)(ii).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Workers</th>
<th>Work hours</th><th>Observed</th>
<th>None</th><th>Warnings</th>
<th>Repeat</th><th>Taken</th>
<th>Not yet</th><th>None</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["workers"]}</td>
<td class='num'>{totals["work_hours"]}</td>
<td class='num'>{totals["observed"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["warnings"]}</td>
<td class='num'>{totals["repeat_warnings"]}</td>
<td class='num'>{totals["taken"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["follow_none"]}</td></tr></table></div>
{"".join(blocks) or "<p>no worker PPE records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/worker-ppe'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>Record worker PPE metric</button></form></div>"""
        return page("Workers, PPE and violations", body)

    def _worker_ppe_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>Workers: {row["number_workers"]},
Work hours: {row["work_hours"]}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(worker_ppe_standing(row))}</strong></p>
<form method='post' action='/worker-ppe/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct metric</button></form>
<form method='post' action='/worker-ppe/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_worker_ppe(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_worker_ppe(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/worker-ppe")
        self.store.audit(contract_id, "worker_ppe", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/worker-ppe")

    def worker_ppe_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_worker_ppe(entry_id)
        if not row:
            return error_page(["worker PPE entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_worker_ppe(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_worker_ppe_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown worker PPE action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/worker-ppe")
        self.store.audit(row["contract_id"], f"worker_ppe_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/worker-ppe")

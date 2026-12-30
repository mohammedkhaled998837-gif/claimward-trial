"""Work permits metric register page (SPD Appendix B(d)(i))."""

from __future__ import annotations

from typing import Any

from ..store_work_permits import ENTRY_FIELDS, work_permit_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[3:]


def _actions_inputs() -> str:
    return """
<div><label>Actions state *</label>
<select name='actions_state' required>
<option value=''>choose</option>
<option value='actions_taken'>actions taken for those not received</option>
<option value='not_yet'>actions not yet recorded</option>
<option value='all_received'>all required received</option>
</select></div>
<div><label>Actions taken</label>
<input name='actions_taken'></div>"""


class WorkPermitsMixin(PageHost):
    def work_permits_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_work_permits(contract_id)
        totals = self.store.work_permit_totals(contract_id)
        blocks = [self._work_permit_block(row) for row in rows]
        body = f"""
<h1>Work permits</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include the status of all permits and
agreements: work permits, the number required, the number
received and the actions taken for those not yet received
(Appendix B(d)(i)). Each record is one reporting period: the
reference and reporting period are written as they are, and
the number required and number received are whole numbers as
written (required at least one and received from zero to the
required number, and received above required is rejected by
name), and those not yet received are calculated as required
minus received and nothing is invented. The actions state is
explicit with no default: actions taken, with its text, and
it stands only while there are still permits outstanding; or
actions not yet recorded, with no text, and it is named as
such against the clause and the clause did not state a period
so no period is invented; or all required received, with no
text, and it stands only when those outstanding are zero.
Source: World Bank SPD Small Works Appendix B(d)(i)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports include the status of all permits and
agreements: work permits — number required, number received,
actions taken for those not received, Appendix B(d)(i).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Required</th>
<th>Received</th><th>Not received</th>
<th>All received</th><th>Actions taken</th>
<th>Not yet recorded</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["required"]}</td>
<td class='num'>{totals["received"]}</td>
<td class='num'>{totals["outstanding"]}</td>
<td class='num'>{totals["all_received"]}</td>
<td class='num'>{totals["actions_taken"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no work permits records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/work-permits'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
<div><label>Number required *</label>
<input name='number_required' required></div>
<div><label>Number received *</label>
<input name='number_received' required></div>
{_actions_inputs()}
</div>
<button>Record work permits</button></form></div>"""
        return page("Work permits", body)

    def _work_permit_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>Required: {row["number_required"]},
Received: {row["number_received"]}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(work_permit_standing(row))}</strong></p>
<form method='post' action='/work-permits/{row["id"]}/correct'>
<div class='grid'>
<div><label>Number received *</label>
<input name='number_received' required></div>
{_actions_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct received and actions</button></form>
<form method='post' action='/work-permits/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_work_permit(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_work_permit(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/work-permits")
        self.store.audit(contract_id, "work_permits", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/work-permits")

    def work_permit_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_work_permit(entry_id)
        if not row:
            return error_page(["work permits entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_work_permit(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_work_permit_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown work permits action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/work-permits")
        self.store.audit(row["contract_id"], f"work_permits_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/work-permits")

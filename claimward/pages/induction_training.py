"""Induction training page (Appendix B(i)(i))."""

from __future__ import annotations

from typing import Any

from ..store_induction_training import ENTRY_FIELDS, induction_training_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _training_inputs() -> str:
    return """
<div><label>New workers *</label>
<input name='new_workers' required></div>
<div><label>Receiving induction training *</label>
<input name='receiving_workers' required></div>
<div><label>Training state *</label>
<select name='training_state' required>
<option value=''>choose</option>
<option value='held'>held</option>
<option value='not_yet'>not yet held</option>
</select></div>
<div><label>Dates of induction training</label>
<input name='training_dates' placeholder='2027-02-03, 2027-02-04'></div>"""


class InductionTrainingMixin(PageHost):
    def induction_training_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_induction_training(contract_id)
        totals = self.store.induction_training_totals(contract_id)
        blocks = [self._induction_training_block(row) for row in rows]
        body = f"""
<h1>Induction training</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>For training, progress reports include the number of new
workers, the number who received induction training, and the
dates of induction training (Appendix B(i)(i)). Each record
is one reporting period: the reference and the reporting
period are written as they are and nothing is invented. New
workers and those who received the training are whole numbers
as written (zero is allowed, negative and non-whole numbers
are rejected by name, and no limit between them is invented).
The training state is explicit with no default: held, with at
least one worker who received the training and the training
dates as written, with every date valid; or not yet held,
with zero who received it and no dates, and it is named not
yet held against the clause, and the clause stated no period
so no period is invented.
Source: World Bank SPD Small Works Appendix B(i)(i)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(For training, progress reports give the number of new
workers, the number receiving induction training and the
dates of induction training, Appendix B(i)(i).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>New workers</th>
<th>Receiving</th><th>Held</th>
<th>Not yet</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["new_workers"]}</td>
<td class='num'>{totals["receiving_workers"]}</td>
<td class='num'>{totals["held"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no induction training records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/induction-training'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_training_inputs()}
</div>
<button>Record induction training</button></form></div>"""
        return page("Induction training", body)

    def _induction_training_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(induction_training_standing(row))}</strong></p>
<form method='post' action='/induction-training/{row["id"]}/correct'>
<div class='grid'>
{_training_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct training</button></form>
<form method='post' action='/induction-training/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_induction_training(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_induction_training(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/induction-training")
        self.store.audit(contract_id, "induction_training", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/induction-training")

    def induction_training_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_induction_training(entry_id)
        if not row:
            return error_page(["induction training entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_induction_training(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_induction_training_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown induction training action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/induction-training")
        self.store.audit(row["contract_id"], f"induction_training_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/induction-training")

"""Sensitization training page (Appendix B(i)(iii))."""

from __future__ import annotations

from typing import Any

from ..store_sensitization_training import ENTRY_FIELDS, sensitization_training_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[3:]


def _count_inputs() -> str:
    return """
<div><label>Number of events *</label>
<input name='events' required></div>
<div><label>Dates of events</label>
<input name='event_dates'></div>
<div><label>Workers receiving training in the reporting period *</label>
<input name='workers_in_period' required></div>
<div><label>Workers receiving training in the past *</label>
<input name='workers_in_past' required></div>"""


def _state_inputs() -> str:
    return """
<div><label>Training state *</label>
<select name='training_state' required>
<option value=''>choose</option>
<option value='held'>sensitization/training held</option>
<option value='not_yet'>not yet held in the reporting period</option>
</select></div>"""


class SensitizationTrainingMixin(PageHost):
    def sensitization_training_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sensitization_training(contract_id)
        totals = self.store.sensitization_training_totals(contract_id)
        blocks = [self._sensitization_training_block(row) for row in rows]
        body = f"""
<h1>Sensitization training</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include, under training: the number and
dates of communicable diseases (including STDs) sensitization
and/or training, and the number of workers receiving training
in the reporting period and in the past; the same questions
for gender sensitization and flag person training (Appendix
B(i)(iii)). Each record is one topic in one reporting period:
the reference and the reporting period are written as they
are, the topic is explicit with no default, from the three
questions the source asked, and the events and the workers in
the period and in the past are whole numbers as written (zero
is allowed, and negative and non-whole numbers are refused by
name). The training state is explicit with no default: held,
with at least one event and its dates as written, every date
valid; or not yet held in the reporting period, with zero
events, no dates and zero workers in the period (the past
count is recorded as written), named as such against the
clause, and the clause stated no period so no period is
invented. The past count is cumulative: it is shown for each
record and is not summed across records.
Source: World Bank SPD Small Works Appendix B(i)(iii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Held</th>
<th>Not yet</th><th>Events</th>
<th>Workers in period</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["held"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["events"]}</td>
<td class='num'>{totals["workers_in_period"]}</td></tr></table></div>
{"".join(blocks) or "<p>no sensitization training records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/sensitization-training'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
<div><label>Topic *</label>
<select name='topic' required>
<option value=''>choose</option>
<option value='communicable_diseases'>communicable diseases (including STDs)</option>
<option value='gender'>gender sensitization</option>
<option value='flag_person'>flag person training</option>
</select></div>
{_count_inputs()}
{_state_inputs()}
</div>
<button>Record sensitization training</button></form></div>"""
        return page("Sensitization training", body)

    def _sensitization_training_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["topic"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(sensitization_training_standing(row))}</strong></p>
<form method='post' action='/sensitization-training/{row["id"]}/correct'>
<div class='grid'>
{_count_inputs()}
{_state_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct counts and state</button></form>
<form method='post' action='/sensitization-training/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sensitization_training(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sensitization_training(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sensitization-training")
        self.store.audit(contract_id, "sensitization_training", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sensitization-training")

    def sensitization_training_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sensitization_training(entry_id)
        if not row:
            return error_page(["sensitization training entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_sensitization_training(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sensitization_training_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown sensitization training action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sensitization-training")
        self.store.audit(row["contract_id"], f"sensitization_training_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sensitization-training")

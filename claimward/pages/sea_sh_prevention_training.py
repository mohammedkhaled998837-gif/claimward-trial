"""SEA/SH prevention training register page (SPD Appendix B(i)(iv))."""

from __future__ import annotations

from typing import Any

from ..store_sea_sh_prevention_training import sea_sh_prevention_training_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "prevention_events",
    "event_dates",
    "workers_in_period",
    "workers_in_past",
    "training_state",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>Prevention events *</label>
<input name='prevention_events' required></div>
<div><label>Event dates</label>
<input name='event_dates' placeholder='2027-02-03, 2027-02-17'></div>
<div><label>Workers receiving Code of Conduct training in the reporting period *</label>
<input name='workers_in_period' required></div>
<div><label>Workers receiving it in the past *</label>
<input name='workers_in_past' required></div>
<div><label>Training state *</label>
<select name='training_state' required>
<option value=''>choose</option>
<option value='held'>SEA/SH prevention training held</option>
<option value='not_yet'>not yet held</option>
</select></div>"""


class SeaShPreventionTrainingMixin(PageHost):
    def sea_sh_prevention_training_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sea_sh_prevention_training(contract_id)
        totals = self.store.sea_sh_prevention_training_totals(contract_id)
        blocks = [self._sea_sh_prevention_training_block(row) for row in rows]
        body = f"""
<h1>SEA/SH prevention training</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Training in progress reports: number and date of SEA and SH
prevention sensitization and/or training events, including
number of workers receiving training on the
Code of Conduct for Contractor's Personnel (in the reporting
period and in the past)
(Appendix B(i)(iv)). Each record is one reporting period: the
reference and the reporting period are written as they are, and
the events and the workers in the period and in the past are
whole numbers as written (zero is allowed, and negative and
non-whole numbers are rejected by name). The training state is
explicit with no default: held, with at least one event and the
event dates as written and every date valid; or not yet held,
with zero events, no dates and zero workers in the period (the
past number is recorded as written), named as SEA/SH prevention
training not yet held against the clause, and the clause stated
no period, so no period is invented. The past number is
cumulative, is shown for each record, and is not summed across
records.
Source: World Bank SPD Small Works Appendix B(i)(iv)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Held</th>
<th>Not yet</th><th>Events</th>
<th>Workers in period</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["held"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["prevention_events"]}</td>
<td class='num'>{totals["workers_in_period"]}</td></tr></table></div>
{"".join(blocks) or "<p>no SEA/SH prevention training records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/sea-sh-prevention-training'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>Record prevention training</button></form></div>"""
        return page("SEA/SH prevention training", body)

    def _sea_sh_prevention_training_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>Events: {row["prevention_events"]}, Workers in period:
{row["workers_in_period"]}, in past: {row["workers_in_past"]}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(sea_sh_prevention_training_standing(row))}</strong></p>
<form method='post' action='/sea-sh-prevention-training/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct record</button></form>
<form method='post' action='/sea-sh-prevention-training/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sea_sh_prevention_training(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sea_sh_prevention_training(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sea-sh-prevention-training")
        self.store.audit(contract_id, "sea_sh_prevention_training", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sea-sh-prevention-training")

    def sea_sh_prevention_training_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sea_sh_prevention_training(entry_id)
        if not row:
            return error_page(["SEA/SH prevention training entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_sea_sh_prevention_training(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sea_sh_prevention_training_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown prevention training action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sea-sh-prevention-training")
        self.store.audit(row["contract_id"], f"sea_sh_prevention_training_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sea-sh-prevention-training")

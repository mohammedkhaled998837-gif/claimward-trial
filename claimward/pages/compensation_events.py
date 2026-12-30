"""Compensation events register page (SPD GCC 46.1-46.4)."""

from __future__ import annotations

from typing import Any

from ..store_compensation_events import (
    _COLUMNS,
    DECISIONS,
    EARLY_WARNING,
    EFFECTS,
    EVENT_KINDS,
    FORECAST_BASES,
    compensation_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ("reference", "kind", "event_date", "description") + _COLUMNS

_MUTABLE = _FIELDS[4:]


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _mutable_inputs() -> str:
    return f"""
<div><label>Effect *</label>
<select name='effect' required>
<option value=''>choose</option>{_options(EFFECTS)}</select></div>
<div><label>Early warning *</label>
<select name='early_warning' required>
<option value=''>choose</option>{_options(EARLY_WARNING)}</select></div>
<div><label>Warning reference</label>
<input name='warning_reference'></div>
<div><label>Warning date</label>
<input name='warning_date' type='date'></div>
<div><label>Forecast basis *</label>
<select name='forecast_basis' required>
<option value=''>choose</option>{_options(FORECAST_BASES)}</select></div>
<div><label>Forecast reference</label>
<input name='forecast_reference'></div>
<div><label>PM decision *</label>
<select name='decision' required>
<option value=''>choose</option>{_options(DECISIONS)}</select></div>
<div><label>Decision reference</label>
<input name='decision_reference'></div>
<div><label>Decision date</label>
<input name='decision_date' type='date'></div>
<div><label>Price increase</label>
<input name='price_increase'></div>
<div><label>Currency</label><input name='currency'></div>
<div><label>Extension days</label>
<input name='extension_days'></div>"""


class CompensationEventsMixin(PageHost):
    def compensation_events_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_compensation_events(contract_id)
        totals = self.store.compensation_event_totals(contract_id)
        blocks = [self._compensation_block(row) for row in rows]
        increases = (
            "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}"
                for currency, amount in sorted(totals["increase_by_currency"].items())
            )
            or "—"
        )
        body = f"""
<h1>Compensation events</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Compensation Events are listed in GCC 46.1(a)-(k): no
timely access to the Site, modification of other contractors'
schedules, delay ordered by the Project Manager or late
drawings, specifications and instructions, uncovering and
tests with no defects, non-approval of a subcontractor
without reasonable cause, ground conditions much more
difficult, instructions for an unforeseen condition caused
by the Employer or additional work for safety, others outside
the contract dates and restrictions, delay in the advance
payment, effects of the Employer's risks, and delay of the
Completion Certificate. If an event would cause additional
cost or prevent completion by the Intended Completion Date,
the Contract Price is increased and/or the date is extended,
and the Project Manager decides whether and by how much
(GCC 46.2). Assessment follows the Contractor providing
information on the effect of the event on forecast cost, and
if the Contractor's forecast is unreasonable the Project
Manager's forecast is the basis (GCC 46.3). There is no
compensation to the extent the Employer's interests are
adversely affected by lack of early warning or lack of
cooperation (GCC 46.4; Compensation Events are listed in
GCC 46.1(a)-(k)).
Source: World Bank SPD Small Works GCC 46.1-46.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Decided</th>
<th>Pending</th><th>No warning</th>
<th>Cost+time</th><th>Cost</th>
<th>Time</th><th>Neither</th>
<th>Price increase</th>
<th>Extension days</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["decided"]}</td>
<td class='num'>{totals["pending"]}</td>
<td class='num'>{totals["warning_not_given"]}</td>
<td class='num'>{totals["cost_and_time"]}</td>
<td class='num'>{totals["cost_only"]}</td>
<td class='num'>{totals["time_only"]}</td>
<td class='num'>{totals["neither"]}</td>
<td class='num'>{increases}</td>
<td class='num'>{totals["extension_days"]}</td></tr></table></div>
{"".join(blocks) or "<p>no compensation events yet.</p>"}
<div class='card'><h2>New compensation event</h2>
<form method='post' action='/contracts/{contract_id}/compensation-events'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>{_options(EVENT_KINDS)}
</select></div>
<div><label>Event date *</label>
<input name='event_date' type='date' required></div>
<div><label>Description *</label>
<input name='description' required></div>
{_mutable_inputs()}
</div>
<button>Record compensation event</button></form></div>"""
        return page("Compensation events", body)

    def _compensation_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>Event {esc(row["reference"])} — {esc(row["description"])}</h2>
<p>{esc(row["event_date"])} | {esc(EVENT_KINDS[row["kind"]])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(compensation_standing(row))}</strong></p>
<form method='post' action='/compensation-events/{row["id"]}/correct'>
<div class='grid'>
{_mutable_inputs()}
<div><label>Correction reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct event</button></form>
<form method='post' action='/compensation-events/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_compensation_event(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_compensation_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/compensation-events")
        self.store.audit(contract_id, "compensation_event", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/compensation-events")

    def compensation_event_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_compensation_event(entry_id)
        if not row:
            return error_page(["compensation event entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_MUTABLE, "reason")}
                self.store.correct_compensation_event(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_compensation_event_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown compensation event action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/compensation-events")
        self.store.audit(row["contract_id"], f"compensation_event_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/compensation-events")

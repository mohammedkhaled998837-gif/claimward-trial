"""Grievances list register page (SPD Appendix B(k))."""

from __future__ import annotations

from typing import Any

from ..store_grievances_metric import _COLUMNS, grievances_metric_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = _COLUMNS
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>Category *</label>
<select name='category' required>
<option value=''>Choose</option>
<option value='worker'>Worker grievance</option>
<option value='community'>Community grievance</option>
</select></div>
<div><label>SEA/SH allegation *</label>
<select name='allegation_state' required>
<option value=''>Choose</option>
<option value='sea_sh'>SEA/SH allegation</option>
<option value='not_sea_sh'>Not a SEA/SH allegation</option>
</select></div>
<div><label>Date received *</label>
<input name='date_received' placeholder='2027-02-03' required></div>
<div><label>Complainant age *</label>
<input name='complainant_age' required></div>
<div><label>Complainant sex *</label>
<input name='complainant_sex' required></div>
<div><label>How received *</label>
<input name='how_received' required></div>
<div><label>Referred to for action *</label>
<input name='referred_to' required></div>
<div><label>Resolution state *</label>
<select name='resolution_state' required>
<option value=''>Choose</option>
<option value='resolved'>Resolved</option>
<option value='unresolved'>Unresolved</option>
</select></div>
<div><label>Resolution</label>
<input name='resolution'></div>
<div><label>Resolution date</label>
<input name='resolution_date' placeholder='2027-02-17'></div>
<div><label>Date resolution reported to complainant</label>
<input name='reported_to_complainant_date' placeholder='2027-02-18'></div>
<div><label>Follow-up *</label>
<select name='follow_up_state' required>
<option value=''>Choose</option>
<option value='required'>Follow-up required</option>
<option value='none'>No follow-up required</option>
</select></div>
<div><label>Follow-up</label>
<input name='follow_up'></div>"""


class GrievancesMetricMixin(PageHost):
    def grievances_metric_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_grievances_metric(contract_id)
        totals = self.store.grievances_metric_totals(contract_id)
        blocks = [self._grievances_metric_block(row) for row in rows]
        body = f"""
<h1>Grievances list</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Grievances in progress reports: a list of new grievances
(e.g. the number of SEA and SH allegations) received in the
reporting period and the number of past grievances still
unresolved, by date received, complainant age and sex, how
received, to whom referred for action, the resolution and
its date if completed, the date the resolution was reported
to the complainant, and any follow-up required; worker
grievances and community grievances (Appendix B(k)). Each
record is one grievance: the reference, reporting period,
date received, complainant sex, how received and referral
are written as they are; the category is explicitly worker
or community and the allegation explicitly SEA/SH or not
SEA/SH with no default; and the complainant age is a whole
number as written (zero is allowed, negative and non-whole
are refused by name). The resolution state is explicit:
resolved with the resolution as written, a valid resolution
date not before the date received, and a date reported to
the complainant not before the resolution date; or
unresolved with no resolution, resolution date or reported
date, named unresolved against the clause with no date
invented. Follow-up is explicit: required with its text as
written, or no follow-up required with no text. The
complainant name is neither asked for nor recorded.
Source: World Bank SPD Small Works Appendix B(k)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Worker</th>
<th>Community</th><th>SEA/SH allegations</th>
<th>Resolved</th><th>Unresolved</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["worker"]}</td>
<td class='num'>{totals["community"]}</td>
<td class='num'>{totals["sea_sh"]}</td>
<td class='num'>{totals["resolved"]}</td>
<td class='num'>{totals["unresolved"]}</td></tr></table></div>
{"".join(blocks) or "<p>No grievances list records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/grievances-metric'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>Record grievance</button></form></div>"""
        return page("Grievances list", body)

    def _grievances_metric_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>Category: {esc(row["category"])}, Allegation:
{esc(row["allegation_state"])}, Received:
{esc(row["date_received"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(grievances_metric_standing(row))}</strong></p>
<form method='post' action='/grievances-metric/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct record</button></form>
<form method='post' action='/grievances-metric/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_grievances_metric(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_grievances_metric(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/grievances-metric")
        self.store.audit(contract_id, "grievances_metric", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/grievances-metric")

    def grievances_metric_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_grievances_metric(entry_id)
        if not row:
            return error_page(["grievances list entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_grievances_metric(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_grievances_metric_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown grievances list action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/grievances-metric")
        self.store.audit(row["contract_id"], f"grievances_metric_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/grievances-metric")

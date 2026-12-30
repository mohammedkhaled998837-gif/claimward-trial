"""Gender metric register page (SPD Appendix B(h))."""

from __future__ import annotations

from typing import Any

from ..store_gender_metric import gender_metric_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "workforce_group",
    "total_workers",
    "female_workers",
    "issues_state",
    "issues_text",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>Workforce group *</label>
<select name='workforce_group' required>
<option value=''>choose</option>
<option value='expats'>expats</option>
<option value='locals'>locals</option>
</select></div>
<div><label>Total workers *</label>
<input name='total_workers' required></div>
<div><label>Female workers *</label>
<input name='female_workers' required></div>
<div><label>Gender issues state *</label>
<select name='issues_state' required>
<option value=''>choose</option>
<option value='dealt'>gender issues raised and dealt with</option>
<option value='not_yet'>raised, dealing not yet recorded</option>
<option value='none'>no gender issues raised</option>
</select></div>
<div><label>Gender issues and dealing</label>
<input name='issues_text'></div>"""


class GenderMetricMixin(PageHost):
    def gender_metric_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_gender_metric(contract_id)
        totals = self.store.gender_metric_totals(contract_id)
        blocks = [self._gender_metric_block(row) for row in rows]
        body = f"""
<h1>Gender metric</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Gender in progress reports (for expats and locals
separately): the number of female workers and their
percentage of the workforce and gender issues raised and
dealt with (with cross-reference to grievances or other
sections as needed) (Appendix B(h)). Each record is one
group in one reporting period: the reference and reporting
period are written as they are, and the group is explicit,
expats or locals, with no default because the metric is for
expats and locals separately, and total workers is at least
one and female workers is from zero and not above the total
and is refused by name, and the workforce percentage is
calculated as female over total times one hundred from the
written numbers and shown with two decimal places and the
numbers themselves are exact and nothing is invented. The
issues state is explicit: raised and dealt with, with its
text as written, with cross-reference to grievances or other
sections as needed; or raised, dealing not yet recorded,
with the issues text and named so against the clause, and
the clause said no period so no period is invented; or no
issues, without text. The percentages are for each group and
are not mixed between expats and locals.
Source: World Bank SPD Small Works Appendix B(h)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Gender (for expats and locals separately): number of
female workers, percentage of workforce, gender issues
raised and dealt with (cross-reference grievances or other
sections as needed), Appendix B(h).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Expat female</th>
<th>Expat total</th><th>Expat %</th>
<th>Local female</th><th>Local total</th>
<th>Local %</th><th>Dealt</th>
<th>Not yet</th><th>None</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["expat_female"]}</td>
<td class='num'>{totals["expat_total"]}</td>
<td class='num'>{totals["expat_percent"]}</td>
<td class='num'>{totals["local_female"]}</td>
<td class='num'>{totals["local_total"]}</td>
<td class='num'>{totals["local_percent"]}</td>
<td class='num'>{totals["dealt"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["none"]}</td></tr></table></div>
{"".join(blocks) or "<p>no gender metric records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/gender-metric'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>Record gender metric</button></form></div>"""
        return page("Gender metric", body)

    def _gender_metric_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>Group: {esc(row["workforce_group"])},
Female workers: {row["female_workers"]} of {row["total_workers"]}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(gender_metric_standing(row))}</strong></p>
<form method='post' action='/gender-metric/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct metric</button></form>
<form method='post' action='/gender-metric/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_gender_metric(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_gender_metric(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/gender-metric")
        self.store.audit(contract_id, "gender_metric", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/gender-metric")

    def gender_metric_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_gender_metric(entry_id)
        if not row:
            return error_page(["gender metric entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_gender_metric(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_gender_metric_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown gender metric action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/gender-metric")
        self.store.audit(row["contract_id"], f"gender_metric_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/gender-metric")

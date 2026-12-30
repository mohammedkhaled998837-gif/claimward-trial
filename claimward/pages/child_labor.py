"""Child labor engagement-check register page (SPD GCC 9.4.15)."""

from __future__ import annotations

from typing import Any

from ..store_child_labor import EMPLOYERS, ENTRY_FIELDS, HAZARDOUS_CATEGORIES, child_labor_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("monitoring_state", "monitoring_date", "monitoring_note", "reason")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class ChildLaborMixin(PageHost):
    def child_labor_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_child_labor(contract_id)
        totals = self.store.child_labor_totals(contract_id)
        blocks = [self._child_labor_block(row) for row in rows]
        body = f"""
<h1>Child labor checks</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor, including its Subcontractors, shall not employ
a child under 14 unless national law sets a higher age as the
minimum age, and shall not engage a child between the minimum
age and 18 in work that is hazardous or interferes with the
child's education or harms health or development, and then only
after an appropriate risk assessment approved by the Project
Manager with regular monitoring by the Project Manager of
health, working conditions and hours (GCC 9.4.15). Each record
is one engagement check: the employer is chosen explicitly as
contractor or subcontractor, with the person's name, age in
whole years, the minimum age from national law and the law
reference exactly as written, with no law invented (a minimum
age below 14 is refused naming the clause limit), the work,
the place and the check date. The outcome is chosen explicitly:
engaged or not engaged, with no default; engaging a child below
the minimum age is refused naming GCC 9.4.15 and recorded as
not engaged, engaging a child between the minimum age and 18
in a hazardous category (a)-(f) from the clause wording is
refused, and engagement without a conducted risk assessment
with its date and the Project Manager approval reference is
refused. Monitoring is chosen explicitly: monitored with a
date and a health/conditions/hours note, or not yet monitored,
which is named for an engaged minor.
Source: World Bank SPD Small Works GCC 9.4.15
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor, including its Subcontractors, shall not employ
or engage a child under the age of 14 unless the national law
specifies a higher minimum age; a child between the minimum age
and 18 shall not be engaged in hazardous work, and only after
an appropriate risk assessment with the Project Manager's
approval, subject to regular monitoring, GCC 9.4.15.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Engaged</th>
<th>Not engaged</th><th>Engaged minors</th>
<th>Engaged adults</th><th>Monitored</th>
<th>Minor not yet monitored</th>
<th>Hazardous</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["engaged"]}</td>
<td class='num'>{totals["not_engaged"]}</td>
<td class='num'>{totals["engaged_minors"]}</td>
<td class='num'>{totals["engaged_adults"]}</td>
<td class='num'>{totals["monitored"]}</td>
<td class='num'>{totals["minor_not_monitored"]}</td>
<td class='num'>{totals["hazardous"]}</td></tr></table></div>
{"".join(blocks) or "<p>no checks yet.</p>"}
<div class='card'><h2>New check</h2>
<form method='post' action='/contracts/{contract_id}/child-labor'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Employer *</label>
<select name='employer' required>
<option value=''>choose</option>{_options(EMPLOYERS)}
</select></div>
<div><label>Person name *</label><input name='person_name' required></div>
<div><label>Age in whole years *</label>
<input name='age_years' inputmode='numeric' required></div>
<div><label>Minimum age *</label>
<input name='minimum_age' inputmode='numeric' required></div>
<div><label>National law reference *</label>
<input name='national_law' required></div>
<div><label>Work *</label><input name='work' required></div>
<div><label>Place *</label><input name='place' required></div>
<div><label>Check date *</label>
<input name='check_date' type='date' required></div>
<div><label>Outcome *</label>
<select name='outcome' required>
<option value=''>choose</option>
<option value='engaged'>engaged</option>
<option value='not_engaged'>not engaged</option></select></div>
<div><label>Hazardous category *</label>
<select name='hazardous_category' required>
<option value=''>choose</option>{_options(HAZARDOUS_CATEGORIES)}
</select></div>
<div><label>Risk assessment *</label>
<select name='risk_assessment_state' required>
<option value=''>choose</option>
<option value='conducted'>conducted</option>
<option value='not_conducted'>not conducted</option></select></div>
<div><label>Risk assessment date</label>
<input name='risk_assessment_date' type='date'></div>
<div><label>PM approval reference</label>
<input name='pm_approval_reference'></div>
<div><label>Monitoring *</label>
<select name='monitoring_state' required>
<option value=''>choose</option>
<option value='monitored'>monitored</option>
<option value='not_yet'>not yet monitored</option></select></div>
<div><label>Monitoring date</label>
<input name='monitoring_date' type='date'></div>
<div><label>Monitoring note (health/conditions/hours)</label>
<input name='monitoring_note'></div>
</div>
<button>Record check</button></form></div>"""
        return page("Child labor checks", body)

    def _child_labor_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>Check {esc(row["reference"])} — {esc(row["person_name"])}</h2>
<p>Employer: {esc(EMPLOYERS[row["employer"]])} |
Age {row["age_years"]} | Minimum {row["minimum_age"]} |
{esc(row["national_law"])}<br>
{esc(row["work"])} | {esc(row["place"])} |
Checked {esc(row["check_date"])}<br>
Hazardous: {esc(HAZARDOUS_CATEGORIES[row["hazardous_category"]])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(child_labor_standing(row))}</strong></p>
<form method='post' action='/child-labor/{row["id"]}/correct'>
<div class='grid'>
<div><label>Monitoring *</label>
<select name='monitoring_state' required>
<option value=''>choose</option>
<option value='monitored'>monitored</option>
<option value='not_yet'>not yet monitored</option></select></div>
<div><label>Monitoring date</label>
<input name='monitoring_date' type='date'></div>
<div><label>Monitoring note</label>
<input name='monitoring_note'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct monitoring</button></form>
<form method='post' action='/child-labor/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_child_labor(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_child_labor(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/child-labor")
        self.store.audit(contract_id, "child_labor", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/child-labor")

    def child_labor_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_child_labor(entry_id)
        if not row:
            return error_page(["child labor entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_child_labor(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_child_labor_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown child labor action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/child-labor")
        self.store.audit(row["contract_id"], f"child_labor_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/child-labor")

"""Insurance conditions compliance register page (SPD GCC 13.4)."""

from __future__ import annotations

from typing import Any

from ..store_insurance_conditions import ENTRY_FIELDS, insurance_conditions_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_COMPLIANCE_FIELDS = ENTRY_FIELDS[4:]


def _compliance_inputs() -> str:
    return """
<div><label>Compliance state *</label>
<select name='compliance_state' required>
<option value=''>choose</option>
<option value='complied'>complied</option>
<option value='not_yet'>not yet checked</option>
<option value='non_compliance'>non-compliance found</option>
</select></div>
<div><label>Checked/found date</label>
<input name='state_date' type='date'></div>
<div><label>Evidence/details</label><input name='evidence'></div>"""


class InsuranceConditionsMixin(PageHost):
    def insurance_conditions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_insurance_conditions(contract_id)
        totals = self.store.insurance_conditions_totals(contract_id)
        blocks = [self._insurance_conditions_block(row) for row in rows]
        body = f"""
<h1>Insurance conditions compliance</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Both parties must comply with any conditions in the insurance
policies. Each record is one condition in one policy for one
party: the policy and the condition are written exactly as they
are, and the party is chosen explicitly, employer or contractor,
with no default. The compliance state is explicit with no
default: complied, with the checked date and the evidence
exactly as written; or non-compliance, with the date it was
found and its details, and named against the clause; or not yet
checked, with no date and no evidence, and named as awaiting a
compliance check, against the clause, and the clause contains
no period for checking and no period is invented.
Source: World Bank SPD Small Works GCC 13.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Both parties shall comply with any conditions of the insurance
policies, GCC 13.4.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Employer</th>
<th>Contractor</th><th>Complied</th>
<th>Not yet checked</th><th>Non-compliance</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["employer"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["complied"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["non_compliance"]}</td></tr></table></div>
{"".join(blocks) or "<p>no insurance conditions recorded yet.</p>"}
<div class='card'><h2>New condition</h2>
<form method='post' action='/contracts/{contract_id}/insurance-conditions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Policy *</label><input name='policy' required></div>
<div><label>Condition *</label><input name='condition_text' required></div>
<div><label>Party *</label>
<select name='party' required>
<option value=''>choose</option>
<option value='employer'>employer</option>
<option value='contractor'>contractor</option>
</select></div>
{_compliance_inputs()}
</div>
<button>Record condition</button></form></div>"""
        return page("Insurance conditions compliance", body)

    def _insurance_conditions_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["policy"])}</h2>
<p>Condition: {esc(row["condition_text"])}<br>
Party: {esc(row["party"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(insurance_conditions_standing(row))}</strong></p>
<form method='post' action='/insurance-conditions/{row["id"]}/correct'>
<div class='grid'>
{_compliance_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct compliance</button></form>
<form method='post' action='/insurance-conditions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_insurance_conditions(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_insurance_conditions(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/insurance-conditions")
        self.store.audit(contract_id, "insurance_conditions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/insurance-conditions")

    def insurance_conditions_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_insurance_conditions(entry_id)
        if not row:
            return error_page(["insurance condition entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_COMPLIANCE_FIELDS, "reason")}
                self.store.correct_insurance_conditions(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_insurance_conditions_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown insurance condition action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/insurance-conditions")
        self.store.audit(row["contract_id"], f"insurance_conditions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/insurance-conditions")

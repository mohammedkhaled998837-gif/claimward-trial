"""Value engineering proposals page (SPD GCC 42.7)."""

from __future__ import annotations

from typing import Any

from ..store_value_engineering import BENEFITS, DECISIONS, ENTRY_FIELDS, payable_amount, proposal_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class ValueEngineeringMixin(PageHost):
    def value_engineering_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_value_engineering(contract_id)
        totals = self.store.value_engineering_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{amounts['reduction']}</td>"
            f"<td class='num'>{amounts['increase']}</td>"
            f"<td class='num'>{amounts['lifecycle_reduction']}</td>"
            f"<td class='num'>{amounts['payable']}</td></tr>"
            for currency, amounts in sorted(totals["by_currency"].items())
        )
        blocks = [self._value_engineering_block(row) for row in rows]
        body = f"""
<h1>Value engineering</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor may prepare, at its own cost, a value
engineering proposal at any time, and it shall include at a
minimum: the proposed change and the difference to the contract
requirements, a full cost/benefit analysis including an estimate
of life cycle costs, its effect on performance or functionality,
and the proposed work, its program for execution and sufficient
environmental and social information. The Employer may accept
it if it accelerates completion, reduces the Contract Price or
life cycle costs, improves quality, efficiency, safety or
sustainability, or achieves other benefits without compromising
functionality. If it is approved and reduces the Contract Price,
what is payable to the Contractor is the PCC percentage of the
reduction; and if it increases the Contract Price and reduces
life cycle costs, the full increase is payable to the Contractor
(GCC 42.7). The benefit, decision and price outcome are chosen
explicitly with no default, and the PCC percentage is written
from the PCC and no percentage is invented. Source:
World Bank SPD Small Works GCC 42.7
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor may prepare, at its own cost, a value engineering
proposal at any time, including at a minimum the proposed change
and difference, a full cost/benefit analysis including life cycle
cost, any effect on performance or functionality, and the proposed
work, its program and sufficient ES information. The Employer may
accept it for the GCC 42.7 benefits; an approved reduction pays
the PCC percentage of the reduction, and an approved increase
with reduced life cycle costs pays the full increase.)</p>
<div class='card'><h2>Totals</h2>
<p>Standing: <strong>{totals["standing"]}</strong> |
Accepted: <strong>{totals["per_decision"]["accepted"]}</strong> |
Pending: <strong>{totals["per_decision"]["pending"]}</strong> |
Rejected: <strong>{totals["per_decision"]["rejected"]}</strong></p>
<table><tr><th>Currency</th>
<th>Price reduction</th>
<th>Price increase</th>
<th>Life cycle reduction</th>
<th>Payable to Contractor (GCC 42.7)</th></tr>
{currency_rows}</table>
<p>currencies are never mixed.</p></div>
{"".join(blocks) or "<p>no value engineering proposals recorded yet.</p>"}
<div class='card'><h2>New proposal</h2>
<form method='post' action='/contracts/{contract_id}/value-engineering'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Proposal date *</label>
<input name='proposal_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Benefit *</label>
<select name='benefit' required>
<option value=''>choose</option>
<option value='accelerates_completion'>Accelerates completion (42.7)</option>
<option value='reduces_price_or_lifecycle'>Reduces price or life cycle costs (42.7)</option>
<option value='improves_quality_safety'>Improves quality, efficiency, safety or sustainability (42.7)</option>
<option value='other'>Other benefit (42.7)</option>
</select></div>
<div><label>Other benefit name</label>
<input name='benefit_other_name'></div>
<div><label>Employer decision *</label>
<select name='decision' required>
<option value=''>choose</option>
<option value='pending'>Pending</option>
<option value='accepted'>Accepted</option>
<option value='rejected'>Rejected</option>
</select></div>
<div><label>Decision reference</label>
<input name='decision_reference'></div>
<div><label>Decision date</label>
<input name='decision_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
<div><label>Contract Price outcome</label>
<select name='price_outcome'>
<option value=''>choose</option>
<option value='reduction'>Reduction (42.7)</option>
<option value='increase'>Increase, life cycle reduced (42.7)</option>
<option value='no_change'>No change</option>
</select></div>
<div><label>Currency</label><input name='currency'></div>
<div><label>Reduction/increase amount</label>
<input name='price_amount'></div>
<div><label>PCC percentage of reduction</label>
<input name='pcc_percentage'></div>
<div><label>Life cycle cost reduction</label>
<input name='lifecycle_reduction'></div>
</div>
<label>Proposed change (42.7 a) *</label>
<textarea name='proposed_change' rows='2' required></textarea>
<label>Difference to contract requirements (42.7 a) *</label>
<textarea name='difference' rows='2' required></textarea>
<label>Full cost/benefit analysis (42.7 b) *</label>
<textarea name='cost_benefit' rows='2' required></textarea>
<label>Life cycle cost estimate (42.7 b) *</label>
<textarea name='lifecycle_estimate' rows='2' required></textarea>
<label>Effect on performance/functionality (42.7 c) *</label>
<textarea name='performance_effect' rows='2' required></textarea>
<label>Proposed work (42.7 d) *</label>
<textarea name='proposed_work' rows='2' required></textarea>
<label>Program for execution (42.7 d) *</label>
<textarea name='execution_program' rows='2' required></textarea>
<label>ES information (42.7 d) *</label>
<textarea name='es_information' rows='2' required></textarea>
<button>Record</button></form></div>"""
        return page("Value engineering", body)

    def _value_engineering_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        correct_form = ""
        if row["price_outcome"] == "reduction":
            correct_form = f"""
<form method='post' action='/value-engineering/{row["id"]}/correct'>
<div class='grid'>
<div><label>PCC percentage *</label>
<input name='pcc_percentage' value='{esc(row["pcc_percentage"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct PCC percentage</button></form>"""
        return f"""
<div class='card'><h2>Proposal {esc(row["reference"])}</h2>
<p>Benefit: <strong>{esc(BENEFITS[row["benefit"]])}</strong>
{esc(row["benefit_other_name"])}<br>
Proposal: {esc(row["proposal_date"])} |
Decision: <strong>{esc(DECISIONS[row["decision"]])}</strong>
{esc(row["decision_reference"])} {esc(row["decision_date"] or "")} |
Status: <strong>{esc(row["status"])}</strong><br>
Payable: <strong>{payable_amount(row)}
{esc(row["currency"])}</strong><br>
{esc(proposal_standing(row))}<br>
Change: {esc(row["proposed_change"])}<br>
Difference: {esc(row["difference"])}<br>
Cost/benefit: {esc(row["cost_benefit"])}<br>
Life cycle: {esc(row["lifecycle_estimate"])}<br>
Performance: {esc(row["performance_effect"])}<br>
Work: {esc(row["proposed_work"])}<br>
Program: {esc(row["execution_program"])}<br>
ES: {esc(row["es_information"])}</p>
{correct_form}
<form method='post' action='/value-engineering/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_value_engineering(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_value_engineering(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/value-engineering")
        self.store.audit(contract_id, "value_engineering", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/value-engineering")

    def value_engineering_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_value_engineering(entry_id)
        if not row:
            return error_page(["value engineering entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("pcc_percentage", "reason")}
                self.store.correct_value_engineering(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_value_engineering_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown value engineering action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/value-engineering")
        self.store.audit(row["contract_id"], f"value_engineering_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/value-engineering")

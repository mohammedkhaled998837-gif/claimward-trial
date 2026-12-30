"""Conditions of labor page (SPD GCC 9.4.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_labor_conditions import ENTRY_FIELDS, labor_conditions_standing, labor_unpaid
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("due_wages", "paid_amount", "paid_date", "reason")


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _figure_inputs() -> str:
    return """
<div><label>Due wages *</label>
<input name='due_wages' required></div>
<div><label>Paid amount *</label>
<input name='paid_amount' required></div>
<div><label>Paid date</label>
<input name='paid_date' placeholder='YYYY-MM-DD'></div>"""


class LaborConditionsMixin(PageHost):
    def labor_conditions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_labor_conditions(contract_id)
        totals = self.store.labor_conditions_totals(contract_id)
        blocks = [self._labor_condition_block(row) for row in rows]
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td>"
            f"<td class='num'>{_fmt(bucket['due'])}</td>"
            f"<td class='num'>{_fmt(bucket['paid'])}</td>"
            f"<td class='num'>{_fmt(bucket['unpaid'])}</td>"
            f"<td class='num'>{_fmt(bucket['severance'])}</td></tr>"
            for currency, bucket in sorted(totals["by_currency"].items())
        )
        body = f"""
<h1>Conditions of labor</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor informs their personnel of: (a) any deduction
from their pay and the conditions of the deduction in accordance
with the applicable laws or as stated in the Specification, and
(b) their liability for personal income tax. Where the laws or
the Specification require, give written notice of termination of
engagement and details of severance payments in good time, and
pay all wages and entitlements on or before the end of the
engagement (GCC 9.4.2). Each state is chosen explicitly with no
default, fields belonging to another state are refused, the
unpaid amount is calculated and not typed, and each currency is
kept separate. Source: World Bank SPD Small
Works GCC 9.4.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall inform the Contractor's Personnel about
any deduction and its conditions and their personal income tax
liability, give written termination notice with severance
details where required, and pay all due wages and entitlements
on or before the end of their engagement.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Settled</th>
<th>Unpaid entries</th>
<th>Tax not yet</th>
<th>Notice missing</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["settled"]}</td>
<td class='num'>{totals["unpaid_entries"]}</td>
<td class='num'>{totals["tax_not_yet"]}</td>
<td class='num'>{totals["notice_missing"]}</td></tr></table>
<table><tr><th>Currency</th><th>Due</th>
<th>Paid</th><th>Unpaid</th>
<th>Severance</th></tr>
{currency_rows}</table></div>
{"".join(blocks) or "<p>no labor conditions entries yet.</p>"}
<div class='card'><h2>New personnel group</h2>
<form method='post' action='/contracts/{contract_id}/labor-conditions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Personnel group *</label>
<input name='group_name' required></div>
<div><label>Informed date *</label>
<input name='informed_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Deductions *</label>
<select name='deduction_state' required>
<option value=''>— Choose —</option>
<option value='deductions_apply'>deductions apply</option>
<option value='no_deductions'>no deductions</option>
</select></div>
<div><label>Deduction basis</label>
<select name='deduction_basis'>
<option value=''>—</option>
<option value='law'>applicable laws</option>
<option value='specification'>Specification</option>
</select></div>
<div><label>Deduction conditions</label>
<input name='deduction_conditions'></div>
<div><label>Income tax *</label>
<select name='tax_state' required>
<option value=''>— Choose —</option>
<option value='informed'>informed</option>
<option value='not_yet'>not yet</option>
</select></div>
<div><label>Tax informed date</label>
<input name='tax_informed_date' placeholder='YYYY-MM-DD'></div>
<div><label>Engagement *</label>
<select name='engagement_state' required>
<option value=''>— Choose —</option>
<option value='ongoing'>ongoing</option>
<option value='ended'>ended</option>
</select></div>
<div><label>Engagement end date</label>
<input name='engagement_end_date' placeholder='YYYY-MM-DD'></div>
<div><label>Termination notice *</label>
<select name='notice_state' required>
<option value=''>— Choose —</option>
<option value='not_required'>not required</option>
<option value='given'>given</option>
<option value='required_not_given'>required, not given</option>
</select></div>
<div><label>Notice date</label>
<input name='notice_date' placeholder='YYYY-MM-DD'></div>
<div><label>Severance amount</label>
<input name='severance_amount'></div>
<div><label>Currency *</label><input name='currency' required></div>
{_figure_inputs()}
</div>
<button>Record personnel group</button></form></div>"""
        return page("Conditions of labor", body)

    def _labor_condition_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} —
{esc(row["group_name"])}</h2>
<p>Informed {esc(row["informed_date"])} |
Deductions {esc(row["deduction_state"])}
{esc(row["deduction_basis"])} {esc(row["deduction_conditions"])} |
Tax {esc(row["tax_state"])} {esc(row["tax_informed_date"])} |
Engagement {esc(row["engagement_state"])}
{esc(row["engagement_end_date"])} |
Notice {esc(row["notice_state"])} {esc(row["notice_date"])}
severance {esc(row["severance_amount"])}<br>
Due {esc(row["due_wages"])} paid
{esc(row["paid_amount"])} {esc(row["currency"])}
{esc(row["paid_date"])} | Unpaid
{_fmt(labor_unpaid(row))} {esc(row["currency"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(labor_conditions_standing(row))}</strong></p>
<form method='post' action='/labor-conditions/{row["id"]}/correct'>
<div class='grid'>
{_figure_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct figures</button></form>
<form method='post' action='/labor-conditions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_labor_condition(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_labor_condition(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/labor-conditions")
        self.store.audit(contract_id, "labor_conditions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/labor-conditions")

    def labor_condition_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_labor_condition(entry_id)
        if not row:
            return error_page(["labor conditions entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_labor_condition(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_labor_condition_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown labor conditions action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/labor-conditions")
        self.store.audit(row["contract_id"], f"labor_conditions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/labor-conditions")

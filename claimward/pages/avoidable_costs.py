"""Avoidable costs register page (SPD GCC 42.5)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_avoidable_costs import ENTRY_FIELDS, avoidable_costs_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[5:]


def _state_inputs() -> str:
    return """
<div><label>Early warning state *</label>
<select name='warning_state' required>
<option value=''>choose</option>
<option value='given'>given</option>
<option value='not_given'>not given</option>
</select></div>
<div><label>Warning date</label>
<input name='warning_date' type='date'></div>
<div><label>Warning reference</label>
<input name='warning_reference'></div>
<div><label>Assessment state *</label>
<select name='assessment_state' required>
<option value=''>choose</option>
<option value='avoidable'>avoidable</option>
<option value='unavoidable'>unavoidable</option>
<option value='not_yet'>not yet assessed</option>
</select></div>
<div><label>Avoidable amount</label>
<input name='avoidable_amount'></div>
<div><label>Assessment date</label>
<input name='assessment_date' type='date'></div>
<div><label>Assessment reference</label>
<input name='assessment_reference'></div>"""


class AvoidableCostsMixin(PageHost):
    def avoidable_costs_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_avoidable_costs(contract_id)
        totals = self.store.avoidable_costs_totals(contract_id)
        blocks = [self._avoidable_costs_block(row) for row in rows]

        def money(by_currency: dict[str, Decimal]) -> str:
            return "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}" for currency, amount in sorted(by_currency.items())
            )

        body = f"""
<h1>Avoidable costs</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor is not entitled to additional payment for
costs that could have been avoided if early warning had been
given. Each record is one additional-payment claim: the
variation or cost is written as it is, and the claimed amount
is a Decimal in a named currency, and no amount or currency
is invented. The early warning state is explicit with no
default: given, with its date and its reference, or not
given, with no fields. And the assessment is explicit:
avoidable, with the assessed amount (positive and not above
the amount claimed, otherwise it is rejected naming the
clause and the two amounts) and the assessment date, which is
not before the claim, and its reference, and it is named as
not entitled to this amount against the clause and the
remainder is shown; or unavoidable, with a date and a
reference and with no amount; or not yet assessed, with no
fields, and it is named as awaiting assessment, and the
clause has no period for the assessment and no period is
invented. The totals are for each currency on its own and
are not mixed.
Source: World Bank SPD Small Works GCC 42.5
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall not be entitled to additional payment
for costs that could have been avoided by giving early
warning, GCC 42.5.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Warning given</th>
<th>Not given</th><th>Avoidable</th>
<th>Unavoidable</th><th>Not yet assessed</th>
<th>Claimed by currency</th>
<th>Not entitled by currency</th>
<th>Remainder by currency</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["given"]}</td>
<td class='num'>{totals["not_given"]}</td>
<td class='num'>{totals["avoidable"]}</td>
<td class='num'>{totals["unavoidable"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td>{money(totals["claimed_by_currency"]) or "—"}</td>
<td>{money(totals["avoidable_by_currency"]) or "—"}</td>
<td>{money(totals["remainder_by_currency"]) or "—"}</td></tr></table></div>
{"".join(blocks) or "<p>no avoidable cost claims yet.</p>"}
<div class='card'><h2>New claim</h2>
<form method='post' action='/contracts/{contract_id}/avoidable-costs'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Variation / cost *</label>
<input name='variation_cost' required></div>
<div><label>Claimed amount *</label>
<input name='claimed_amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Claim date *</label>
<input name='claim_date' type='date' required></div>
{_state_inputs()}
</div>
<button>Record claim</button></form></div>"""
        return page("Avoidable costs", body)

    def _avoidable_costs_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        claimed = f"{row['currency']} {format(Decimal(row['claimed_amount']), 'f')}"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["variation_cost"])}</h2>
<p>Claimed: {esc(claimed)}<br>
Claimed on: {esc(row["claim_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(avoidable_costs_standing(row))}</strong></p>
<form method='post' action='/avoidable-costs/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct warning/assessment</button></form>
<form method='post' action='/avoidable-costs/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_avoidable_costs(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_avoidable_costs(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/avoidable-costs")
        self.store.audit(contract_id, "avoidable_costs", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/avoidable-costs")

    def avoidable_costs_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_avoidable_costs(entry_id)
        if not row:
            return error_page(["avoidable cost entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_avoidable_costs(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_avoidable_costs_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown avoidable cost action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/avoidable-costs")
        self.store.audit(row["contract_id"], f"avoidable_costs_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/avoidable-costs")

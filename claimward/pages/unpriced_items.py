"""Unpriced items register page (SPD GCC 45.4)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_unpriced_items import ENTRY_FIELDS, unpriced_items_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[5:]


def _state_inputs() -> str:
    return """
<div><label>Rate state *</label>
<select name='rate_state' required>
<option value=''>choose</option>
<option value='no_rate'>no rate entered</option>
<option value='rate_entered'>rate entered</option>
</select></div>
<div><label>Rate reference</label>
<input name='rate_reference'></div>"""


class UnpricedItemsMixin(PageHost):
    def unpriced_items_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_unpriced_items(contract_id)
        totals = self.store.unpriced_items_totals(contract_id)
        blocks = [self._unpriced_items_block(row) for row in rows]

        def money(by_currency: dict[str, Decimal]) -> str:
            return "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}" for currency, amount in sorted(by_currency.items())
            )

        body = f"""
<h1>Unpriced items</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Items of the Works for which no rate or price has been
entered shall not be paid for by the Employer, and are deemed
covered by other rates and prices in the Contract. Each record
is one item claimed in the month: the item is written as it is,
and the claimed amount is a Decimal in a named currency, and no
amount or currency is invented. The rate state is explicit with
no default: no rate entered, with no rate reference, is named
shall not be paid and covered by other rates against the clause,
and its amount is counted as not paid for each currency; or a
rate entered with its reference as written is named outside the
clause's bar, and the program records the entered rate reference
and does not pay the item. Totals are for each currency on its
own and are never mixed.
Source: World Bank SPD Small Works GCC 45.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Items of the Works for which no rate or price has been
entered shall not be paid for by the Employer and shall be
deemed covered by other rates and prices in the Contract,
GCC 45.4.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>No rate entered</th>
<th>Rate entered</th>
<th>Claimed by currency</th>
<th>Shall not be paid by currency</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["no_rate"]}</td>
<td class='num'>{totals["rate_entered"]}</td>
<td>{money(totals["claimed_by_currency"]) or "—"}</td>
<td>{money(totals["not_paid_by_currency"]) or "—"}</td></tr></table></div>
{"".join(blocks) or "<p>no unpriced items yet.</p>"}
<div class='card'><h2>New item</h2>
<form method='post' action='/contracts/{contract_id}/unpriced-items'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Item *</label><input name='item' required></div>
<div><label>Claimed amount *</label>
<input name='claimed_amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Claim date *</label>
<input name='claim_date' type='date' required></div>
{_state_inputs()}
</div>
<button>Record item</button></form></div>"""
        return page("Unpriced items", body)

    def _unpriced_items_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        claimed = f"{row['currency']} {format(Decimal(row['claimed_amount']), 'f')}"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["item"])}</h2>
<p>Claimed: {esc(claimed)}<br>
Claimed on: {esc(row["claim_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(unpriced_items_standing(row))}</strong></p>
<form method='post' action='/unpriced-items/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct rate state</button></form>
<form method='post' action='/unpriced-items/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_unpriced_items(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_unpriced_items(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/unpriced-items")
        self.store.audit(contract_id, "unpriced_items", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/unpriced-items")

    def unpriced_items_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_unpriced_items(entry_id)
        if not row:
            return error_page(["unpriced item entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_unpriced_items(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_unpriced_items_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown unpriced item action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/unpriced-items")
        self.store.audit(row["contract_id"], f"unpriced_items_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/unpriced-items")

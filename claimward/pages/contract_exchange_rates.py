"""Contract exchange rates register page (SPD GCC 43.1)."""

from __future__ import annotations

from typing import Any

from ..store_contract_exchange_rates import ENTRY_FIELDS, contract_exchange_rate_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class ContractExchangeRatesMixin(PageHost):
    def contract_exchange_rates_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_contract_exchange_rates(contract_id)
        totals = self.store.contract_exchange_rate_totals(contract_id)
        blocks = [self._contract_exchange_rate_block(row) for row in rows]
        body = f"""
<h1>Contract exchange rates</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The updated cash flow forecast includes the Contract's different
currencies converted at the Contract exchange rates (GCC 43.1).
Each record is one exchange rate written in the Contract: the two
currencies are written explicitly and are different, the rate is a
positive number, its direction is chosen explicitly with no
guessing, and its source reference in the Contract and its date.
One standing rate per currency pair; a second standing rate for
the same pair, even reversed, is refused by name. Correction,
cancellation and restoration are with a written reason and the
history is kept. A forecast in another currency is converted to
the Contract currency at the standing rate and compared with what
was actually approved, and if no rate is recorded for the pair it
is named not converted and no rate is invented. These are the
Contract rates for converting forecasts, not the bid rates in
GCC 48.1.
Source: World Bank SPD Small Works GCC 43.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Updated cash flow forecast includes the Contract's different
currencies converted as necessary using the Contract exchange
rates, GCC 43.1; one standing rate per currency pair, direction
chosen explicitly, no rate invented.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Currency pairs</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td>{esc(", ".join(totals["pairs"]))}</td></tr></table></div>
{"".join(blocks) or "<p>no Contract exchange rates recorded yet.</p>"}
<div class='card'><h2>New rate</h2>
<form method='post' action='/contracts/{contract_id}/contract-exchange-rates'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>From currency *</label><input name='from_currency' required></div>
<div><label>To currency *</label><input name='to_currency' required></div>
<div><label>Rate *</label><input name='rate' required inputmode='decimal'></div>
<div><label>Rate basis *</label>
<select name='rate_basis' required>
<option value=''>choose</option>
<option value='to_per_from'>to-currency units per 1 from-currency unit</option>
<option value='from_per_to'>from-currency units per 1 to-currency unit</option>
</select></div>
<div><label>Source reference in the Contract *</label>
<input name='source_reference' required></div>
<div><label>Rate date *</label>
<input name='rate_date' type='date' required></div>
</div>
<button>Record rate</button></form></div>"""
        return page("Contract exchange rates", body)

    def _contract_exchange_rate_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with a reason" if action_name == "cancel" else "Restore entry with a reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["from_currency"])} / {esc(row["to_currency"])}</h2>
<p>Rate: {esc(row["rate"])} ({esc(row["rate_basis"])})<br>
Source: {esc(row["source_reference"])} ({esc(row["rate_date"])})<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(contract_exchange_rate_standing(row))}</strong></p>
<form method='post' action='/contract-exchange-rates/{row["id"]}/correct'>
<div class='grid'>
<div><label>Corrected rate *</label>
<input name='rate' required inputmode='decimal'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct rate</button></form>
<form method='post' action='/contract-exchange-rates/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_contract_exchange_rate(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_contract_exchange_rate(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/contract-exchange-rates")
        self.store.audit(contract_id, "contract_exchange_rates", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/contract-exchange-rates")

    def contract_exchange_rate_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_contract_exchange_rate(entry_id)
        if not row:
            return error_page(["contract exchange rate entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("rate", "reason")}
                self.store.correct_contract_exchange_rate(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_contract_exchange_rate_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown contract exchange rate action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/contract-exchange-rates")
        self.store.audit(row["contract_id"], f"contract_exchange_rates_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/contract-exchange-rates")

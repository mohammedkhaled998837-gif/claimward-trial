"""Currency proportions register page (SPD GCC 45.3)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_currency_proportions import ENTRY_FIELDS, PROPORTION_BASES, proportion_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


class CurrencyProportionsMixin(PageHost):
    def currency_proportions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_currency_proportions(contract_id)
        totals = self.store.currency_proportion_totals(contract_id)
        blocks = [self._proportion_block(row) for row in rows]
        split_block = ""
        amount = str(query.get("split_amount") or "").strip()
        if amount:
            try:
                split = self.store.split_currency_proportions(contract_id, amount)
            except ValueError as exc:
                return error_page([str(exc)], f"/contracts/{contract_id}/currency-proportions")
            share_rows = "".join(
                f"<tr><td>{esc(s['currency'])}</td>"
                f"<td class='num'>{_fmt(s['percent'])}%</td>"
                f"<td class='num'>{_fmt(s['share'])}</td></tr>"
                for s in split["shares"]
            )
            unallocated = ""
            if split["unallocated"] != 0:
                unallocated = (
                    f"<p>unallocated remainder: "
                    f"<strong>{_fmt(split['unallocated'])}</strong> "
                    f"({_fmt(totals['remaining_percent'])}% of the amount; "
                    "no currency is invented for it)</p>"
                )
            split_block = f"""
<div class='card'><h2>Split of {_fmt(split["amount"])}</h2>
<table><tr><th>Currency</th><th>Percent</th>
<th>Share</th></tr>{share_rows}</table>{unallocated}</div>"""
        complete = (
            "complete (100%)"
            if totals["complete"]
            else f"incomplete, {_fmt(totals['remaining_percent'])}% unallocated (named, no currency invented)"
        )
        body = f"""
<h1>Currency proportions</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Unless otherwise stated, all payments and deductions are
paid or charged in the proportions of currencies comprising
the Contract Price (GCC 45.3). Each proportion is written
from the contract explicitly and there is no default
proportion, and if otherwise stated, where it is stated must
be named. The sum of standing proportions must not exceed
100%, and the remainder is named unallocated and no currency
is invented for it.
Source: World Bank SPD Small Works GCC 45.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Total</th>
<th>Unallocated</th><th>Otherwise stated</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{_fmt(totals["total_percent"])}%</td>
<td class='num'>{_fmt(totals["remaining_percent"])}%</td>
<td class='num'>{totals["otherwise_stated"]}</td></tr></table>
<p>{esc(complete)}</p>
<form method='get' action='/contracts/{contract_id}/currency-proportions'>
<div><label>Split amount</label>
<input name='split_amount' value='{esc(amount)}'></div>
<button class='secondary'>Split</button></form></div>
{split_block}
{"".join(blocks) or "<p>no currency proportions yet.</p>"}
<div class='card'><h2>New currency proportion</h2>
<form method='post' action='/contracts/{contract_id}/currency-proportions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Percent % *</label><input name='percent' required></div>
<div><label>Basis *</label>
<select name='basis' required>
<option value=''>choose</option>{_options(PROPORTION_BASES)}
</select></div>
<div><label>Stated reference (otherwise stated only)</label>
<input name='stated_reference'></div>
</div>
<button>Record proportion</button></form></div>"""
        return page("Currency proportions", body)

    def _proportion_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["currency"])}
{esc(row["percent"])}%</h2>
<p>Basis: {esc(PROPORTION_BASES[row["basis"]])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(proportion_standing(row))}</strong></p>
<form method='post' action='/currency-proportions/{row["id"]}/correct'>
<div class='grid'>
<div><label>Percent % *</label><input name='percent' required></div>
<div><label>Basis *</label>
<select name='basis' required>
<option value=''>choose</option>{_options(PROPORTION_BASES)}
</select></div>
<div><label>Stated reference</label>
<input name='stated_reference'></div>
<div><label>Correction reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct proportion</button></form>
<form method='post' action='/currency-proportions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_currency_proportion(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_currency_proportion(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/currency-proportions")
        self.store.audit(contract_id, "currency_proportion", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/currency-proportions")

    def currency_proportion_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_currency_proportion(entry_id)
        if not row:
            return error_page(["currency proportion entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("percent", "basis", "stated_reference", "reason")}
                self.store.correct_currency_proportion(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_currency_proportion_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown currency proportion action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/currency-proportions")
        self.store.audit(row["contract_id"], f"currency_proportion_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/currency-proportions")

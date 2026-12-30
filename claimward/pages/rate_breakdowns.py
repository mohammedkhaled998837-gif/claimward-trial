"""Rate cost breakdown register page (SPD GCC 41.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_rate_breakdowns import ENTRY_FIELDS, rate_breakdowns_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_BREAKDOWN_FIELDS = ENTRY_FIELDS[5:]


def _breakdown_inputs() -> str:
    return """
<div><label>Breakdown state *</label>
<select name='breakdown_state' required>
<option value=''>choose</option>
<option value='provided'>provided</option>
<option value='not_yet'>not yet provided</option>
</select></div>
<div><label>Provided date</label>
<input name='provided_date' type='date'></div>
<div><label>Labor amount</label><input name='labor_amount'></div>
<div><label>Materials amount</label><input name='materials_amount'></div>
<div><label>Equipment amount</label><input name='equipment_amount'></div>
<div><label>Other amount</label><input name='other_amount'></div>"""


class RateBreakdownsMixin(PageHost):
    def rate_breakdowns_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_rate_breakdowns(contract_id)
        totals = self.store.rate_breakdowns_totals(contract_id)
        blocks = [self._rate_breakdowns_block(row) for row in rows]
        rates = "; ".join(
            f"{esc(currency)} {esc(format(amount, 'f'))}"
            for currency, amount in sorted(totals["rates_by_currency"].items())
        )
        body = f"""
<h1>Rate cost breakdowns</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If the Project Manager requests it, the Contractor shall provide
him with a detailed cost breakdown of any rate in the Bill of
Quantities. Each record is one request for one item rate: the item
is written as it is, and the rate is a Decimal amount in a named
currency, with no rate or currency invented. The breakdown state is
explicit with no default: provided, with a date not before the
request and labor, materials, equipment and other components all
written explicitly (zero is written as zero and is not guessed)
and no negative component, and the components must sum exactly to
the rate or the request is refused naming the item and both totals
and nothing is recorded; or not yet provided, with no date and no
components, named as awaiting the breakdown against the item, and
the clause has no period for providing it and no period is
invented. Rate totals are per currency separately and are not
mixed.
Source: World Bank SPD Small Works GCC 41.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If requested by the Project Manager, the Contractor shall
provide the Project Manager with a detailed cost breakdown of
any rate in the Bill of Quantities, GCC 41.2.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Provided</th>
<th>Not yet provided</th><th>Rates by currency</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td>{rates or "—"}</td></tr></table></div>
{"".join(blocks) or "<p>no rate breakdown requests yet.</p>"}
<div class='card'><h2>New request</h2>
<form method='post' action='/contracts/{contract_id}/rate-breakdowns'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>BOQ item *</label><input name='boq_item' required></div>
<div><label>Rate amount *</label><input name='rate_amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Request date *</label>
<input name='request_date' type='date' required></div>
{_breakdown_inputs()}
</div>
<button>Record request</button></form></div>"""
        return page("Rate cost breakdowns", body)

    def _rate_breakdowns_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        rate = f"{row['currency']} {format(Decimal(row['rate_amount']), 'f')}"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["boq_item"])}</h2>
<p>Rate: {esc(rate)}<br>
Requested: {esc(row["request_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(rate_breakdowns_standing(row))}</strong></p>
<form method='post' action='/rate-breakdowns/{row["id"]}/correct'>
<div class='grid'>
{_breakdown_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct breakdown</button></form>
<form method='post' action='/rate-breakdowns/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_rate_breakdowns(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_rate_breakdowns(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/rate-breakdowns")
        self.store.audit(contract_id, "rate_breakdowns", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/rate-breakdowns")

    def rate_breakdowns_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_rate_breakdowns(entry_id)
        if not row:
            return error_page(["rate breakdown entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_BREAKDOWN_FIELDS, "reason")}
                self.store.correct_rate_breakdowns(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_rate_breakdowns_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown rate breakdown action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/rate-breakdowns")
        self.store.audit(row["contract_id"], f"rate_breakdowns_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/rate-breakdowns")

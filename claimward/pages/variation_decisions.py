"""Variation decision register page (SPD GCC 42.3-42.4)."""

from __future__ import annotations

from typing import Any

from ..store_variation_decisions import (
    _COLUMNS,
    COMPENSATION_STATES,
    ORDER_STATES,
    PATHS,
    variation_decision_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ("reference", "variation", "decision_date") + _COLUMNS

_CORRECT_FIELDS = _FIELDS[3:] + ("reason",)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _decision_inputs() -> str:
    return f"""
<div><label>Path *</label>
<select name='path' required>
<option value=''>Choose</option>{_options(PATHS)}
</select></div>
<div><label>Quotation reference</label>
<input name='quotation_reference'></div>
<div><label>Quotation amount</label>
<input name='quotation_amount'></div>
<div><label>Currency</label><input name='currency'></div>
<div><label>Order state</label>
<select name='order_state'>
<option value=''>Choose</option>{_options(ORDER_STATES)}
</select></div>
<div><label>Order reference</label>
<input name='order_reference'></div>
<div><label>Order date</label>
<input name='order_date' type='date'></div>
<div><label>Project Manager forecast change</label>
<input name='forecast_amount'></div>
<div><label>Forecast basis</label>
<input name='forecast_basis'></div>
<div><label>Urgency reason</label>
<input name='urgency_reason'></div>
<div><label>Compensation Event</label>
<select name='compensation_state'>
<option value=''>Choose</option>{_options(COMPENSATION_STATES)}
</select></div>
<div><label>Compensation reference</label>
<input name='compensation_reference'></div>"""


class VariationDecisionsMixin(PageHost):
    def variation_decisions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_variation_decisions(contract_id)
        totals = self.store.variation_decision_totals(contract_id)
        blocks = [self._decision_block(row) for row in rows]
        quotations = "; ".join(
            f"{esc(currency)} {esc(str(amount))}"
            for currency, amount in sorted(totals["quotation_by_currency"].items())
        )
        forecasts = "; ".join(
            f"{esc(currency)} {esc(str(amount))}" for currency, amount in sorted(totals["forecast_by_currency"].items())
        )
        body = f"""
<h1>Variation decisions</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If the Contractor's quotation is unreasonable, the Project
Manager may order the Variation and change the Contract Price
based on his own forecast of the effects of the Variation on
the Contractor's costs (GCC 42.3). If the Project Manager
decides that the urgency of varying the work would prevent a
quotation being given and considered without delaying the
work, no quotation shall be given and the Variation shall be
treated as a Compensation Event (GCC 42.4). The path is chosen
explicitly with no default, and "not yet ordered" and
"Compensation Event not yet recorded" are counted under their
own headings.
Source: World Bank SPD Small Works GCC 42.3-42.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Unreasonable</th>
<th>Urgent</th><th>Ordered</th>
<th>Not ordered yet</th><th>Event recorded</th>
<th>Not yet recorded</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["unreasonable_quotation"]}</td>
<td class='num'>{totals["urgent_no_quotation"]}</td>
<td class='num'>{totals["ordered"]}</td>
<td class='num'>{totals["not_ordered"]}</td>
<td class='num'>{totals["compensation_recorded"]}</td>
<td class='num'>{totals["compensation_not_yet"]}</td></tr></table>
<p>Quotations by currency: {quotations or "—"}<br>
Forecast changes by currency:
{forecasts or "—"}</p></div>
{"".join(blocks) or "<p>No variation decisions yet.</p>"}
<div class='card'><h2>New variation decision</h2>
<form method='post' action='/contracts/{contract_id}/variation-decisions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Variation *</label><input name='variation' required></div>
<div><label>Decision date *</label>
<input name='decision_date' type='date' required></div>
{_decision_inputs()}
</div>
<button>Record decision</button></form></div>"""
        return page("Variation decisions", body)

    def _decision_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with a reason" if action_name == "cancel" else "Restore entry with a reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["variation"])}</h2>
<p>Decision date: {esc(row["decision_date"])}<br>
Path: {esc(PATHS.get(row["path"], row["path"]))}<br>
Quotation: {esc(row["quotation_reference"])}
{esc(row["quotation_amount"])} {esc(row["currency"])}<br>
Order:
{esc(ORDER_STATES.get(row["order_state"], row["order_state"]))}
{esc(row["order_date"])} {esc(row["order_reference"])}<br>
Forecast change: {esc(row["forecast_amount"])}
{esc(row["currency"])} — {esc(row["forecast_basis"])}<br>
Urgency: {esc(row["urgency_reason"])}<br>
Compensation Event:
{esc(COMPENSATION_STATES.get(row["compensation_state"], row["compensation_state"]))}
{esc(row["compensation_reference"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(variation_decision_standing(row))}</strong></p>
<form method='post' action='/variation-decisions/{row["id"]}/correct'>
<div class='grid'>
{_decision_inputs()}
<div><label>Correction reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct path</button></form>
<form method='post' action='/variation-decisions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_variation_decision(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_variation_decision(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/variation-decisions")
        self.store.audit(contract_id, "variation_decision", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/variation-decisions")

    def variation_decision_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_variation_decision(entry_id)
        if not row:
            return error_page(["variation decision entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_variation_decision(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_variation_decision_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown variation decision action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/variation-decisions")
        self.store.audit(row["contract_id"], f"variation_decision_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/variation-decisions")

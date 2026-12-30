"""Rate adjustment cap register page (SPD GCC 41.1)."""

from __future__ import annotations

from typing import Any

from ..store_rate_adjustment_cap import ENTRY_FIELDS, rate_adjustment_cap_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_APPROVAL_FIELDS = ENTRY_FIELDS[6:]


def _approval_inputs() -> str:
    return """
<div><label>Employer approval state *</label>
<select name='approval_state' required>
<option value=''>choose</option>
<option value='approved'>approved (prior)</option>
<option value='not_approved'>not approved</option>
<option value='not_yet'>not yet</option>
</select></div>
<div><label>Approval/decision reference</label>
<input name='approval_reference'></div>
<div><label>Approval/decision date</label>
<input name='approval_date' type='date'></div>"""


class RateAdjustmentCapMixin(PageHost):
    def rate_adjustment_cap_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_rate_adjustment_cap(contract_id)
        totals = self.store.rate_adjustment_cap_totals(contract_id)
        blocks = [self._rate_adjustment_cap_block(row) for row in rows]
        body = f"""
<h1>Rate adjustment cap</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Project Manager shall not adjust rates because of changes in
quantities if that would increase the Initial Contract Price by
more than 15%, except with the prior approval of the Employer.
Each record is one adjustment: the item and the adjustment date as
written, and the Initial Contract Price and the Contract Price
after adjustment are positive Decimal amounts in a named currency,
and the excess percentage is calculated exactly. The Employer
approval state is explicit with no default (prior approval with
its reference and its date, which is not after the adjustment
date, or not approved with the decision reference and its date, or
not yet with no fields). An excess of 15% or less is within the
cap, one over 15% with prior approval is named as permitted by
it, and one over it without it is named as not to be adjusted
except with prior approval. Correction of the approval state,
cancellation and restore are by reason and the history is kept.
Source: World Bank SPD Small Works GCC 41.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Project Manager shall not adjust rates from changes in
quantities if thereby the Initial Contract Price is exceeded
by more than 15 percent, except with the prior approval of
the Employer, GCC 41.1.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Within cap</th>
<th>Over cap</th><th>Approved</th>
<th>Not approved</th><th>Not yet</th>
<th>Over without approval</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["within_cap"]}</td>
<td class='num'>{totals["over_cap"]}</td>
<td class='num'>{totals["approved"]}</td>
<td class='num'>{totals["not_approved"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["over_without_approval"]}</td></tr></table></div>
{"".join(blocks) or "<p>no adjustments yet.</p>"}
<div class='card'><h2>New adjustment</h2>
<form method='post' action='/contracts/{contract_id}/rate-adjustment-cap'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>BOQ item *</label>
<input name='item' required></div>
<div><label>Adjustment date *</label>
<input name='adjustment_date' type='date' required></div>
<div><label>Initial Contract Price *</label>
<input name='initial_price' required></div>
<div><label>Contract Price after adjustment *</label>
<input name='adjusted_price' required></div>
<div><label>Currency *</label>
<input name='currency' required></div>
{_approval_inputs()}
</div>
<button>Record adjustment</button></form></div>"""
        return page("Rate adjustment cap", body)

    def _rate_adjustment_cap_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["item"])}</h2>
<p>Adjusted: {esc(row["adjustment_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(rate_adjustment_cap_standing(row))}</strong></p>
<form method='post' action='/rate-adjustment-cap/{row["id"]}/correct'>
<div class='grid'>
{_approval_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct approval</button></form>
<form method='post' action='/rate-adjustment-cap/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_rate_adjustment_cap(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_rate_adjustment_cap(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/rate-adjustment-cap")
        self.store.audit(contract_id, "rate_adjustment_cap", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/rate-adjustment-cap")

    def rate_adjustment_cap_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_rate_adjustment_cap(entry_id)
        if not row:
            return error_page(["rate adjustment cap entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_APPROVAL_FIELDS, "reason")}
                self.store.correct_rate_adjustment_cap(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_rate_adjustment_cap_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown rate adjustment cap action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/rate-adjustment-cap")
        self.store.audit(row["contract_id"], f"rate_adjustment_cap_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/rate-adjustment-cap")

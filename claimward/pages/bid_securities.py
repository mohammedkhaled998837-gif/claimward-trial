"""Bid security / bid-securing declaration page (ITB 19)."""

from __future__ import annotations

from typing import Any

from ..store_bid_securities import bid_securities_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "furnished_on",
    "bidder",
    "instrument",
    "form_basis",
    "security_form",
    "amount",
    "currency",
    "issuer",
    "valid_until",
    "outcome",
    "held_basis",
    "returned_on",
    "return_basis",
    "forfeit_ground",
    "forfeit_detail",
)
_CORRECT_FIELDS = _FIELDS[2:]


def _entry_inputs() -> str:
    return """
<div><label>Bidder *</label>
<input name='bidder' required></div>
<div><label>Instrument *</label>
<select name='instrument' required>
<option value=''>choose</option>
<option value='bid_securing_declaration'>Bid-Securing Declaration</option>
<option value='bid_security'>Bid Security</option>
</select></div>
<div><label>Declaration form basis</label>
<input name='form_basis'></div>
<div><label>Security form</label>
<select name='security_form'>
<option value=''>choose</option>
<option value='unconditional_guarantee'>unconditional guarantee</option>
<option value='irrevocable_letter_of_credit'>irrevocable letter of credit</option>
<option value='cashiers_or_certified_check'>cashier's or certified check</option>
<option value='other_bds_security'>other security specified in the BDS</option>
</select></div>
<div><label>Amount</label><input name='amount'></div>
<div><label>Currency</label><input name='currency'></div>
<div><label>Issuer</label><input name='issuer'></div>
<div><label>Valid until</label><input name='valid_until'></div>
<div><label>Outcome *</label>
<select name='outcome' required>
<option value=''>choose</option>
<option value='held'>held</option>
<option value='returned'>returned</option>
<option value='forfeited'>forfeited</option>
</select></div>
<div><label>Held basis</label>
<input name='held_basis'></div>
<div><label>Returned on</label>
<input name='returned_on'></div>
<div><label>Return basis</label>
<input name='return_basis'></div>
<div><label>Forfeit ground</label>
<select name='forfeit_ground'>
<option value=''>choose</option>
<option value='withdrawn_before_validity_expiry'>withdrew Bid before validity expiry</option>
<option value='failed_to_sign'>failed to sign the Contract</option>
<option value='failed_to_furnish_performance'>failed to furnish Performance Security</option>
</select></div>
<div><label>Forfeit detail</label>
<input name='forfeit_detail'></div>"""


class BidSecuritiesMixin(PageHost):
    def bid_securities_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_bid_securities(contract_id)
        totals = self.store.bid_securities_totals(contract_id)
        blocks = [self._bid_securities_block(row) for row in rows]
        body = f"""
<h1>Bid security</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Bidder furnishes, with the technical part of its Bid,
a Bid-Securing Declaration (Section IV form) or a Bid
Security in the amount and currency specified in the BDS,
as the BDS specifies (ITB 19.1/19.2). The Bid Security is
a demand security: an unconditional guarantee from a bank
or a non-bank financial institution, an irrevocable letter
of credit, a cashier's or certified check, or another
security specified in the BDS (ITB 19.3), and is valid for
28 days after the Bid validity expiry — it is recorded as
written and is not calculated. It is returned as soon as
possible when the successful Bidder signs the Contract and
furnishes the Performance Security (and the environmental
and social security if required) (ITB 19.5/19.6), and may
be forfeited if the Bidder withdrew its Bid before the
validity expiry or the successful Bidder failed to sign
the Contract or failed to furnish the security (ITB 19.7).
Each record is one instrument from one Bidder: the
reference, the date and the Bidder are written as they
are. The instrument, the security form and the outcome
are explicit with no default, cross fields are rejected,
and a declaration is not forfeited.
Source: World Bank SPD Small Works ITB 19
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Declaration</th>
<th>Security</th><th>Held</th>
<th>Returned</th><th>Forfeited</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["declaration"]}</td>
<td class='num'>{totals["security"]}</td>
<td class='num'>{totals["held"]}</td>
<td class='num'>{totals["returned"]}</td>
<td class='num'>{totals["forfeited"]}</td></tr></table></div>
{"".join(blocks) or "<p>no bid security records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/bid-securities'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Furnished on *</label>
<input name='furnished_on' required></div>
{_entry_inputs()}
</div>
<button>Record bid security</button></form></div>"""
        return page("Bid security", body)

    def _bid_securities_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Furnished on: {esc(row["furnished_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(bid_securities_standing(row))}</strong></p>
<form method='post' action='/bid-securities/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct bid security</button></form>
<form method='post' action='/bid-securities/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_bid_securities(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_bid_securities(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bid-securities")
        self.store.audit(contract_id, "bid_securities", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/bid-securities")

    def bid_securities_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_bid_securities(entry_id)
        if not row:
            return error_page(["bid security entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_bid_securities(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_bid_securities_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown bid security action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/bid-securities")
        self.store.audit(row["contract_id"], f"bid_securities_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/bid-securities")

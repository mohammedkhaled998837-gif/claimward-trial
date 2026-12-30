"""Bid validity page (ITB 18)."""

from __future__ import annotations

from typing import Any

from ..store_bid_validity import bid_validity_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "recorded_on",
    "bidder",
    "valid_until",
    "standing_kind",
    "valid_basis",
    "rejection_basis",
    "extension_kind",
    "extension_detail",
    "extended_until",
    "security_standing",
    "security_extended_until",
    "no_security_basis",
)
_CORRECT_FIELDS = _FIELDS[2:]


def _entry_inputs() -> str:
    return """
<div><label>Bidder *</label>
<input name='bidder' required></div>
<div><label>Valid until *</label>
<input name='valid_until' required></div>
<div><label>Standing *</label>
<select name='standing_kind' required>
<option value=''>choose</option>
<option value='valid'>valid</option>
<option value='nonresponsive'>nonresponsive</option>
</select></div>
<div><label>Valid basis</label>
<input name='valid_basis'></div>
<div><label>Rejection basis</label>
<input name='rejection_basis'></div>
<div><label>Extension *</label>
<select name='extension_kind' required>
<option value=''>choose</option>
<option value='not_requested'>not requested</option>
<option value='granted'>granted</option>
<option value='refused'>refused</option>
</select></div>
<div><label>Extension detail *</label>
<input name='extension_detail' required></div>
<div><label>Extended until</label>
<input name='extended_until'></div>
<div><label>Security standing</label>
<select name='security_standing'>
<option value=''>choose</option>
<option value='security_extended'>security extended</option>
<option value='no_security_requested'>no security requested</option>
</select></div>
<div><label>Security extended until</label>
<input name='security_extended_until'></div>
<div><label>No-security basis</label>
<input name='no_security_basis'></div>"""


class BidValidityMixin(PageHost):
    def bid_validity_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_bid_validity(contract_id)
        totals = self.store.bid_validity_totals(contract_id)
        blocks = [self._bid_validity_block(row) for row in rows]
        body = f"""
<h1>Bid validity</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Bids remain valid until the date specified in the BDS
or any extended date amended under ITB 8, and a Bid that
is not valid until that date is rejected as nonresponsive
(ITB 18.1). In exceptional circumstances and before the
expiry, the Employer may request in writing an extension
of the validity; and if a Bid Security is required under
ITB 19 it is also extended for 28 days after the extended
validity date (recorded as written and not calculated).
The Bidder may refuse the request without forfeiting its
Bid Security, and the granting does not permit modifying
the Bid except under ITB 18.3 (ITB 18.2). Each record is
one Bidder's validity: the reference, the date, the Bidder
and the validity date are written as they are. The
standing and the extension are explicit with no default,
and cross fields are rejected.
Source: World Bank SPD Small Works ITB 18
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Valid</th>
<th>Nonresponsive</th><th>Not requested</th>
<th>Granted</th><th>Refused</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["valid"]}</td>
<td class='num'>{totals["nonresponsive"]}</td>
<td class='num'>{totals["not_requested"]}</td>
<td class='num'>{totals["granted"]}</td>
<td class='num'>{totals["refused"]}</td></tr></table></div>
{"".join(blocks) or "<p>no bid validity records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/bid-validity'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Recorded on *</label>
<input name='recorded_on' required></div>
{_entry_inputs()}
</div>
<button>Record bid validity</button></form></div>"""
        return page("Bid validity", body)

    def _bid_validity_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Recorded on: {esc(row["recorded_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(bid_validity_standing(row))}</strong></p>
<form method='post' action='/bid-validity/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct bid validity</button></form>
<form method='post' action='/bid-validity/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_bid_validity(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_bid_validity(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bid-validity")
        self.store.audit(contract_id, "bid_validity", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/bid-validity")

    def bid_validity_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_bid_validity(entry_id)
        if not row:
            return error_page(["bid validity entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_bid_validity(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_bid_validity_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown bid validity action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/bid-validity")
        self.store.audit(row["contract_id"], f"bid_validity_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/bid-validity")

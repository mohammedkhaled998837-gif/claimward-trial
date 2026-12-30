"""Notification of Intention to Award page (Section X)."""

from __future__ import annotations

from typing import Any

from ..store_award_notifications import award_notifications_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "transmitted_on",
    "recipient_bidder",
    "successful_bidder",
    "transmission_method",
    "recipient_standing",
    "unsuccessful_reason",
    "response_kind",
    "response_on",
    "response_detail",
    "no_response_basis",
)
_CORRECT_FIELDS = (
    "recipient_bidder",
    "successful_bidder",
    "transmission_method",
    "recipient_standing",
    "unsuccessful_reason",
    "response_kind",
    "response_on",
    "response_detail",
    "no_response_basis",
)


def _entry_inputs() -> str:
    return """
<div><label>Recipient Bidder *</label>
<input name='recipient_bidder' required></div>
<div><label>Successful Bidder *</label>
<input name='successful_bidder' required></div>
<div><label>Transmission method *</label>
<select name='transmission_method' required>
<option value=''>choose</option>
<option value='email'>email</option>
<option value='fax'>fax</option>
</select></div>
<div><label>Recipient standing *</label>
<select name='recipient_standing' required>
<option value=''>choose</option>
<option value='successful'>successful</option>
<option value='unsuccessful'>unsuccessful</option>
</select></div>
<div><label>Unsuccessful reason</label>
<input name='unsuccessful_reason'></div>
<div><label>Response *</label>
<select name='response_kind' required>
<option value=''>choose</option>
<option value='no_response'>no response</option>
<option value='debriefing_requested'>debriefing requested</option>
<option value='complaint_submitted'>procurement-related complaint</option>
</select></div>
<div><label>Response on</label>
<input name='response_on'></div>
<div><label>Response detail</label>
<input name='response_detail'></div>
<div><label>No-response basis</label>
<input name='no_response_basis'></div>"""


class AwardNotificationsMixin(PageHost):
    def award_notifications_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_award_notifications(contract_id)
        totals = self.store.award_notifications_totals(contract_id)
        blocks = [self._award_notifications_block(row) for row in rows]
        body = f"""
<h1>Notification of Intention to Award</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Notification of Intention to Award is sent to every bidder
that submitted a bid (unless it already received an exclusion
notice at an intermediate stage), and is transmitted to all
bidders at the same time by email or fax on a written date; its
transmission begins the Standstill Period. The notification names
the Successful Bidder and the reason or reasons why the
recipient's bid was unsuccessful. During the Standstill Period the
recipient may request a debriefing and/or submit a
procurement-related complaint challenging the award decision. Each
notification record is for one bidder: the reference, transmission
date, recipient and Successful Bidder are written as they are, and
no Standstill Period date or deadline is calculated or invented.
The transmission method, recipient standing and response are
explicit with no default: successful with no unsuccessful reason,
or unsuccessful with a written reason; and no response with its
basis and without a response date/detail, or a debriefing
request/complaint with its date and detail and without a
no-response basis, and cross-filled fields are rejected.
Source: World Bank SPD Small Works Section X Contract Forms,
Notification of Intention to Award
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Notification of Intention to Award is transmitted to
all Bidders simultaneously; its transmission begins the
Standstill Period, during which a debriefing may be
requested and/or a Procurement-related Complaint submitted.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Successful</th>
<th>Unsuccessful</th><th>Debriefing</th>
<th>Complaint</th><th>No response</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["successful"]}</td>
<td class='num'>{totals["unsuccessful"]}</td>
<td class='num'>{totals["debriefing_requested"]}</td>
<td class='num'>{totals["complaint_submitted"]}</td>
<td class='num'>{totals["no_response"]}</td></tr></table></div>
{"".join(blocks) or "<p>no award notification records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/award-notifications'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Transmitted on *</label>
<input name='transmitted_on' required></div>
{_entry_inputs()}
</div>
<button>Record award notification</button></form></div>"""
        return page("Notification of Intention to Award", body)

    def _award_notifications_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Transmitted on: {esc(row["transmitted_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(award_notifications_standing(row))}</strong></p>
<form method='post' action='/award-notifications/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct award notification</button></form>
<form method='post' action='/award-notifications/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_award_notifications(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_award_notifications(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/award-notifications")
        self.store.audit(contract_id, "award_notifications", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/award-notifications")

    def award_notifications_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_award_notifications(entry_id)
        if not row:
            return error_page(["award notification entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_award_notifications(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_award_notifications_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown award notification action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/award-notifications")
        self.store.audit(row["contract_id"], f"award_notifications_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/award-notifications")

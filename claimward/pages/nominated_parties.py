"""Nominated-party basis page (Appendix A footnote 2)."""

from __future__ import annotations

from typing import Any

from ..store_nominated_parties import nominated_party_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "recorded_on",
    "party",
    "party_kind",
    "basis",
    "included_in",
    "experience_details",
    "qualification_requirement",
    "appointment_details",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _entry_inputs() -> str:
    return """
<div><label>Recorded on *</label>
<input name='recorded_on' required></div>
<div><label>Party *</label>
<input name='party' required></div>
<div><label>Party kind *</label>
<select name='party_kind' required>
<option value=''>choose</option>
<option value='subcontractor'>sub-contractor</option>
<option value='consultant'>consultant</option>
<option value='manufacturer'>manufacturer</option>
<option value='supplier'>supplier</option>
<option value='service_provider'>service provider</option>
</select></div>
<div><label>Basis *</label>
<select name='basis' required>
<option value=''>choose</option>
<option value='bidder_included'>included by the bidder</option>
<option value='borrower_appointed'>appointed by the Borrower</option>
</select></div>
<div><label>Included in</label>
<select name='included_in'>
<option value=''>choose</option>
<option value='prequalification_application'>pre-qualification application</option>
<option value='bid'>bid</option>
</select></div>
<div><label>Specific and critical experience and know-how</label>
<input name='experience_details'></div>
<div><label>Qualification requirement</label>
<input name='qualification_requirement'></div>
<div><label>Appointment details</label>
<input name='appointment_details'></div>"""


class NominatedPartiesMixin(PageHost):
    def nominated_parties_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_nominated_parties(contract_id)
        totals = self.store.nominated_party_totals(contract_id)
        blocks = [self._nominated_party_block(row) for row in rows]
        body = f"""
<h1>Nominated party basis</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>A nominated sub-contractor, consultant, manufacturer or
supplier, or service provider (the names vary according to
the bidding document) is one which (a) has been included by
the bidder in its pre-qualification application or bid
because it brings specific and critical experience and
know-how that allow the bidder to meet the qualification
requirements for the particular bid, or (b) has been
appointed by the Borrower (Appendix A footnote 2). Each
record is one nominated party: the reference, date and party
are written as they are. Party kind and basis are explicit,
with no default, and the fields for the other basis are
rejected.
Source: World Bank SPD Small Works Appendix A footnote 2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Bidder-included</th>
<th>Borrower-appointed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["bidder_included"]}</td>
<td class='num'>{totals["borrower_appointed"]}</td></tr></table></div>
{"".join(blocks) or "<p>no nominated parties yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/nominated-parties'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
{_entry_inputs()}
</div>
<button>Record nominated party</button></form></div>"""
        return page("Nominated party basis", body)

    def _nominated_party_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Recorded on: {esc(row["recorded_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(nominated_party_standing(row))}</strong></p>
<form method='post' action='/nominated-parties/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct nominated party</button></form>
<form method='post' action='/nominated-parties/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_nominated_party(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_nominated_party(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/nominated-parties")
        self.store.audit(contract_id, "nominated_parties", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/nominated-parties")

    def nominated_parties_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_nominated_party(entry_id)
        if not row:
            return error_page(["nominated party entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_nominated_party(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_nominated_party_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown nominated party action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/nominated-parties")
        self.store.audit(row["contract_id"], f"nominated_parties_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/nominated-parties")

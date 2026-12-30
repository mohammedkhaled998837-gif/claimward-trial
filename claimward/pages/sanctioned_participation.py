"""Sanctioned-party participation page (Appendix A 2.2(d) fn 1)."""

from __future__ import annotations

from typing import Any

from ..store_sanctioned_participation import ENTRY_FIELDS, sanctioned_participation_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _check_inputs() -> str:
    return """
<div><label>Party name *</label>
<input name='party_name' required></div>
<div><label>Participation *</label>
<select name='participation' required>
<option value=''>choose</option>
<option value='prequalification'>applying for pre-qualification</option>
<option value='expression_of_interest'>expressing interest in a consultancy</option>
<option value='bidding_direct'>bidding directly</option>
<option value='bidding_nominated_subcontractor'>bidding as nominated sub-contractor</option>
<option value='bidding_nominated_consultant'>bidding as nominated consultant</option>
<option value='bidding_nominated_manufacturer'>bidding as nominated manufacturer</option>
<option value='bidding_nominated_supplier'>bidding as nominated supplier</option>
<option value='bidding_nominated_service_provider'>bidding as nominated service provider</option>
<option value='addendum_material_modification'>addendum/amendment introducing a material modification</option>
</select></div>
<div><label>Outcome *</label>
<select name='outcome' required>
<option value=''>choose</option>
<option value='barred'>barred</option>
<option value='cleared'>cleared</option>
</select></div>
<div><label>Bar details as typed</label>
<input name='bar_details'></div>
<div><label>Clearance basis as typed</label>
<input name='clearance_basis'></div>"""


class SanctionedParticipationMixin(PageHost):
    def sanctioned_participation_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sanctioned_participation(contract_id)
        totals = self.store.sanctioned_participation_totals(contract_id)
        blocks = [self._sanctioned_participation_block(row) for row in rows]
        body = f"""
<h1>Sanctioned-party participation</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>A sanctioned party's ineligibility to be awarded a contract
includes, without limitation, (i) applying for pre-qualification,
expressing interest in a consultancy, and bidding, either
directly or as a nominated sub-contractor, nominated consultant,
nominated manufacturer or supplier, or nominated service
provider, in respect of this contract, and (ii) entering into an
addendum or amendment introducing a material modification to any
existing contract (Appendix A 2.2(d) footnote 1). Each record is
one participation check: the reference, the date checked and the
party name as written. The participation and the outcome are
explicit with no default; a barred party is recorded with the
bar details and without a clearance basis, and a cleared party
with the clearance basis as written, named as such against the
clause, and without bar details.
Source: World Bank SPD Small Works Appendix A 2.2(d)
footnote 1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Barred</th>
<th>Cleared</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["barred"]}</td>
<td class='num'>{totals["cleared"]}</td></tr></table></div>
{"".join(blocks) or "<p>no participation checks yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/sanctioned-participation'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Checked on *</label>
<input name='checked_on' required></div>
{_check_inputs()}
</div>
<button>Record participation check</button></form></div>"""
        return page("Sanctioned-party participation", body)

    def _sanctioned_participation_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Checked on: {esc(row["checked_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(sanctioned_participation_standing(row))}</strong></p>
<form method='post' action='/sanctioned-participation/{row["id"]}/correct'>
<div class='grid'>
{_check_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct participation check</button></form>
<form method='post' action='/sanctioned-participation/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sanctioned_participation(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sanctioned_participation(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sanctioned-participation")
        self.store.audit(contract_id, "sanctioned_participation", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sanctioned-participation")

    def sanctioned_participation_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sanctioned_participation(entry_id)
        if not row:
            return error_page(["sanctioned participation entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_sanctioned_participation(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sanctioned_participation_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown sanctioned participation action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sanctioned-participation")
        self.store.audit(row["contract_id"], f"sanctioned_participation_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sanctioned-participation")

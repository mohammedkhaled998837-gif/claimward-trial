"""Insurance alterations register page (SPD GCC 13.3)."""

from __future__ import annotations

from typing import Any

from ..store_insurance_alterations import ENTRY_FIELDS, insurance_alteration_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_APPROVAL_FIELDS = ENTRY_FIELDS[4:]


def _approval_inputs() -> str:
    return """
<div><label>Approval state *</label>
<select name='approval_state' required>
<option value=''>choose</option>
<option value='approved'>approved by the Project Manager</option>
<option value='not_approved'>not approved</option>
<option value='not_yet'>not yet approved</option>
</select></div>
<div><label>Decision reference</label>
<input name='decision_reference'></div>
<div><label>Decision date</label>
<input name='decision_date' type='date'></div>"""


class InsuranceAlterationsMixin(PageHost):
    def insurance_alterations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_insurance_alterations(contract_id)
        totals = self.store.insurance_alteration_totals(contract_id)
        blocks = [self._insurance_alteration_block(row) for row in rows]
        body = f"""
<h1>Insurance alterations</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Alterations to the terms of any insurance shall not be made
without the approval of the Project Manager (GCC 13.3). Each
record is one proposed alteration: the policy reference, the
alteration and its date are written exactly as they are and
nothing is invented. The approval state is explicit with no
default: approved by the Project Manager, with the approval
reference and its date, which is not before the alteration
date, and named as the alteration may be made; or not approved
by the Project Manager, with the decision reference and its
date, and named as the alteration shall not be made; or not
yet approved, with no fields, and named as awaiting the Project
Manager's approval and the alteration shall not yet be made,
against the clause, and the clause states no period for
approval so no period is invented.
Source: World Bank SPD Small Works GCC 13.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Alterations to the terms of an insurance shall not be made
without the approval of the Project Manager, GCC 13.3.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Approved</th>
<th>Not approved</th><th>Not yet approved</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["approved"]}</td>
<td class='num'>{totals["not_approved"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no insurance alterations recorded yet.</p>"}
<div class='card'><h2>New alteration</h2>
<form method='post' action='/contracts/{contract_id}/insurance-alterations'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Policy reference *</label>
<input name='policy_reference' required></div>
<div><label>Alteration *</label><input name='alteration' required></div>
<div><label>Alteration date *</label>
<input name='alteration_date' type='date' required></div>
{_approval_inputs()}
</div>
<button>Record alteration</button></form></div>"""
        return page("Insurance alterations", body)

    def _insurance_alteration_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["policy_reference"])}</h2>
<p>Alteration: {esc(row["alteration"])} ({esc(row["alteration_date"])})<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(insurance_alteration_standing(row))}</strong></p>
<form method='post' action='/insurance-alterations/{row["id"]}/correct'>
<div class='grid'>
{_approval_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct approval state</button></form>
<form method='post' action='/insurance-alterations/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_insurance_alteration(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_insurance_alteration(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/insurance-alterations")
        self.store.audit(contract_id, "insurance_alterations", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/insurance-alterations")

    def insurance_alteration_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_insurance_alteration(entry_id)
        if not row:
            return error_page(["insurance alteration entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_APPROVAL_FIELDS, "reason")}
                self.store.correct_insurance_alteration(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_insurance_alteration_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown insurance alteration action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/insurance-alterations")
        self.store.audit(row["contract_id"], f"insurance_alterations_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/insurance-alterations")

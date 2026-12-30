"""Subcontracting & assignment approval page (SPD GCC 7.1-7.2)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_subcontract_approvals import APPROVERS, ENTRY_FIELDS, subcontract_approval_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

KIND_LABELS = {
    "subcontract": "subcontract (Project Manager approval)",
    "assignment": "assignment (Employer approval in writing)",
}
SOURCE = (
    "https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt"
)


class SubcontractApprovalsMixin(PageHost):
    def subcontract_approvals_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "subcontract-approvals")
        if error is not None:
            return error
        rows = self.store.list_subcontract_approvals(contract_id)
        totals = self.store.subcontract_approval_totals(contract_id)
        blocks = [self._approval_block(r, as_of) for r in rows]
        body = f"""
<h1>Subcontracting &amp; assignment approval</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor may subcontract work with the approval of the
Project Manager, but may not assign the Contract without the
approval of the Employer in writing; subcontracting does not
alter the Contractor's obligations, and Subcontractors must
perform in accordance with the Contract, including the
environmental and social requirements and GCC 28.1 (GCC 7.1).
A submission to add any Subcontractor not named in the Contract
for the Project Manager's approval must include that
Subcontractor's declaration on performance in sexual exploitation
and abuse and sexual harassment (SEA/SH) in accordance with
Annex C (GCC 7.2) — and approval of a Subcontractor who is not
named, without the declaration, is refused by name here. Source:
World Bank SPD Small Works GCC 7.1–7.2 (&lt;{SOURCE}&gt;).</p>
<div class='card'><h2>Totals (standing)</h2>
<table><tr><th>Standing</th><th>Subcontracts</th>
<th>Assignments</th><th>Approved</th><th>Rejected</th>
<th>Awaiting decision</th>
<th>Not named, no declaration</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["subcontracts"]}</td>
<td class='num'>{totals["assignments"]}</td>
<td class='num'>{totals["approved"]}</td>
<td class='num'>{totals["rejected"]}</td>
<td class='num'>{totals["awaiting_decision"]}</td>
<td class='num'>{totals["unnamed_without_declaration"]}</td></tr>
</table>
<form method='get' action='/contracts/{contract_id}/subcontract-approvals'>
<label>As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>Show</button></form></div>
{"".join(blocks) or "<p>no submissions recorded yet.</p>"}
<div class='card'><h2>New submission</h2>
<form method='post' action='/contracts/{contract_id}/subcontract-approvals'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='subcontract'>subcontract (Project Manager approval)</option>
<option value='assignment'>assignment (Employer approval in writing)</option>
</select></div>
<div><label>Party name *</label>
<input name='party_name' required></div>
<div><label>Named in the Contract *</label>
<select name='named_in_contract' required>
<option value=''>choose</option>
<option value='yes'>yes, named</option>
<option value='no'>no, not named</option>
</select></div>
<div><label>Submitted date *</label>
<input name='submitted_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Work scope *</label>
<textarea name='work_scope' rows='2' required></textarea>
<button>Record submission</button></form></div>"""
        return page("Subcontracting and assignment approval", body)

    def _approval_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = subcontract_approval_standing(r)
        approver = APPROVERS[r["kind"]]
        if r["declaration_date"]:
            declaration_text = f"SEA/SH Declaration: {esc(r['declaration_reference'])} | {esc(r['declaration_date'])}"
            declaration_form = f"""
<form method='post' action='/subcontract-approvals/{r["id"]}/withdraw-declaration'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw declaration</button></form>"""
        elif r["kind"] == "subcontract":
            declaration_text = "no SEA/SH declaration recorded"
            declaration_form = f"""
<form method='post' action='/subcontract-approvals/{r["id"]}/declaration'>
<div class='grid'>
<div><label>Declaration date *</label>
<input name='declaration_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Declaration reference *</label>
<input name='declaration_reference' required></div>
</div>
<button class='secondary'>Record declaration</button></form>"""
        else:
            declaration_text = "declaration is for Subcontractors only (GCC 7.2)"
            declaration_form = ""
        if r["decision"]:
            decision_text = (
                f"{esc(approver)} Decision: <strong>{esc(r['decision'])}</strong> | "
                f"{esc(r['decision_date'])} | {esc(r['decision_reference'])}"
            )
            decision_form = f"""
<form method='post' action='/subcontract-approvals/{r["id"]}/withdraw-decision'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw decision</button></form>"""
        else:
            decision_text = f"awaiting {esc(approver)} decision"
            if as_of is not None:
                waiting = (as_of - date.fromisoformat(r["submitted_date"])).days
                if waiting >= 0:
                    decision_text += f" — {waiting} days waiting as of {as_of.isoformat()}"
                else:
                    decision_text += f" — submitted after {as_of.isoformat()}, no waiting count"
            decision_form = f"""
<form method='post' action='/subcontract-approvals/{r["id"]}/decision'>
<div class='grid'>
<div><label>{esc(approver)} Decision *</label>
<select name='decision' required>
<option value=''>choose</option>
<option value='approve'>approve</option>
<option value='reject'>reject</option>
</select></div>
<div><label>Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Written reference *</label>
<input name='decision_reference' required></div>
</div>
<button class='secondary'>Record decision</button></form>"""
        action_name = "cancel" if r["status"] == "standing" else "restore"
        action_label = "Cancel submission" if action_name == "cancel" else "Restore submission"
        named_text = "named in the Contract" if r["named_in_contract"] else "not named in the Contract"
        return f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["party_name"])}</h2>
<p>{esc(KIND_LABELS.get(r["kind"], r["kind"]))} | {esc(named_text)}<br>
Submitted: {esc(r["submitted_date"])} |
Status: <strong>{esc(r["status"])}</strong><br>
Scope: {esc(r["work_scope"])}<br>
{declaration_text}<br>
{decision_text}<br>
Standing: <strong>{esc(standing)}</strong></p>
{declaration_form}
{decision_form}
<form method='post' action='/subcontract-approvals/{r["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_subcontract_approval(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_subcontract_approval(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/subcontract-approvals")
        self.store.audit(contract_id, "subcontract_approval", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/subcontract-approvals")

    def subcontract_approval_action(self, approval_id: int, form: Form, action: str) -> Response:
        row = self.store.get_subcontract_approval(approval_id)
        if not row:
            return error_page(["submission not found"], status=404)
        try:
            if action == "declaration":
                fields = {k: _first(form, k) for k in ("declaration_date", "declaration_reference")}
                self.store.record_subcontract_declaration(approval_id, fields)
            elif action == "withdraw-declaration":
                self.store.withdraw_subcontract_declaration(approval_id, _first(form, "reason"))
            elif action == "decision":
                fields = {k: _first(form, k) for k in ("decision", "decision_date", "decision_reference")}
                self.store.record_subcontract_decision(approval_id, fields)
            elif action == "withdraw-decision":
                self.store.withdraw_subcontract_decision(approval_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_subcontract_approval_status(approval_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown subcontract approval action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/subcontract-approvals")
        self.store.audit(row["contract_id"], f"subcontract_approval_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/subcontract-approvals")

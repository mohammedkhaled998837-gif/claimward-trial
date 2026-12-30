"""Bank inspection/audit page (Appendix A 2.2(e))."""

from __future__ import annotations

from typing import Any

from ..store_bank_audit import ENTRY_FIELDS, bank_audit_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[1:]


def _entry_inputs() -> str:
    return """
<div><label>Requested on *</label>
<input name='requested_on' required></div>
<div><label>Auditor appointed by the Bank *</label>
<input name='auditor' required></div>
<div><label>Subject party *</label>
<input name='subject_party' required></div>
<div><label>Material *</label>
<select name='material_kind' required>
<option value=''>choose</option>
<option value='accounts'>accounts</option>
<option value='records'>records</option>
<option value='other_documents'>other documents</option>
</select></div>
<div><label>Relation *</label>
<select name='relation' required>
<option value=''>choose</option>
<option value='procurement'>procurement process</option>
<option value='selection'>selection</option>
<option value='contract_execution'>contract execution</option>
</select></div>
<div><label>Access *</label>
<select name='access_status' required>
<option value=''>choose</option>
<option value='permitted'>permitted</option>
<option value='refused'>refused</option>
</select></div>
<div><label>Access details</label>
<input name='access_details'></div>
<div><label>Refusal reason</label>
<input name='refusal_reason'></div>"""


class BankAuditMixin(PageHost):
    def bank_audits_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_bank_audits(contract_id)
        totals = self.store.bank_audit_totals(contract_id)
        blocks = [self._bank_audit_block(row) for row in rows]
        body = f"""
<h1>Bank inspection/audit</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The contract requires permitting the Bank to inspect all
accounts, records and other documents relating to the
procurement process, selection or contract execution, and
have them audited by auditors appointed by the Bank
(Appendix A 2.2(e)). Each record is one inspection/audit
request: the reference, requested-on date, auditor and
subject party are written as they are. Material kind,
relation and access are explicit with no default: permitted
with the access details as typed, or refused with the refusal
reason as typed and named as such against the clause, and the
other status's fields are refused.
Source: World Bank SPD Small Works Appendix A 2.2(e)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Permitted</th>
<th>Refused</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["permitted"]}</td>
<td class='num'>{totals["refused"]}</td></tr></table></div>
{"".join(blocks) or "<p>No Bank inspection/audit records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/bank-audits'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
{_entry_inputs()}
</div>
<button>Record inspection/audit</button></form></div>"""
        return page("Bank inspection/audit", body)

    def _bank_audit_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Requested on: {esc(row["requested_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(bank_audit_standing(row))}</strong></p>
<form method='post' action='/bank-audits/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct access</button></form>
<form method='post' action='/bank-audits/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_bank_audit(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_bank_audit(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bank-audits")
        self.store.audit(contract_id, "bank_audit", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/bank-audits")

    def bank_audit_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_bank_audit(entry_id)
        if not row:
            return error_page(["Bank inspection/audit entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_bank_audit(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_bank_audit_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown Bank inspection/audit action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/bank-audits")
        self.store.audit(row["contract_id"], f"bank_audit_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/bank-audits")

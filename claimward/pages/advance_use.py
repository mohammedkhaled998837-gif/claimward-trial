"""Advance payment use page (SPD GCC 53.2)."""

from __future__ import annotations

from typing import Any

from ..store_advance_use import ENTRY_FIELDS, EVIDENCE, PURPOSES, SPECIFIC, use_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class AdvanceUseMixin(PageHost):
    def advance_use_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_advance_use(contract_id)
        totals = self.store.advance_use_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{amounts['total']}</td>"
            f"<td class='num'>{amounts['demonstrated']}</td>"
            f"<td class='num'>{amounts['not_demonstrated']}</td>"
            f"<td class='num'>{amounts['not_permitted']}</td></tr>"
            for currency, amounts in sorted(totals["by_currency"].items())
        )
        blocks = [self._advance_use_block(row) for row in rows]
        body = f"""
<h1>Advance payment use</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The advance payment is to be used only to pay for Equipment,
Plant, Materials, and mobilization expenses required specifically
for execution of the Contract, and the Contractor shall demonstrate
that use by supplying copies of invoices or other documents to the
Project Manager (GCC 53.2). The purpose, whether it is required
specifically for the Contract, and the evidence supplied are chosen
explicitly with no default; a use outside the list or not required
specifically is named not permitted, and a permitted use with no
evidence yet is named not yet demonstrated.
Source: World Bank SPD Small Works GCC 53.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<p>Standing: <strong>{totals["standing"]}</strong> |
Demonstrated: <strong>{totals["demonstrated"]}</strong> |
Not yet demonstrated:
<strong>{totals["not_demonstrated"]}</strong> |
Not permitted: <strong>{totals["not_permitted"]}</strong></p>
<table><tr><th>Currency</th><th>Total</th>
<th>Demonstrated</th><th>Not yet demonstrated</th>
<th>Not permitted (GCC 53.2)</th></tr>
{currency_rows}</table>
<p>currencies are never mixed.</p></div>
{"".join(blocks) or "<p>no advance payment use recorded yet.</p>"}
<div class='card'><h2>New use</h2>
<form method='post' action='/contracts/{contract_id}/advance-use'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Use date *</label>
<input name='use_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Purpose *</label>
<select name='purpose' required>
<option value=''>choose</option>
<option value='equipment'>Equipment (53.2)</option>
<option value='plant'>Plant (53.2)</option>
<option value='materials'>Materials (53.2)</option>
<option value='mobilization'>Mobilization expenses (53.2)</option>
<option value='other'>Other use</option>
</select></div>
<div><label>Other use name</label>
<input name='purpose_other_name'></div>
<div><label>Required specifically? *</label>
<select name='specifically_required' required>
<option value=''>choose</option>
<option value='specifically_required'>Required specifically (53.2)</option>
<option value='not_specifically_required'>Not specifically required</option>
</select></div>
<div><label>Amount *</label><input name='amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Evidence supplied *</label>
<select name='evidence' required>
<option value=''>choose</option>
<option value='invoice_copy'>Copy of invoice (53.2)</option>
<option value='other_document'>Other document (53.2)</option>
<option value='none_yet'>None yet</option>
</select></div>
<div><label>Other document name</label>
<input name='evidence_other_name'></div>
<div><label>Evidence reference</label>
<input name='evidence_reference'></div>
<div><label>Supplied date</label>
<input name='supplied_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
</div>
<label>Description *</label>
<textarea name='description' rows='2' required></textarea>
<button>Record</button></form></div>"""
        return page("Advance payment use", body)

    def _advance_use_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>Use {esc(row["reference"])}</h2>
<p>Purpose: <strong>{esc(PURPOSES[row["purpose"]])}</strong>
{esc(row["purpose_other_name"])}<br>
{esc(SPECIFIC[row["specifically_required"]])}<br>
Date: {esc(row["use_date"])} |
Amount: <strong>{esc(row["amount"])} {esc(row["currency"])}</strong> |
Status: <strong>{esc(row["status"])}</strong><br>
Evidence: {esc(EVIDENCE[row["evidence"]])}
{esc(row["evidence_other_name"])} {esc(row["evidence_reference"])}
{esc(row["supplied_date"] or "")}<br>
{esc(use_standing(row))}<br>
Description: {esc(row["description"])}</p>
<form method='post' action='/advance-use/{row["id"]}/correct'>
<div class='grid'>
<div><label>Amount *</label>
<input name='amount' value='{esc(row["amount"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct amount</button></form>
<form method='post' action='/advance-use/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_advance_use(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_advance_use(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/advance-use")
        self.store.audit(contract_id, "advance_use", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/advance-use")

    def advance_use_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_advance_use(entry_id)
        if not row:
            return error_page(["advance use entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("amount", "reason")}
                self.store.correct_advance_use(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_advance_use_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown advance use action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/advance-use")
        self.store.audit(row["contract_id"], f"advance_use_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/advance-use")

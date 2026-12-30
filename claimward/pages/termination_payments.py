"""Termination payment certificates page (SPD GCC 62.1-62.2)."""

from __future__ import annotations

from typing import Any

from ..store_termination_payments import BASES, ENTRY_FIELDS, certificate_result
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class TerminationPaymentsMixin(PageHost):
    def termination_payments_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_termination_payments(contract_id)
        totals = self.store.termination_payment_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{bucket['due_contractor']}</td>"
            f"<td class='num'>{bucket['debt_employer']}</td>"
            f"<td class='num'>{bucket['excess_advance']}</td></tr>"
            for currency, bucket in sorted(totals["by_currency"].items())
        )
        blocks = [self._termination_payment_block(row) for row in rows]
        body = f"""
<h1>Payment upon termination</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If the Contract is terminated for a fundamental breach by
the Contractor, the Project Manager issues a certificate for
the value of the work done and the Materials ordered, less the
advance payments received up to the date of the certificate
and less the percentage specified in the Particular Conditions
of the value of the work not completed; additional delay
damages do not apply, and if what is due to the Employer
exceeds what is due to the Contractor, the difference is a
debt owed by the Contractor to the Employer (GCC 62.1). If
the termination is for the Employer's convenience or for a
fundamental breach by the Employer, the certificate covers
the work and Materials, the reasonable cost of removing
Equipment, repatriating the personnel employed solely on the
Works, and protecting and securing the Works, less the
advance payments (GCC 62.2). The basis is chosen explicitly
and the Particular Conditions percentage is written from the
Particular Conditions themselves; there is no default
percentage. Source: World Bank SPD Small Works GCC
62.1–62.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Contractor fundamental breach: work done and Materials
ordered less advance payments received and less the PCC
percentage of the work not completed; additional Liquidated
Damages do not apply; any excess due to the Employer is a
debt payable to the Employer, GCC 62.1. Employer convenience
or fundamental breach: work, Materials, removal of
Equipment, repatriation of personnel employed solely on the
Works, and protecting and securing the Works, less advance
payments, GCC 62.2.)</p>
<div class='card'><h2>Totals</h2>
<p>Standing: <strong>{totals["standing"]}</strong> |
Contractor breach:
<strong>{totals["per_basis"]["contractor_fundamental_breach"]}</strong> |
Convenience:
<strong>{totals["per_basis"]["employer_convenience"]}</strong> |
Employer breach:
<strong>{totals["per_basis"]["employer_fundamental_breach"]}</strong></p>
<table><tr><th>Currency</th>
<th>Due to Contractor</th>
<th>Debt to Employer (62.1)</th>
<th>Excess advance (62.2)</th></tr>
{currency_rows}</table>
<p>currencies are never mixed.</p></div>
{"".join(blocks) or "<p>no termination payment certificates recorded yet.</p>"}
<div class='card'><h2>New certificate</h2>
<form method='post' action='/contracts/{contract_id}/termination-payments'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Basis *</label>
<select name='basis' required>
<option value=''>choose</option>
<option value='contractor_fundamental_breach'>Contractor fundamental breach (62.1)</option>
<option value='employer_convenience'>Employer convenience (62.2)</option>
<option value='employer_fundamental_breach'>Employer fundamental breach (62.2)</option>
</select></div>
<div><label>Termination date *</label>
<input name='termination_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Certificate date *</label>
<input name='certificate_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Work done *</label><input name='work_done' required></div>
<div><label>Materials ordered *</label><input name='materials_ordered' required></div>
<div><label>Advance payments received *</label><input name='advance_received' required></div>
<div><label>Work not completed (62.1)</label><input name='work_not_completed'></div>
<div><label>PCC percentage (62.1)</label><input name='pcc_percent'></div>
<div><label>Removal of Equipment (62.2)</label><input name='removal_cost'></div>
<div><label>Repatriation (62.2)</label><input name='repatriation_cost'></div>
<div><label>Protecting &amp; securing (62.2)</label><input name='protection_cost'></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Payment upon termination", body)

    def _termination_payment_block(self, row: dict[str, Any]) -> str:
        net, meaning = certificate_result(row)
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel certificate" if action_name == "cancel" else "Restore certificate"
        return f"""
<div class='card'><h2>Certificate {esc(row["reference"])}</h2>
<p>Basis: <strong>{esc(BASES[row["basis"]])}</strong><br>
Termination: {esc(row["termination_date"])} |
Certificate: {esc(row["certificate_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Work done: {esc(row["work_done"])} {esc(row["currency"])} |
Materials: {esc(row["materials_ordered"])} |
Advance: {esc(row["advance_received"])}<br>
Net: <strong>{net} {esc(row["currency"])}</strong> —
{esc(meaning)}<br>
Description: {esc(row["description"])}</p>
<form method='post' action='/termination-payments/{row["id"]}/correct'>
<div class='grid'>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct description</button></form>
<form method='post' action='/termination-payments/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_termination_payment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_termination_payment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/termination-payments")
        self.store.audit(contract_id, "termination_payment", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/termination-payments")

    def termination_payment_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_termination_payment(entry_id)
        if not row:
            return error_page(["termination payment entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_termination_payment(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_termination_payment_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown termination payment action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/termination-payments")
        self.store.audit(row["contract_id"], f"termination_payment_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/termination-payments")

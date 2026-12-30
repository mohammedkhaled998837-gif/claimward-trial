"""Liquidated damages overpayment register page (SPD GCC 51.2)."""

from __future__ import annotations

from typing import Any

from ..store_ld_overpayments import ENTRY_FIELDS, ld_overpayment_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECTION_FIELDS = ENTRY_FIELDS[6:]


def _correction_inputs() -> str:
    return """
<div><label>Correction state *</label>
<select name='correction_state' required>
<option value=''>choose</option>
<option value='corrected'>corrected in next certificate</option>
<option value='not_yet'>not yet corrected</option>
</select></div>
<div><label>Certificate reference</label>
<input name='certificate_reference'></div>
<div><label>Repayment date</label>
<input name='repayment_date' type='date'></div>
<div><label>Interest rate % per year (GCC 45.1, as typed)</label>
<input name='interest_rate_percent'></div>
<div><label>Day basis *</label>
<select name='day_basis'>
<option value=''>choose</option>
<option value='365'>365</option>
<option value='360'>360</option>
</select></div>"""


class LdOverpaymentsMixin(PageHost):
    def ld_overpayments_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_ld_overpayments(contract_id)
        totals = self.store.ld_overpayment_totals(contract_id)
        blocks = [self._ld_overpayment_block(row) for row in rows]
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td>"
            f"<td class='num'>{bucket['overpayment']}</td>"
            f"<td class='num'>{bucket['interest']}</td>"
            f"<td class='num'>{bucket['corrected_due']}</td></tr>"
            for currency, bucket in sorted(totals["currencies"].items())
        )
        body = f"""
<h1>Liquidated damages overpayments</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If the Intended Completion Date is extended after liquidated
damages have been paid, the Project Manager corrects any
overpayment by adjusting the next payment certificate, and the
contractor receives interest on the overpaid amount from the
payment date to the repayment date at the rates in clause 45.1.
Each record is one overpayment: the extension reference and date,
the damages paid date, the amount and the currency are written as
they are and nothing is invented. The correction state is explicit
with no default: corrected, with the certificate reference,
repayment date and interest rate as typed (zero is written as
zero) and the day basis explicitly chosen as 365 or 360, and
interest = amount × rate/100 × days from payment to repayment /
basis, Decimal, rounded half up to two places; or not yet
corrected, with no fields, and it is named as awaiting correction
in the next payment certificate with interest against the clause.
Totals are per currency separately and currencies are not mixed.
Source: World Bank SPD Small Works GCC 51.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Extension after liquidated damages paid: overpayment corrected
in the next certificate, interest from payment to repayment at
GCC 45.1 rates, GCC 51.2.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Corrected</th>
<th>Not yet corrected</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["corrected"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table>
<table><tr><th>Currency</th><th>Overpayment</th>
<th>Interest</th><th>Corrected due</th></tr>
{currency_rows}</table></div>
{"".join(blocks) or "<p>no liquidated damages overpayments recorded yet.</p>"}
<div class='card'><h2>New overpayment</h2>
<form method='post' action='/contracts/{contract_id}/ld-overpayments'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Extension reference *</label>
<input name='extension_reference' required></div>
<div><label>Damages paid date *</label>
<input name='damages_paid_date' type='date' required></div>
<div><label>Extension date *</label>
<input name='extension_date' type='date' required></div>
<div><label>Overpayment amount *</label>
<input name='amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
{_correction_inputs()}
</div>
<button>Record overpayment</button></form></div>"""
        return page("Liquidated damages overpayments", body)

    def _ld_overpayment_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["extension_reference"])}</h2>
<p>Overpayment: {esc(row["amount"])} {esc(row["currency"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(ld_overpayment_standing(row))}</strong></p>
<form method='post' action='/ld-overpayments/{row["id"]}/correct'>
<div class='grid'>
{_correction_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct correction state</button></form>
<form method='post' action='/ld-overpayments/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_ld_overpayment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_ld_overpayment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/ld-overpayments")
        self.store.audit(contract_id, "ld_overpayments", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/ld-overpayments")

    def ld_overpayment_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_ld_overpayment(entry_id)
        if not row:
            return error_page(["liquidated damages overpayment entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECTION_FIELDS, "reason")}
                self.store.correct_ld_overpayment(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_ld_overpayment_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown liquidated damages overpayment action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/ld-overpayments")
        self.store.audit(row["contract_id"], f"ld_overpayments_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/ld-overpayments")

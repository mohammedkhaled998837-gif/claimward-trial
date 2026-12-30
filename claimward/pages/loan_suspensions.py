"""Loan/credit suspension register page (SPD GCC 65.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_loan_suspensions import ENTRY_FIELDS, FACILITY_KINDS, loan_suspension_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class LoanSuspensionsMixin(PageHost):
    def loan_suspensions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "loan-suspensions", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_loan_suspensions(contract_id)
        totals = self.store.loan_suspension_totals(contract_id)
        if as_of is None:
            as_of_note = (
                "<p>(Choose an as_of date "
                "to judge an overdue Employer notification; without one "
                "the 7-day deadline is named with no judgement.)</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        blocks = [self._loan_suspension_block(row, as_of) for row in rows]
        body = f"""
<h1>Suspension of Bank Loan or Credit</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If the Bank suspends the Loan or Credit granted to the
Employer, from which part of the payments to the Contractor is
paid: (a) the Employer must notify the Contractor of the
suspension within 7 days of receiving the Bank's suspension
notice; (b) if the Contractor has not received what is due
within the 28 days for payment in GCC 45.1, the Contractor may
immediately issue a 14-day termination notice (GCC 65.1). Record
each suspension here: loan or credit explicitly chosen, the Bank
notice reference and the date the Employer received it, and the
notification deadline (receipt + 7 days) is calculated, not
typed; the Employer notification, the sums due and the
termination notice are recorded when they happen, and a
termination notice is refused naming GCC 65.1(b) if the sums are
not recorded or were received or the date is not after the
28-day deadline.
Source: World Bank SPD Small Works GCC 65.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If the Bank suspends the Loan or Credit to the Employer from
which part of the payments to the Contractor are being made:
(a) the Employer must notify the Contractor within 7 days of
receiving the Bank's suspension notice; (b) if the Contractor
has not received sums due within the 28 days for payment in
GCC 45.1, the Contractor may immediately issue a 14-day
termination notice.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/loan-suspensions'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Notified</th>
<th>On time</th><th>Late</th>
<th>Notices</th><th>Unpaid</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["notified"]}</td>
<td class='num'>{totals["on_time"]}</td>
<td class='num'>{totals["late"]}</td>
<td class='num'>{totals["notices"]}</td>
<td class='num'>{totals["unpaid"]}</td></tr></table></div>
{"".join(blocks) or "<p>no suspensions recorded yet.</p>"}
<div class='card'><h2>New suspension</h2>
<form method='post' action='/contracts/{contract_id}/loan-suspensions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Facility *</label>
<select name='facility_kind' required>
<option value=''>choose</option>
<option value='loan'>Loan</option>
<option value='credit'>Credit</option>
</select></div>
<div><label>Bank notice reference *</label>
<input name='bank_notice_reference' required></div>
<div><label>Employer received *</label>
<input name='employer_received_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Suspension of Bank Loan or Credit", body)

    def _loan_suspension_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = loan_suspension_standing(row, as_of)
        forms = []
        if row["notified_date"]:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/withdraw-notification'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw notification</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/notify'>
<label>Notified *</label>
<input name='notified_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record employer notification</button></form>""")
        if row["sums_amount"]:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/withdraw-sums'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw sums</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/record-sums'>
<div class='grid'>
<div><label>Payment period start *</label>
<input name='payment_period_start' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Amount due *</label><input name='amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Received *</label>
<select name='received' required>
<option value=''>choose</option>
<option value='yes'>received</option>
<option value='no'>not received</option>
</select></div>
<div><label>Received date</label>
<input name='received_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
</div>
<button class='secondary'>Record sums due</button></form>""")
        if row["notice_date"]:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/withdraw-notice'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw termination notice</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/termination-notice'>
<label>Notice date *</label>
<input name='notice_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record 14-day termination notice</button></form>""")
        forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/correct'>
<div class='grid'>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct description</button></form>""")
        return f"""
<div class='card'><h2>Suspension {esc(row["reference"])}</h2>
<p>{esc(FACILITY_KINDS[row["facility_kind"]])} | Bank notice:
{esc(row["bank_notice_reference"])}<br>
Employer received: {esc(row["employer_received_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("loan-suspensions", row, forms, "Cancel entry", "Restore entry")}"""

    def create_loan_suspension(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_loan_suspension(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/loan-suspensions")
        self.store.audit(contract_id, "loan_suspension", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/loan-suspensions")

    def loan_suspension_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_loan_suspension(entry_id)
        if not row:
            return error_page(["loan suspension entry not found"], status=404)
        try:
            if action == "notify":
                self.store.notify_loan_suspension(entry_id, {"notified_date": _first(form, "notified_date")})
            elif action == "record-sums":
                fields = {
                    k: _first(form, k)
                    for k in ("payment_period_start", "amount", "currency", "received", "received_date")
                }
                self.store.record_loan_suspension_sums(entry_id, fields)
            elif action == "termination-notice":
                self.store.termination_notice_loan_suspension(entry_id, {"notice_date": _first(form, "notice_date")})
            elif action in ("withdraw-notification", "withdraw-sums", "withdraw-notice"):
                fact = action.removeprefix("withdraw-")
                self.store.withdraw_loan_suspension_fact(entry_id, fact, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_loan_suspension(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_loan_suspension_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown loan suspension action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/loan-suspensions")
        self.store.audit(row["contract_id"], f"loan_suspension_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/loan-suspensions")

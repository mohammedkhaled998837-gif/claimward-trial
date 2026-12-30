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
                "<p>اختار تاريخ عرض as_of عشان تأخير إخطار المالك يتحكم "
                "عليه؛ من غيره الميعاد بيظهر بس. (Choose an as_of date "
                "to judge an overdue Employer notification; without one "
                "the 7-day deadline is named with no judgement.)</p>"
            )
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
        blocks = [self._loan_suspension_block(row, as_of) for row in rows]
        body = f"""
<h1>تعليق قرض/ائتمان البنك — Suspension of Bank Loan or Credit</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو البنك علّق القرض أو الائتمان الممنوح للمالك، اللي جزء من
الدفعات للمقاول بيتدفع منه: (أ) المالك ملزم يخطّر المقاول
بالتعليق خلال 7 أيام من استلامه إخطار تعليق البنك؛ (ب) لو
المقاول ما قبضش المستحق له خلال 28 يوم الدفع في GCC 45.1،
يقدر يصدر فورًا إخطار إنهاء بـ14 يوم (GCC 65.1). سجّل هنا كل
تعليق: قرض ولا ائتمان مختار صراحة ومرجع إخطار البنك وتاريخ
استلام المالك له، وميعاد الإخطار (الاستلام + 7 أيام) بيتحسب
مش بيتكتب؛ وإخطار المالك والمبالغ المستحقة وإخطار الإنهاء
بيتسجلوا لما يحصلوا، وإخطار الإنهاء بيترفض مسمّيًا GCC 65.1(b)
لو المبالغ مش متسجلة أو اتقبضت أو التاريخ مش بعد ميعاد الـ28
يوم.
المصدر: World Bank SPD Small Works GCC 65.1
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
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتخطّرت Notified</th>
<th>في الميعاد On time</th><th>متأخرة Late</th>
<th>إخطارات إنهاء Notices</th><th>مستحق مش مقبوض Unpaid</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["notified"]}</td>
<td class='num'>{totals["on_time"]}</td>
<td class='num'>{totals["late"]}</td>
<td class='num'>{totals["notices"]}</td>
<td class='num'>{totals["unpaid"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش تعليقات مسجلة — no suspensions recorded yet.</p>"}
<div class='card'><h2>تعليق جديد — New suspension</h2>
<form method='post' action='/contracts/{contract_id}/loan-suspensions'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>قرض ولا ائتمان Facility *</label>
<select name='facility_kind' required>
<option value=''>اختر — choose</option>
<option value='loan'>قرض — Loan</option>
<option value='credit'>ائتمان — Credit</option>
</select></div>
<div><label>مرجع إخطار البنك Bank notice reference *</label>
<input name='bank_notice_reference' required></div>
<div><label>المالك استلمه Employer received *</label>
<input name='employer_received_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل — Record</button></form></div>"""
        return page("تعليق قرض/ائتمان البنك", body)

    def _loan_suspension_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = loan_suspension_standing(row, as_of)
        forms = []
        if row["notified_date"]:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/withdraw-notification'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب الإخطار بسبب — Withdraw notification</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/notify'>
<label>المالك خطّر المقاول Notified *</label>
<input name='notified_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل إخطار المالك — Record employer notification</button></form>""")
        if row["sums_amount"]:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/withdraw-sums'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب المبالغ بسبب — Withdraw sums</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/record-sums'>
<div class='grid'>
<div><label>بداية مدة الدفع Payment period start *</label>
<input name='payment_period_start' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>المبلغ المستحق Amount due *</label><input name='amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>اتقبضت؟ Received *</label>
<select name='received' required>
<option value=''>اختر — choose</option>
<option value='yes'>اتقبضت — received</option>
<option value='no'>ما اتقبضتش — not received</option>
</select></div>
<div><label>تاريخ القبض Received date</label>
<input name='received_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
</div>
<button class='secondary'>سجل المبالغ المستحقة — Record sums due</button></form>""")
        if row["notice_date"]:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/withdraw-notice'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب إخطار الإنهاء بسبب — Withdraw termination notice</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/termination-notice'>
<label>تاريخ إخطار الإنهاء Notice date *</label>
<input name='notice_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل إخطار إنهاء 14 يوم — Record 14-day termination notice</button></form>""")
        forms.append(f"""
<form method='post' action='/loan-suspensions/{row["id"]}/correct'>
<div class='grid'>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الوصف — Correct description</button></form>""")
        return f"""
<div class='card'><h2>تعليق Suspension {esc(row["reference"])}</h2>
<p>{esc(FACILITY_KINDS[row["facility_kind"]])} | إخطار البنك Bank notice:
{esc(row["bank_notice_reference"])}<br>
المالك استلمه Employer received: {esc(row["employer_received_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوصف Description: {esc(row["description"])}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("loan-suspensions", row, forms, "الغِ السجل بسبب — Cancel entry", "استرجع السجل بسبب — Restore entry")}"""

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

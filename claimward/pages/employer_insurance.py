"""Employer-effected insurance page (SPD GCC 13.2)."""

from __future__ import annotations

from typing import Any

from ..store_employer_insurance import (
    ENTRY_FIELDS,
    MISSING_KINDS,
    RECOVERY_STATES,
    employer_insurance_standing,
)
from ..store_insurance import EVENTS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _recovery_inputs() -> str:
    return f"""
<div><label>حالة الاسترداد Recovery state *</label>
<select name='recovery_state' required>
<option value=''>اختر — choose</option>{_options(RECOVERY_STATES)}
</select></div>
<div><label>مرجع الاسترداد Recovery reference</label>
<input name='recovery_reference'></div>
<div><label>تاريخ الاسترداد Recovery date</label>
<input name='recovery_date' placeholder='YYYY-MM-DD'></div>"""


def _money(bucket: dict[str, Any]) -> str:
    if not bucket:
        return "—"
    return ", ".join(f"{esc(format(amount, 'f'))} {esc(currency)}" for currency, amount in sorted(bucket.items()))


class EmployerInsuranceMixin(PageHost):
    def employer_insurance_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_employer_insurance(contract_id)
        totals = self.store.employer_insurance_totals(contract_id)
        blocks = [self._employer_insurance_block(row) for row in rows]
        body = f"""
<h1>تأمين صاحب العمل واسترداد القسط — Employer-effected insurance</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو المقاول ما سلّمش أي بوليصة أو شهادة مطلوبة، صاحب العمل
يقدر يعمل التأمين اللي كان على المقاول ويسترد الأقساط اللي
دفعها من دفعات مستحقة للمقاول، ولو مفيش دفعة مستحقة يبقى
القسط دين مستحق (GCC 13.2). اللي ناقص وحالة الاسترداد
بيتختاروا صراحة ومفيش حاجة بتتخمّن، والفلوس لكل عملة لوحدها.
المصدر: World Bank SPD Small Works GCC 13.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If the Contractor does not provide any of the policies and
certificates required, the Employer may effect the insurance
and recover the premiums paid from payments otherwise due, or
if no payment is due the premiums shall be a debt due.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>بوليصة Policy</th>
<th>شهادة Certificate</th><th>الاتنين Both</th>
<th>من دفعات مستحقة From payments due</th>
<th>دين مستحق Debt due</th><th>اتسترد Recovered</th>
<th>لسه بره Outstanding</th><th>اتسترد فلوس Recovered money</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["policy"]}</td>
<td class='num'>{totals["certificate"]}</td>
<td class='num'>{totals["both"]}</td>
<td class='num'>{totals["from_payments_due"]}</td>
<td class='num'>{totals["debt_due"]}</td>
<td class='num'>{totals["recovered"]}</td>
<td class='num'>{_money(totals["outstanding"])}</td>
<td class='num'>{_money(totals["recovered_money"])}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات — no employer-effected insurance yet.</p>"}
<div class='card'><h2>سجل جديد — New employer-effected insurance</h2>
<form method='post' action='/contracts/{contract_id}/employer-insurance'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>اللي ما اتسلمش Not provided *</label>
<select name='missing_kind' required>
<option value=''>اختر — choose</option>{_options(MISSING_KINDS)}
</select></div>
<div><label>الحدث المؤمّن Insured event *</label>
<select name='event_kind' required>
<option value=''>اختر — choose</option>{_options(EVENTS)}
</select></div>
<div><label>حدث آخر مسمى Other named event</label>
<input name='other_event'></div>
<div><label>الوصف Description *</label><input name='description' required></div>
<div><label>شركة التأمين Insurer *</label><input name='insurer' required></div>
<div><label>مرجع البوليصة Policy reference *</label>
<input name='policy_reference' required></div>
<div><label>تاريخ عمل التأمين Effected date *</label>
<input name='effected_date' placeholder='YYYY-MM-DD' required></div>
<div><label>القسط Premium *</label><input name='premium' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>تاريخ دفع القسط Premium paid date *</label>
<input name='premium_paid_date' placeholder='YYYY-MM-DD' required></div>
{_recovery_inputs()}
</div>
<button>سجل — Record employer-effected insurance</button></form></div>"""
        return page("تأمين صاحب العمل واسترداد القسط", body)

    def _employer_insurance_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        event = EVENTS[row["event_kind"]]
        if row["other_event"]:
            event = f"{event}: {row['other_event']}"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["description"])}</h2>
<p>{esc(MISSING_KINDS[row["missing_kind"]])} | {esc(event)}<br>
{esc(row["insurer"])} {esc(row["policy_reference"])}
effected {esc(row["effected_date"])} | premium
{esc(row["premium"])} {esc(row["currency"])} paid
{esc(row["premium_paid_date"])}<br>
الاسترداد Recovery: {esc(RECOVERY_STATES[row["recovery_state"]])}
{esc(row["recovery_reference"])} {esc(row["recovery_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(employer_insurance_standing(row))}</strong></p>
<form method='post' action='/employer-insurance/{row["id"]}/correct'>
<div class='grid'>
{_recovery_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الاسترداد — Correct recovery</button></form>
<form method='post' action='/employer-insurance/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_employer_insurance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_employer_insurance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/employer-insurance")
        self.store.audit(contract_id, "employer_insurance", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/employer-insurance")

    def employer_insurance_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_employer_insurance(entry_id)
        if not row:
            return error_page(["employer insurance entry not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "recovery_state",
                        "recovery_reference",
                        "recovery_date",
                        "reason",
                    )
                }
                self.store.correct_employer_insurance(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_employer_insurance_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown employer insurance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/employer-insurance")
        self.store.audit(row["contract_id"], f"employer_insurance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/employer-insurance")

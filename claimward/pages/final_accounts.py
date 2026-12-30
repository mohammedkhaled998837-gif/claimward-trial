"""Final account submissions register page (SPD GCC 59.1)."""

from __future__ import annotations

from typing import Any

from ..store_final_accounts import RESPONSE_STATES, final_account_standing, response_deadline
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "submitted_date",
    "dlp_end_date",
    "claimed_amount",
    "currency",
    "response_state",
    "response_date",
    "dlc_reference",
    "final_amount",
    "schedule_reference",
    "schedule_scope",
    "resubmitted_date",
    "payment_certificate_reference",
)

_CORRECT_FIELDS = _FIELDS[5:] + ("reason",)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _response_inputs() -> str:
    return f"""
<div><label>حالة الرد Response state *</label>
<select name='response_state' required>
<option value=''>اختر — choose</option>{_options(RESPONSE_STATES)}
</select></div>
<div><label>تاريخ الرد Response date</label>
<input name='response_date' type='date'></div>
<div><label>مرجع شهادة فترة العيوب Defects Liability Certificate reference</label>
<input name='dlc_reference'></div>
<div><label>المبلغ النهائي Final amount</label>
<input name='final_amount'></div>
<div><label>مرجع جدول التصحيحات Schedule reference</label>
<input name='schedule_reference'></div>
<div><label>نطاق التصحيحات أو الإضافات Schedule scope</label>
<input name='schedule_scope'></div>
<div><label>تاريخ إعادة التقديم Resubmitted date</label>
<input name='resubmitted_date' type='date'></div>
<div><label>مرجع شهادة الدفع Payment certificate reference</label>
<input name='payment_certificate_reference'></div>"""


class FinalAccountsMixin(PageHost):
    def final_accounts_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_final_accounts(contract_id)
        totals = self.store.final_account_totals(contract_id)
        blocks = [self._account_block(row) for row in rows]
        claimed = "; ".join(
            f"{esc(currency)} {esc(str(amount))}" for currency, amount in sorted(totals["claimed_by_currency"].items())
        )
        final = "; ".join(
            f"{esc(currency)} {esc(str(amount))}" for currency, amount in sorted(totals["final_by_currency"].items())
        )
        body = f"""
<h1>الحساب الختامي — Final account submissions</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بيقدم لمدير المشروع حساب مفصّل بإجمالي المبلغ اللي
شايفه مستحق تحت العقد قبل نهاية فترة ضمان العيوب. ومدير
المشروع بيصدر شهادة فترة العيوب ويعتمد أي دفع نهائي مستحق
خلال 56 يوم من استلام حساب المقاول لو الحساب صح وكامل؛ ولو
مش كده بيصدر خلال 56 يوم جدول بيحدد نطاق التصحيحات أو
الإضافات اللازمة. ولو الحساب الختامي لسه مش مرضي بعد إعادة
تقديمه، مدير المشروع بيقرر المبلغ المستحق ويصدر شهادة دفع
(GCC 59.1). حالة الرد بتتختار صراحة من غير افتراضي،
والتقديم بعد نهاية الفترة والرد بعد مهلة الـ56 يوم بيتمسّوا
ضد البند بالأيام بالظبط.
المصدر: World Bank SPD Small Works GCC 59.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor supplies a detailed account of the total
amount he considers payable before the end of the Defects
Liability Period; the Project Manager issues a Defects
Liability Certificate and certifies any final payment due
within 56 days if the account is correct and complete, or
issues within 56 days a schedule of the corrections or
additions necessary; if still unsatisfactory after
resubmission, the Project Manager decides the amount payable
and issues a payment certificate, GCC 59.1.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>منتظرة Awaiting</th>
<th>اتعتمدت Certified</th><th>جدول تصحيحات Corrections</th>
<th>قرار مدير المشروع PM decided</th>
<th>تقديم متأخر Submitted late</th>
<th>رد متأخر Response late</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["awaiting"]}</td>
<td class='num'>{totals["certified"]}</td>
<td class='num'>{totals["corrections_schedule"]}</td>
<td class='num'>{totals["pm_decided"]}</td>
<td class='num'>{totals["submitted_late"]}</td>
<td class='num'>{totals["response_late"]}</td></tr></table>
<p>المطالب بيه بالعملة Claimed by currency: {claimed or "—"}<br>
النهائي بالعملة Final by currency: {final or "—"}</p></div>
{"".join(blocks) or "<p>لسه مفيش حسابات ختامية — no final account submissions yet.</p>"}
<div class='card'><h2>حساب ختامي جديد — New final account submission</h2>
<form method='post' action='/contracts/{contract_id}/final-accounts'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ التقديم Submitted date *</label>
<input name='submitted_date' type='date' required></div>
<div><label>نهاية فترة ضمان العيوب Defects Liability Period end *</label>
<input name='dlp_end_date' type='date' required></div>
<div><label>إجمالي المطالب بيه Claimed total *</label>
<input name='claimed_amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
{_response_inputs()}
</div>
<button>سجل — Record submission</button></form></div>"""
        return page("الحساب الختامي", body)

    def _account_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>اتقدم Submitted: {esc(row["submitted_date"])} — نهاية فترة
العيوب Defects Liability Period end: {esc(row["dlp_end_date"])}<br>
المطالب بيه Claimed: {esc(row["claimed_amount"])}
{esc(row["currency"])}<br>
مهلة الرد 56 يوم Response deadline:
{esc(response_deadline(row["submitted_date"]))}<br>
حالة الرد Response:
{esc(RESPONSE_STATES.get(row["response_state"], row["response_state"]))}
{esc(row["response_date"])}<br>
شهادة فترة العيوب Defects Liability Certificate:
{esc(row["dlc_reference"])}<br>
المبلغ النهائي Final amount: {esc(row["final_amount"])}
{esc(row["currency"])}<br>
جدول التصحيحات Schedule: {esc(row["schedule_reference"])}
— {esc(row["schedule_scope"])}<br>
إعادة التقديم Resubmitted: {esc(row["resubmitted_date"])} —
شهادة الدفع Payment certificate:
{esc(row["payment_certificate_reference"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(final_account_standing(row))}</strong></p>
<form method='post' action='/final-accounts/{row["id"]}/correct'>
<div class='grid'>
{_response_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة الرد — Correct response state</button></form>
<form method='post' action='/final-accounts/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_final_account(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_final_account(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/final-accounts")
        self.store.audit(contract_id, "final_account", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/final-accounts")

    def final_account_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_final_account(entry_id)
        if not row:
            return error_page(["final account entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_final_account(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_final_account_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown final account action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/final-accounts")
        self.store.audit(row["contract_id"], f"final_account_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/final-accounts")

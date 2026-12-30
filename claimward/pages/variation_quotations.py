"""Variation quotation register page (SPD GCC 42.2)."""

from __future__ import annotations

from typing import Any

from ..store_variation_quotations import (
    ASSESSMENT_STATES,
    PCC_DOCUMENTS_STATES,
    PERIOD_BASES,
    QUOTATION_DETAIL_FIELDS,
    QUOTATION_STATES,
    variation_quotation_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "variation",
    "request_date",
    "period_basis",
    "period_days",
    "quotation_state",
) + QUOTATION_DETAIL_FIELDS

_CORRECT_FIELDS = ("quotation_state",) + QUOTATION_DETAIL_FIELDS + ("reason",)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _quotation_inputs() -> str:
    return f"""
<div><label>حالة التسعيرة Quotation state *</label>
<select name='quotation_state' required>
<option value=''>اختر — choose</option>{_options(QUOTATION_STATES)}
</select></div>
<div><label>تاريخ التقديم Provided date</label>
<input name='provided_date' type='date'></div>
<div><label>المبلغ Amount</label><input name='amount'></div>
<div><label>العملة Currency</label><input name='currency'></div>
<div><label>مخاطر وآثار ES — ES risks and impacts</label>
<input name='es_risks'></div>
<div><label>مستندات PCC — PCC documents *</label>
<select name='pcc_documents_state'>
<option value=''>اختر — choose</option>{_options(PCC_DOCUMENTS_STATES)}
</select></div>
<div><label>المستندات Documents</label><input name='pcc_documents'></div>
<div><label>حالة التقييم Assessment state</label>
<select name='assessment_state'>
<option value=''>اختر — choose</option>{_options(ASSESSMENT_STATES)}
</select></div>
<div><label>تاريخ التقييم Assessment date</label>
<input name='assessment_date' type='date'></div>
<div><label>مرجع التقييم Assessment reference</label>
<input name='assessment_reference'></div>"""


class VariationQuotationsMixin(PageHost):
    def variation_quotations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_variation_quotations(contract_id)
        totals = self.store.variation_quotation_totals(contract_id)
        blocks = [self._quotation_block(row) for row in rows]
        currencies = "; ".join(
            f"{esc(currency)} {esc(str(amount))}" for currency, amount in sorted(totals["by_currency"].items())
        )
        body = f"""
<h1>تسعيرات التغييرات — Variation quotations</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يقدّم لمدير المشروع تسعيرة لتنفيذ التغيير لما
يطلبها، مع معلومات مخاطر وآثار البيئة والمجتمع (ES) بتاعة
التغيير وأي مستندات إضافية منصوص عليها في PCC. التسعيرة
تتقدم خلال سبع أيام من الطلب أو أي مدة أطول يحددها مدير
المشروع وقبل ما التغيير يتطلب، ومدير المشروع بيقيّمها.
أساس المدة بيتختار صراحة من غير افتراضي، والمدة الأطول
لازم تبقى أكتر من سبع أيام، و«لسه ما اتقدمتش» بتتمسّى
مستنية التسعيرة لحد آخر معادها ضد GCC 42.2.
المصدر: World Bank SPD Small Works GCC 42.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall provide the Project Manager with a
quotation for carrying out the Variation when requested,
plus ES risks and impacts information and any additional
documents specified in the PCC; the quotation shall be
given within seven days of the request or any longer
period stated by the Project Manager, and the Project
Manager shall assess it, GCC 42.2.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتقدمت Provided</th>
<th>لسه Not yet</th><th>سبع أيام Seven days</th>
<th>مدة أطول Longer</th><th>في معادها On time</th>
<th>متأخرة Late</th><th>اتقيّمت Assessed</th>
<th>مستنية تقييم Awaiting assessment</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["seven_days"]}</td>
<td class='num'>{totals["longer_pm_stated"]}</td>
<td class='num'>{totals["on_time"]}</td>
<td class='num'>{totals["late"]}</td>
<td class='num'>{totals["assessed"]}</td>
<td class='num'>{totals["awaiting_assessment"]}</td></tr></table>
<p>المبالغ بالعملة Amounts by currency: {currencies or "—"}</p></div>
{"".join(blocks) or "<p>لسه مفيش طلبات تسعيرة — no quotation requests yet.</p>"}
<div class='card'><h2>طلب تسعيرة جديد — New quotation request</h2>
<form method='post' action='/contracts/{contract_id}/variation-quotations'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>التغيير Variation *</label><input name='variation' required></div>
<div><label>تاريخ الطلب Request date *</label>
<input name='request_date' type='date' required></div>
<div><label>أساس المدة Period basis *</label>
<select name='period_basis' required>
<option value=''>اختر — choose</option>{_options(PERIOD_BASES)}
</select></div>
<div><label>المدة بالأيام Period days</label>
<input name='period_days' type='number'></div>
{_quotation_inputs()}
</div>
<button>سجل — Record request</button></form></div>"""
        return page("تسعيرات التغييرات", body)

    def _quotation_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["variation"])}</h2>
<p>تاريخ الطلب Request date: {esc(row["request_date"])}<br>
المدة Period: {esc(PERIOD_BASES.get(row["period_basis"], row["period_basis"]))}
{esc(str(row["period_days"]))} يوم day(s)، آخر معاد Deadline:
{esc(row["deadline_date"])}<br>
التسعيرة Quotation: {esc(QUOTATION_STATES.get(row["quotation_state"], row["quotation_state"]))}
{esc(row["provided_date"])} {esc(row["amount"])} {esc(row["currency"])}<br>
مخاطر ES — ES risks: {esc(row["es_risks"])}<br>
مستندات PCC — PCC documents:
{esc(PCC_DOCUMENTS_STATES.get(row["pcc_documents_state"], row["pcc_documents_state"]))}
{esc(row["pcc_documents"])}<br>
التقييم Assessment:
{esc(ASSESSMENT_STATES.get(row["assessment_state"], row["assessment_state"]))}
{esc(row["assessment_date"])} {esc(row["assessment_reference"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(variation_quotation_standing(row))}</strong></p>
<form method='post' action='/variation-quotations/{row["id"]}/correct'>
<div class='grid'>
{_quotation_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الحالات — Correct states</button></form>
<form method='post' action='/variation-quotations/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_variation_quotation(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_variation_quotation(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/variation-quotations")
        self.store.audit(contract_id, "variation_quotation", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/variation-quotations")

    def variation_quotation_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_variation_quotation(entry_id)
        if not row:
            return error_page(["variation quotation entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_variation_quotation(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_variation_quotation_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown variation quotation action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/variation-quotations")
        self.store.audit(row["contract_id"], f"variation_quotation_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/variation-quotations")

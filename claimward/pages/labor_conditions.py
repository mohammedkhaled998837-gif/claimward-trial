"""Conditions of labor page (SPD GCC 9.4.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_labor_conditions import ENTRY_FIELDS, labor_conditions_standing, labor_unpaid
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("due_wages", "paid_amount", "paid_date", "reason")


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _figure_inputs() -> str:
    return """
<div><label>أجور مستحقة Due wages *</label>
<input name='due_wages' required></div>
<div><label>المدفوع Paid amount *</label>
<input name='paid_amount' required></div>
<div><label>تاريخ الدفع Paid date</label>
<input name='paid_date' placeholder='YYYY-MM-DD'></div>"""


class LaborConditionsMixin(PageHost):
    def labor_conditions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_labor_conditions(contract_id)
        totals = self.store.labor_conditions_totals(contract_id)
        blocks = [self._labor_condition_block(row) for row in rows]
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td>"
            f"<td class='num'>{_fmt(bucket['due'])}</td>"
            f"<td class='num'>{_fmt(bucket['paid'])}</td>"
            f"<td class='num'>{_fmt(bucket['unpaid'])}</td>"
            f"<td class='num'>{_fmt(bucket['severance'])}</td></tr>"
            for currency, bucket in sorted(totals["by_currency"].items())
        )
        body = f"""
<h1>شروط العمالة — Conditions of labor</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يبلّغ أفراده: (أ) أي خصم من دفعهم وشروط الخصم طبقًا
للقوانين المعمول بها أو زي ما هو منصوص في المواصفات، و(ب)
مسؤوليتهم عن ضريبة الدخل الشخصية. وحيثما القوانين أو
المواصفات تطلب، يدي إشعار كتابي بإنهاء الشغل وتفاصيل مدفوعات
نهاية الخدمة في وقت مناسب، ويدفع كل الأجور والمستحقات في أو
قبل نهاية الشغل (GCC 9.4.2). كل حالة بتتختار صراحة من غير
افتراضي، وخانات حالة تانية بتترفض، وغير المدفوع بيتحسب
ومبيتكتبش، وكل عملة لوحدها. المصدر: World Bank SPD Small
Works GCC 9.4.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall inform the Contractor's Personnel about
any deduction and its conditions and their personal income tax
liability, give written termination notice with severance
details where required, and pay all due wages and entitlements
on or before the end of their engagement.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مسوّاة Settled</th>
<th>فيها غير مدفوع Unpaid entries</th>
<th>ضريبة لسه Tax not yet</th>
<th>إشعار ناقص Notice missing</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["settled"]}</td>
<td class='num'>{totals["unpaid_entries"]}</td>
<td class='num'>{totals["tax_not_yet"]}</td>
<td class='num'>{totals["notice_missing"]}</td></tr></table>
<table><tr><th>العملة Currency</th><th>مستحق Due</th>
<th>مدفوع Paid</th><th>غير مدفوع Unpaid</th>
<th>نهاية خدمة Severance</th></tr>
{currency_rows}</table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات — no labor conditions entries yet.</p>"}
<div class='card'><h2>مجموعة جديدة — New personnel group</h2>
<form method='post' action='/contracts/{contract_id}/labor-conditions'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المجموعة Personnel group *</label>
<input name='group_name' required></div>
<div><label>تاريخ التبليغ Informed date *</label>
<input name='informed_date' placeholder='YYYY-MM-DD' required></div>
<div><label>الخصومات Deductions *</label>
<select name='deduction_state' required>
<option value=''>— اختر Choose —</option>
<option value='deductions_apply'>فيه خصومات — deductions apply</option>
<option value='no_deductions'>مفيش خصومات — no deductions</option>
</select></div>
<div><label>أساس الخصم Deduction basis</label>
<select name='deduction_basis'>
<option value=''>—</option>
<option value='law'>القوانين — applicable laws</option>
<option value='specification'>المواصفات — Specification</option>
</select></div>
<div><label>شروط الخصم Deduction conditions</label>
<input name='deduction_conditions'></div>
<div><label>ضريبة الدخل Income tax *</label>
<select name='tax_state' required>
<option value=''>— اختر Choose —</option>
<option value='informed'>اتبلّغوا — informed</option>
<option value='not_yet'>لسه — not yet</option>
</select></div>
<div><label>تاريخ تبليغ الضريبة Tax informed date</label>
<input name='tax_informed_date' placeholder='YYYY-MM-DD'></div>
<div><label>الشغل Engagement *</label>
<select name='engagement_state' required>
<option value=''>— اختر Choose —</option>
<option value='ongoing'>شغال — ongoing</option>
<option value='ended'>انتهى — ended</option>
</select></div>
<div><label>نهاية الشغل Engagement end date</label>
<input name='engagement_end_date' placeholder='YYYY-MM-DD'></div>
<div><label>إشعار الإنهاء Termination notice *</label>
<select name='notice_state' required>
<option value=''>— اختر Choose —</option>
<option value='not_required'>مش مطلوب — not required</option>
<option value='given'>اتدى — given</option>
<option value='required_not_given'>مطلوب ولسه — required, not given</option>
</select></div>
<div><label>تاريخ الإشعار Notice date</label>
<input name='notice_date' placeholder='YYYY-MM-DD'></div>
<div><label>نهاية الخدمة Severance amount</label>
<input name='severance_amount'></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
{_figure_inputs()}
</div>
<button>سجل — Record personnel group</button></form></div>"""
        return page("شروط العمالة", body)

    def _labor_condition_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} —
{esc(row["group_name"])}</h2>
<p>اتبلّغوا Informed {esc(row["informed_date"])} |
خصومات Deductions {esc(row["deduction_state"])}
{esc(row["deduction_basis"])} {esc(row["deduction_conditions"])} |
ضريبة Tax {esc(row["tax_state"])} {esc(row["tax_informed_date"])} |
شغل Engagement {esc(row["engagement_state"])}
{esc(row["engagement_end_date"])} |
إشعار Notice {esc(row["notice_state"])} {esc(row["notice_date"])}
نهاية خدمة severance {esc(row["severance_amount"])}<br>
مستحق Due {esc(row["due_wages"])} مدفوع paid
{esc(row["paid_amount"])} {esc(row["currency"])}
{esc(row["paid_date"])} | غير مدفوع Unpaid
{_fmt(labor_unpaid(row))} {esc(row["currency"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(labor_conditions_standing(row))}</strong></p>
<form method='post' action='/labor-conditions/{row["id"]}/correct'>
<div class='grid'>
{_figure_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الأرقام — Correct figures</button></form>
<form method='post' action='/labor-conditions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_labor_condition(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_labor_condition(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/labor-conditions")
        self.store.audit(contract_id, "labor_conditions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/labor-conditions")

    def labor_condition_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_labor_condition(entry_id)
        if not row:
            return error_page(["labor conditions entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_labor_condition(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_labor_condition_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown labor conditions action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/labor-conditions")
        self.store.audit(row["contract_id"], f"labor_conditions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/labor-conditions")

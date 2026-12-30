"""Employment records of workers register page (SPD GCC 9.4.16)."""

from __future__ import annotations

from typing import Any

from ..store_employment_records import (
    ENTRY_FIELDS,
    LOCAL_STATUSES,
    SKILL_CATEGORIES,
    employment_record_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "hours_worked",
    "wages_paid",
    "local_status",
    "submitted_date",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _choice_inputs() -> str:
    return f"""
<div><label>العمالة المحلية Local labor *</label>
<select name='local_status' required>
<option value=''>اختر — choose</option>{_options(LOCAL_STATUSES)}
</select></div>
<div><label>تاريخ التقديم لمدير المشروع Submitted to PM date</label>
<input name='submitted_date' placeholder='YYYY-MM-DD'></div>"""


class EmploymentRecordsMixin(PageHost):
    def employment_records_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_employment_records(contract_id)
        totals = self.store.employment_record_totals(contract_id)
        group_rows = "".join(
            "<tr>"
            f"<td>{esc(g['month'])}</td><td>{esc(g['currency'])}</td>"
            f"<td class='num'>{g['workers']}</td>"
            f"<td class='num'>{esc(g['hours'])}</td>"
            f"<td class='num'>{esc(g['wages'])}</td>"
            f"<td class='num'>{esc(g['local_wages'])}</td>"
            "<td class='num'>"
            + (
                f"{esc(g['local_share_percent'])}%"
                if g["local_share_percent"] is not None
                else "undefined — no wages recorded"
            )
            + "</td></tr>"
            for g in totals["by_month_currency"]
        )
        blocks = [self._employment_record_block(row) for row in rows]
        body = f"""
<h1>سجلات تشغيل العمال — Employment Records of Workers</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بيحتفظ بسجلات كاملة ودقيقة لتشغيل العمال في الموقع:
الاسم والسن والنوع وساعات الشغل وفئة المهارة (ماهر/نصف ماهر/
غير ماهر) والأجور المدفوعة وهل العامل عمالة محلية حسب
GCC 9.4.1، والسجلات بتتقدم لمدير المشروع شهريًا (GCC 9.4.16).
فئة المهارة والعمالة المحلية بيتختاروا صراحة، والنوع بيتسجل
زي ما اتكتب، وسجل تاني لنفس العامل في نفس الشهر بيترفض باسمه
عشان الساعات والأجور ما تتحسبش مرتين، واللي لسه ما اتقدمش
بيتمسّى كده من غير اختراع يوم استحقاق.
المصدر: World Bank SPD Small Works GCC 9.4.16
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall keep complete and accurate records of the
employment of workers at the Site, including name, age, gender,
hours worked, category of skill, wages paid, and whether they
are local labor; records are submitted to the Project Manager
on a monthly basis.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتقدمت Submitted</th>
<th>لسه Not yet submitted</th><th>محلية Local</th>
<th>مش محلية Not local</th><th>ساعات Hours</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["submitted"]}</td>
<td class='num'>{totals["not_yet_submitted"]}</td>
<td class='num'>{totals["local"]}</td>
<td class='num'>{totals["not_local"]}</td>
<td class='num'>{esc(totals["hours"])}</td></tr></table>
<table><tr><th>الشهر Month</th><th>العملة Currency</th>
<th>عمال Workers</th><th>ساعات Hours</th><th>أجور Wages</th>
<th>أجور محلية Local wages</th>
<th>حصة الأجور المحلية Local wage share</th></tr>
{group_rows}</table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات — no employment records yet.</p>"}
<div class='card'><h2>سجل جديد — New employment record</h2>
<form method='post' action='/contracts/{contract_id}/employment-records'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الشهر Month *</label>
<input name='month' placeholder='YYYY-MM' required></div>
<div><label>اسم العامل Worker name *</label>
<input name='worker_name' required></div>
<div><label>السن Age *</label><input name='age' required></div>
<div><label>النوع زي ما اتسجل Gender as recorded *</label>
<input name='gender_as_recorded' required></div>
<div><label>ساعات الشغل Hours worked *</label>
<input name='hours_worked' required></div>
<div><label>فئة المهارة Skill category *</label>
<select name='skill_category' required>
<option value=''>اختر — choose</option>{_options(SKILL_CATEGORIES)}
</select></div>
<div><label>الأجور المدفوعة Wages paid *</label>
<input name='wages_paid' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
{_choice_inputs()}
</div>
<button>سجل — Record employment</button></form></div>"""
        return page("سجلات تشغيل العمال", body)

    def _employment_record_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["worker_name"])}</h2>
<p>الشهر Month: {esc(row["month"])} | السن Age: {row["age"]} |
النوع Gender: {esc(row["gender_as_recorded"])}<br>
ساعات Hours: {esc(row["hours_worked"])} |
المهارة Skill: {esc(SKILL_CATEGORIES[row["skill_category"]])}<br>
الأجور Wages: {esc(row["currency"])} {esc(row["wages_paid"])} |
{esc(LOCAL_STATUSES[row["local_status"]])}<br>
التقديم Submitted: {esc(row["submitted_date"] or "not yet submitted")}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(employment_record_standing(row))}</strong></p>
<form method='post' action='/employment-records/{row["id"]}/correct'>
<div class='grid'>
<div><label>ساعات الشغل Hours worked *</label>
<input name='hours_worked' required></div>
<div><label>الأجور المدفوعة Wages paid *</label>
<input name='wages_paid' required></div>
{_choice_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/employment-records/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_employment_record(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_employment_record(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/employment-records")
        self.store.audit(contract_id, "employment_record", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/employment-records")

    def employment_record_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_employment_record(entry_id)
        if not row:
            return error_page(["employment record not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_employment_record(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_employment_record_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown employment record action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/employment-records")
        self.store.audit(row["contract_id"], f"employment_record_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/employment-records")

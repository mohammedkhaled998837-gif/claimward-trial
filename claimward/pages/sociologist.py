"""Sociologist supervision page (Appendix B(j)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_sociologist import ENTRY_FIELDS, sociologist_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[3:]


def _count_inputs() -> str:
    return """
<div><label>أيام الشغل Days worked *</label>
<input name='days_worked' required></div>
<div><label>تفتيشات جزئية Partial inspections *</label>
<input name='partial_inspections' required></div>
<div><label>تفتيشات كاملة Full inspections *</label>
<input name='full_inspections' required></div>
<div><label>مناطق التفتيش Inspection areas by area</label>
<input name='inspection_areas'></div>
<div><label>ملاحظات الأنشطة Highlights of activities</label>
<input name='highlights'></div>"""


def _state_inputs() -> str:
    return """
<div><label>حالة التقارير Reports state *</label>
<select name='reports_state' required>
<option value=''>اختر — choose</option>
<option value='reported'>اتبلّغت التقارير — reports to environmental and/or social specialist/construction/site management recorded</option>
<option value='not_reported'>لسه ما اتسجلتش — not yet recorded</option>
</select></div>
<div><label>التقارير Reports</label>
<input name='reports'></div>"""


class SociologistMixin(PageHost):
    def sociologist_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sociologist(contract_id)
        totals = self.store.sociologist_totals(contract_id)
        blocks = [self._sociologist_block(row) for row in rows]
        body = f"""
<h1>إشراف الأخصائي الاجتماعي — Sociologist supervision</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل الإشراف البيئي والاجتماعي: الأخصائي
الاجتماعي — أيام الشغل، وعدد التفتيشات الجزئية والكاملة
للموقع حسب المنطقة، وملاحظات الأنشطة، والتقارير لأخصائي
البيئة و/أو الاجتماع أو إدارة الإنشاء/الموقع (Appendix
B(j)(ii)). كل سجل أخصائي اجتماعي واحد في فترة تقرير
واحدة: المرجع والأخصائي وفترة التقرير بيتكتبوا زي ما هما،
والأيام والتفتيشات أعداد كاملة زي ما اتكتبت (الصفر مسموح،
والسالب وغير الكامل بيترفض بالاسم) ومناطق التفتيش
والملاحظات نص زي ما اتكتب ومفيش حاجة بتتخترع، وأمثلة
المناطق في المصدر مش قايمة مقفولة. حالة التقارير صريحة من
غير افتراضي: اتبلّغت بالتقارير زي ما اتكتبت؛ أو لسه ما
اتسجلتش من غير نص وبيتمسّى كده ضد البند والبند ما قالش
فترة فمفيش فترة بتتخترع.
المصدر: World Bank SPD Small Works Appendix B(j)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Environmental and social supervision: sociologist — days
worked, number of partial and full site inspections by
area, highlights of activities, reports to environmental
and/or social specialist/construction/site management,
Appendix B(j)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أيام Days</th>
<th>كاملة Full</th><th>جزئية Partial</th>
<th>اتبلّغت Reported</th><th>لسه Not reported</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["days_worked"]}</td>
<td class='num'>{totals["partial_inspections"]}</td>
<td class='num'>{totals["full_inspections"]}</td>
<td class='num'>{totals["reported"]}</td>
<td class='num'>{totals["not_reported"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات إشراف أخصائي اجتماعي — no sociologist records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/sociologist'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الأخصائي الاجتماعي Sociologist *</label>
<input name='sociologist' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_count_inputs()}
{_state_inputs()}
</div>
<button>سجل — Record sociologist supervision</button></form></div>"""
        return page("إشراف الأخصائي الاجتماعي", body)

    def _sociologist_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["sociologist"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(sociologist_standing(row))}</strong></p>
<form method='post' action='/sociologist/{row["id"]}/correct'>
<div class='grid'>
{_count_inputs()}
{_state_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الأعداد والحالة — Correct counts and state</button></form>
<form method='post' action='/sociologist/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sociologist(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sociologist(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sociologist")
        self.store.audit(contract_id, "sociologist", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sociologist")

    def sociologist_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sociologist(entry_id)
        if not row:
            return error_page(["sociologist entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_sociologist(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sociologist_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown sociologist action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sociologist")
        self.store.audit(row["contract_id"], f"sociologist_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sociologist")

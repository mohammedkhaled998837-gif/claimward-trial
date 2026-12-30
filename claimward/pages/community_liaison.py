"""Community liaison supervision page (Appendix B(j)(iii))."""

from __future__ import annotations

from typing import Any

from ..store_community_liaison import ENTRY_FIELDS, community_liaison_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _liaison_inputs() -> str:
    return """
<div><label>مسؤول/مسؤولو التواصل المجتمعي Community liaison person(s) *</label>
<input name='liaison_persons' required></div>
<div><label>أيام الشغل Days worked *</label>
<input name='days_worked' required></div>
<div><label>ساعات فتح المركز المجتمعي Hours community center open *</label>
<input name='center_hours' required></div>
<div><label>عدد الناس اللي اتقابلوا Number of people met *</label>
<input name='people_met' required></div>
<div><label>أبرز الأنشطة (القضايا المثارة) Highlights of activities (issues raised) *</label>
<input name='highlights' required></div>
<div><label>حالة التقارير Reports state *</label>
<select name='reports_state' required>
<option value=''>اختر — choose</option>
<option value='reported'>اتسجلت — reported</option>
<option value='not_reported'>لسه ما اتسجلتش — not yet recorded</option>
</select></div>
<div><label>التقارير للمختص البيئي/الاجتماعي أو إدارة الإنشاء/الموقع Reports to environmental and/or social specialist/construction/site management</label>
<input name='reports'></div>"""


class CommunityLiaisonMixin(PageHost):
    def community_liaison_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_community_liaison(contract_id)
        totals = self.store.community_liaison_totals(contract_id)
        blocks = [self._community_liaison_block(row) for row in rows]
        body = f"""
<h1>التواصل المجتمعي — Community liaison supervision</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>للإشراف البيئي والاجتماعي، تقارير التقدم بتشمل مسؤول أو
مسؤولي التواصل المجتمعي: أيام الشغل (ساعات فتح المركز
المجتمعي)، وعدد الناس اللي اتقابلوا، وأبرز الأنشطة
(القضايا المثارة وغيرها)، والتقارير للمختص البيئي و/أو
الاجتماعي أو إدارة الإنشاء/الموقع (Appendix B(j)(iii)).
كل سجل فترة تقرير واحدة: المرجع وفترة التقرير ومسؤول
التواصل بيتكتبوا زي ما هما ومفيش حاجة بتتخترع. أيام
الشغل وساعات فتح المركز وعدد الناس أعداد كاملة زي ما
اتكتبت (الصفر مسموح، والسالب وغير الكامل بيترفض بالاسم،
ومفيش علاقة بينهم بتتخترع). أبرز الأنشطة بتتسجل زي ما
اتكتبت. حالة التقارير صريحة من غير افتراضي: اتسجلت
بالتقارير زي ما اتكتبت؛ أو لسه ما اتسجلتش من غير نص
تقارير وبيتمسّى لسه ما اتسجلتش ضد البند والبند ما قالش
فترة فمفيش فترة بتتخترع.
المصدر: World Bank SPD Small Works سبتمبر 2025 Appendix B(j)(iii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(For environmental and social supervision, progress reports
give the community liaison person(s): days worked (hours
community center open), number of people met, highlights of
activities (issues raised, etc.) and reports to
environmental and/or social specialist/construction/site
management, Appendix B(j)(iii); reports state is explicit
with no default.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أيام Days worked</th>
<th>ساعات المركز Center hours</th><th>ناس People met</th>
<th>اتسجلت Reported</th><th>لسه Not yet</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["days_worked"]}</td>
<td class='num'>{totals["center_hours"]}</td>
<td class='num'>{totals["people_met"]}</td>
<td class='num'>{totals["reported"]}</td>
<td class='num'>{totals["not_reported"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات تواصل مجتمعي — no community liaison records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/community-liaison'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_liaison_inputs()}
</div>
<button>سجل — Record community liaison</button></form></div>"""
        return page("التواصل المجتمعي", body)

    def _community_liaison_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
مسؤول التواصل Community liaison person(s): {esc(row["liaison_persons"])}<br>
أبرز الأنشطة Highlights: {esc(row["highlights"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(community_liaison_standing(row))}</strong></p>
<form method='post' action='/community-liaison/{row["id"]}/correct'>
<div class='grid'>
{_liaison_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح التواصل — Correct liaison</button></form>
<form method='post' action='/community-liaison/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_community_liaison(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_community_liaison(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/community-liaison")
        self.store.audit(contract_id, "community_liaison", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/community-liaison")

    def community_liaison_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_community_liaison(entry_id)
        if not row:
            return error_page(["community liaison entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_community_liaison(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_community_liaison_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown community liaison action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/community-liaison")
        self.store.audit(row["contract_id"], f"community_liaison_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/community-liaison")

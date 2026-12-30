"""Area activities register page (SPD Appendix B(d)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_area_activities import ENTRY_FIELDS, area_activity_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_ACTIVITY_FIELDS = ENTRY_FIELDS[3:]


def _activity_inputs() -> str:
    return """
<div><label>حالة الأنشطة Activity state</label>
<select name='activity_state'>
<option value=''>اختر — choose</option>
<option value='activities'>فيه أنشطة رئيسية — major activities</option>
<option value='none'>مفيش أنشطة رئيسية — none</option>
</select></div>
<div><label>الأنشطة الرئيسية Major activities</label>
<input name='major_activities'></div>
<div><label>أبرز حماية البيئة والمجتمع Environmental and social
protection highlights</label>
<input name='protection_highlights'></div>"""


class AreaActivitiesMixin(PageHost):
    def area_activities_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_area_activities(contract_id)
        totals = self.store.area_activity_totals(contract_id)
        blocks = [self._area_activity_block(row) for row in rows]
        body = f"""
<h1>أنشطة المناطق — Area activities</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتحدد الأنشطة الرئيسية اللي اتعملت في كل
منطقة في فترة التقرير وأبرز حماية البيئة والمجتمع (إزالة
الأرض، تحديد الحدود، إنقاذ التربة السطحية، إدارة المرور،
تخطيط إيقاف التشغيل وتنفيذه) (Appendix B(d)(ii)). كل سجل
منطقة واحدة في فترة تقرير واحدة: المرجع والمنطقة وفترة
التقرير بيتكتبوا زي ما هما ومفيش حاجة بتتخترع. حالة
الأنشطة صريحة من غير افتراضي: أنشطة رئيسية بأنشطتها
وأبرز الحماية زي ما اتكتبوا — أمثلة المصدر أمثلة، مفيش
قائمة مقفولة بتتخترع؛ أو مفيش أنشطة رئيسية في المنطقة
في فترة التقرير من غير أي نص أنشطة أو حماية.
المصدر: World Bank SPD Small Works Appendix B(d)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Identify major activities undertaken in each area in the
reporting period and highlights of environmental and
social protection, Appendix B(d)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أنشطة Activities</th>
<th>مفيش None</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["activities"]}</td>
<td class='num'>{totals["none"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش أنشطة مناطق مسجلة — no area activities recorded yet.</p>"}
<div class='card'><h2>سجل جديد — New entry</h2>
<form method='post' action='/contracts/{contract_id}/area-activities'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المنطقة Area *</label><input name='area' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_activity_inputs()}
</div>
<button>سجل — Record entry</button></form></div>"""
        return page("أنشطة المناطق", body)

    def _area_activity_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["area"])}</h2>
<p>الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(area_activity_standing(row))}</strong></p>
<form method='post' action='/area-activities/{row["id"]}/correct'>
<div class='grid'>
{_activity_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة الأنشطة — Correct activity state</button></form>
<form method='post' action='/area-activities/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_area_activity(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_area_activity(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/area-activities")
        self.store.audit(contract_id, "area_activities", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/area-activities")

    def area_activity_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_area_activity(entry_id)
        if not row:
            return error_page(["area activity entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_ACTIVITY_FIELDS, "reason")}
                self.store.correct_area_activity(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_area_activity_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown area activity action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/area-activities")
        self.store.audit(row["contract_id"], f"area_activities_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/area-activities")

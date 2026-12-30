"""Health services page (Appendix B(g))."""

from __future__ import annotations

from typing import Any

from ..store_health_services import ENTRY_FIELDS, health_service_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[4:]


def _count_inputs() -> str:
    return """
<div><label>علاجات Treatments (non-safety disease/illness) *</label>
<input name='treatments' required></div>
<div><label>تشخيصات Diagnoses *</label>
<input name='diagnoses' required></div>"""


def _state_inputs() -> str:
    return """
<div><label>حالة المعلومات/التدريب Information/training state *</label>
<select name='info_state' required>
<option value=''>اختر — choose</option>
<option value='provided'>اتقدمت معلومات/تدريب — information and/or training provided</option>
<option value='not_yet'>لسه ما اتسجلتش — not yet recorded</option>
</select></div>
<div><label>المعلومات/التدريب Information and/or training</label>
<input name='info_training'></div>"""


class HealthServicesMixin(PageHost):
    def health_services_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_health_services(contract_id)
        totals = self.store.health_service_totals(contract_id)
        blocks = [self._health_service_block(row) for row in rows]
        body = f"""
<h1>خدمات الصحة — Health services</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل خدمات الصحة: مقدم الخدمة، والمعلومات
و/أو التدريب، ومكان العيادة، وعدد علاجات وتشخيصات الأمراض
غير المرتبطة بالسلامة (من غير أسماء — no names to be
provided) (Appendix B(g)). كل سجل مقدم/عيادة واحدة في فترة
تقرير واحدة: المرجع والمقدم ومكان العيادة وفترة التقرير
بيتكتبوا زي ما هما، والعلاجات والتشخيصات أعداد كاملة زي ما
اتكتبت (الصفر مسموح، والسالب وغير الكامل بيترفض بالاسم)
ومفيش أسماء مرضى بتتسجل. حالة المعلومات/التدريب صريحة من
غير افتراضي: اتقدمت بنصها زي ما اتكتب؛ أو لسه ما اتسجلتش
من غير نص وبيتمسّى كده ضد البند والبند ما قالش فترة فمفيش
فترة بتتخترع.
المصدر: World Bank SPD Small Works Appendix B(g)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Health services: provider of health services, information
and/or training, location of clinic, number of non-safety
disease or illness treatments and diagnoses (no names to be
provided), Appendix B(g).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>علاجات Treatments</th>
<th>تشخيصات Diagnoses</th><th>اتقدمت Provided</th>
<th>لسه Not yet</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["treatments"]}</td>
<td class='num'>{totals["diagnoses"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات خدمات صحة — no health services records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/health-services'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مقدم الخدمة Provider of health services *</label>
<input name='provider' required></div>
<div><label>مكان العيادة Location of clinic *</label>
<input name='clinic_location' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_count_inputs()}
{_state_inputs()}
</div>
<button>سجل — Record health services</button></form></div>"""
        return page("خدمات الصحة", body)

    def _health_service_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["provider"])}</h2>
<p>مكان العيادة Clinic location: {esc(row["clinic_location"])}<br>
فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(health_service_standing(row))}</strong></p>
<form method='post' action='/health-services/{row["id"]}/correct'>
<div class='grid'>
{_count_inputs()}
{_state_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الأعداد والحالة — Correct counts and state</button></form>
<form method='post' action='/health-services/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_health_service(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_health_service(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/health-services")
        self.store.audit(contract_id, "health_services", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/health-services")

    def health_service_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_health_service(entry_id)
        if not row:
            return error_page(["health services entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_health_service(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_health_service_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown health services action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/health-services")
        self.store.audit(row["contract_id"], f"health_services_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/health-services")

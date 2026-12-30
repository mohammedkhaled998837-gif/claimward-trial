"""Project vehicle incidents page (Appendix B(l)(i))."""

from __future__ import annotations

from functools import partial
from typing import Any

from ..store_project_vehicle_incidents import ENTRY_FIELDS, project_vehicle_incident_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import vehicle_incident_inputs

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


_incident_inputs = partial(
    vehicle_incident_inputs,
    "vehicle_equipment",
    "العربية أو المعدة Vehicle/equipment",
    "لسه ما اتعملتش — not yet recorded",
)


class ProjectVehicleIncidentsMixin(PageHost):
    def project_vehicle_incidents_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_project_vehicle_incidents(contract_id)
        totals = self.store.project_vehicle_incidents_totals(contract_id)
        blocks = [self._project_vehicle_incident_block(row) for row in rows]
        body = f"""
<h1>حوادث عربيات المشروع — Project vehicle incidents</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>للمرور والسلامة على الطريق والعربيات والمعدات، تقارير
التقدم بتشمل حوادث المرور والسلامة على الطريق اللي فيها
عربيات ومعدات المشروع: التاريخ والمكان والضرر والسبب
والمتابعة (Appendix B(l)(i)). كل سجل حادثة واحدة: المرجع
وفترة التقرير والعربية أو المعدة والمكان والضرر والسبب
بيتكتبوا زي ما هما ومفيش حاجة بتتخترع، وتاريخ الحادثة
لازم يكون تاريخ سليم بصيغة YYYY-MM-DD زي ما اتكتب. حالة
المتابعة صريحة من غير افتراضي: اتعملت بالمتابعة زي ما
اتكتبت؛ أو لسه ما اتعملتش من غير نص متابعة وبيتمسّى لسه
ما اتسجلتش ضد البند والبند ما قالش فترة فمفيش فترة
بتتخترع.
المصدر: World Bank SPD Small Works Appendix B(l)(i)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(For traffic, road safety and vehicles/equipment, progress
reports give traffic and road safety incidents and
accidents involving project vehicles &amp; equipment:
date, location, damage, cause, follow-up,
Appendix B(l)(i).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>متابعة اتعملت Follow-up done</th>
<th>لسه Not yet recorded</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["follow_up_done"]}</td>
<td class='num'>{totals["follow_up_not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات حوادث عربيات مشروع — no project vehicle incident records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/project-vehicle-incidents'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_incident_inputs()}
</div>
<button>سجل — Record project vehicle incident</button></form></div>"""
        return page("حوادث عربيات المشروع", body)

    def _project_vehicle_incident_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(project_vehicle_incident_standing(row))}</strong></p>
<form method='post' action='/project-vehicle-incidents/{row["id"]}/correct'>
<div class='grid'>
{_incident_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الحادثة — Correct incident</button></form>
<form method='post' action='/project-vehicle-incidents/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_project_vehicle_incident(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_project_vehicle_incident(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/project-vehicle-incidents")
        self.store.audit(contract_id, "project_vehicle_incident", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/project-vehicle-incidents")

    def project_vehicle_incident_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_project_vehicle_incident(entry_id)
        if not row:
            return error_page(["project vehicle incident entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_project_vehicle_incident(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_project_vehicle_incident_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown project vehicle incident action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/project-vehicle-incidents")
        self.store.audit(row["contract_id"], f"project_vehicle_incident_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/project-vehicle-incidents")

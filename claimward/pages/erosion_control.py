"""Erosion control register page (SPD Appendix B(m)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_erosion_control import erosion_control_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "location",
    "controls_implemented",
    "water_crossings_status",
    "inspections_results",
    "actions_taken",
    "emergency_repairs_state",
    "emergency_repairs",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>المكان Location *</label>
<input name='location' required></div>
<div><label>إجراءات التحكم المنفذة Controls implemented *</label>
<input name='controls_implemented' required></div>
<div><label>حالة معابر المية Status of water crossings *</label>
<input name='water_crossings_status' required></div>
<div><label>فحوصات البيئي ونتائجها Environmentalist inspections and results *</label>
<input name='inspections_results' required></div>
<div><label>الإجراءات المتاخدة لحل المشاكل Actions taken to resolve issues *</label>
<input name='actions_taken' required></div>
<div><label>إصلاحات طارئة Emergency repairs *</label>
<select name='emergency_repairs_state' required>
<option value=''>اختر — choose</option>
<option value='needed'>إصلاحات طارئة مطلوبة — emergency repairs needed</option>
<option value='none_needed'>مفيش إصلاحات طارئة مطلوبة — no emergency repairs needed</option>
</select></div>
<div><label>الإصلاحات الطارئة Emergency repairs needed</label>
<input name='emergency_repairs'></div>"""


class ErosionControlMixin(PageHost):
    def erosion_control_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_erosion_control(contract_id)
        totals = self.store.erosion_control_totals(contract_id)
        blocks = [self._erosion_control_block(row) for row in rows]
        body = f"""
<h1>التحكم في التعرية — Erosion control</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>إجراءات تخفيف البيئة ومشاكلها في تقارير التقدم: التحكم
في التعرية — إجراءات التحكم المنفذة حسب المكان، وحالة
معابر المية، وفحوصات البيئي ونتائجها، والإجراءات
المتاخدة لحل المشاكل، والإصلاحات الطارئة المطلوبة
للتحكم في التعرية والترسيب (Appendix B(m)(ii)). كل سجل
مكان واحد في فترة تقرير: المرجع وفترة التقرير والمكان
وإجراءات التحكم وحالة معابر المية وفحوصات البيئي
ونتائجها والإجراءات المتاخدة بيتكتبوا زي ما هما. حالة
الإصلاحات الطارئة صريحة من غير افتراضي: مطلوبة بنصها
زي ما اتكتب، أو مفيش إصلاحات طارئة مطلوبة من غير نص
وبيتمسّى كده ضد البند.
المصدر: World Bank SPD Small Works Appendix B(m)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Erosion control: controls implemented by location, status
of water crossings, environmentalist inspections and
results, actions taken to resolve issues, emergency repairs
needed to control erosion/sedimentation, Appendix B(m)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>إصلاحات مطلوبة Repairs needed</th>
<th>مفيش مطلوب None needed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["needed"]}</td>
<td class='num'>{totals["none_needed"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات تحكم في تعرية — no erosion control records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/erosion-control'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record erosion control</button></form></div>"""
        return page("التحكم في التعرية", body)

    def _erosion_control_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>المكان Location: {esc(row["location"])}، الإصلاحات
Emergency repairs: {esc(row["emergency_repairs_state"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(erosion_control_standing(row))}</strong></p>
<form method='post' action='/erosion-control/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/erosion-control/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_erosion_control(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_erosion_control(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/erosion-control")
        self.store.audit(contract_id, "erosion_control", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/erosion-control")

    def erosion_control_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_erosion_control(entry_id)
        if not row:
            return error_page(["erosion control entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_erosion_control(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_erosion_control_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown erosion control action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/erosion-control")
        self.store.audit(row["contract_id"], f"erosion_control_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/erosion-control")

"""Vehicle/equipment condition page (Appendix B(l)(iii))."""

from __future__ import annotations

from typing import Any

from ..store_vehicle_condition import ENTRY_FIELDS, vehicle_condition_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _condition_inputs() -> str:
    return """
<div><label>البيئي Environmentalist *</label>
<input name='environmentalist' required></div>
<div><label>الحالة العامة للمركبات والمعدات Overall condition of vehicles/equipment *</label>
<input name='overall_condition' required></div>
<div><label>حالة الإصلاحات Repairs state *</label>
<select name='repairs_state' required>
<option value=''>اختر — choose</option>
<option value='needed'>محتاجة إصلاحات — repairs needed</option>
<option value='none_needed'>مش محتاجة — none needed</option>
</select></div>
<div><label>الإصلاحات والصيانة غير الروتينية المحتاجة Non-routine repairs and maintenance needed</label>
<input name='repairs_needed'></div>"""


class VehicleConditionMixin(PageHost):
    def vehicle_condition_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_vehicle_condition(contract_id)
        totals = self.store.vehicle_condition_totals(contract_id)
        blocks = [self._vehicle_condition_block(row) for row in rows]
        body = f"""
<h1>حالة المركبات والمعدات — Vehicle/equipment condition</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل، تحت المرور وسلامة الطرق
والمركبات والمعدات: الحالة العامة للمركبات والمعدات
(حكم شخصي من البيئي)، والإصلاحات والصيانة غير الروتينية
المحتاجة لتحسين السلامة أو الأداء البيئي (للتحكم في
الدخان وغيره) (Appendix B(l)(iii)). كل سجل فترة تقرير
واحدة: المرجع وفترة التقرير والبيئي والحالة العامة
بيتكتبوا زي ما هما ومفيش حاجة بتتخترع. حالة الإصلاحات
صريحة من غير افتراضي: محتاجة بالإصلاحات والصيانة غير
الروتينية زي ما اتكتبت؛ أو مش محتاجة من غير نص
وبيتمسّى مفيش إصلاحات أو صيانة غير روتينية محتاجة ضد
البند.
المصدر: World Bank SPD Small Works Appendix B(l)(iii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under traffic, road safety and
vehicles/equipment, the overall condition of
vehicles/equipment (subjective judgment by
environmentalist) and non-routine repairs and maintenance
needed to improve safety and/or environmental performance
(to control smoke, etc.), Appendix B(l)(iii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>محتاجة إصلاحات Repairs needed</th>
<th>مش محتاجة None needed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["needed"]}</td>
<td class='num'>{totals["none_needed"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات حالة مركبات ومعدات — no vehicle/equipment condition records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/vehicle-condition'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_condition_inputs()}
</div>
<button>سجل — Record vehicle/equipment condition</button></form></div>"""
        return page("حالة المركبات والمعدات", body)

    def _vehicle_condition_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(vehicle_condition_standing(row))}</strong></p>
<form method='post' action='/vehicle-condition/{row["id"]}/correct'>
<div class='grid'>
{_condition_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الحالة — Correct condition</button></form>
<form method='post' action='/vehicle-condition/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_vehicle_condition(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_vehicle_condition(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/vehicle-condition")
        self.store.audit(contract_id, "vehicle_condition", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/vehicle-condition")

    def vehicle_condition_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_vehicle_condition(entry_id)
        if not row:
            return error_page(["vehicle condition entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_vehicle_condition(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_vehicle_condition_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown vehicle condition action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/vehicle-condition")
        self.store.audit(row["contract_id"], f"vehicle_condition_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/vehicle-condition")

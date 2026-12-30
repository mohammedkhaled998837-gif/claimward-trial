"""Water/swamp protection register page (SPD Appendix B(m)(viii))."""

from __future__ import annotations

from typing import Any

from ..store_water_swamp_protection import water_swamp_protection_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "area",
    "required_mitigation",
    "undertaken_state",
    "undertaken_details",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>المنطقة Area *</label>
<input name='area' required></div>
<div><label>التخفيف المطلوب Required mitigation *</label>
<input name='required_mitigation' required></div>
<div><label>اتعمل في الفترة Undertaken in the period *</label>
<select name='undertaken_state' required>
<option value=''>اختر — choose</option>
<option value='undertaken'>اتعمل — undertaken</option>
<option value='none_undertaken'>ما اتعملش — none undertaken</option>
</select></div>
<div><label>تفاصيل اللي اتعمل Details undertaken</label>
<input name='undertaken_details'></div>"""


class WaterSwampProtectionMixin(PageHost):
    def water_swamp_protection_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_water_swamp_protection(contract_id)
        totals = self.store.water_swamp_protection_totals(contract_id)
        blocks = [self._water_swamp_protection_block(row) for row in rows]
        body = f"""
<h1>حماية المية والمستنقعات — Water/swamp protection</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>إجراءات تخفيف البيئة ومشاكلها في تقارير التقدم: تفاصيل
تخفيفات حماية المية والمستنقعات المطلوبة اللي اتعملت في
فترة التقرير (Appendix B(m)(viii)). كل سجل تخفيف مطلوب
واحد في فترة تقرير: المرجع وفترة التقرير والمنطقة
والتخفيف المطلوب بيتكتبوا زي ما هما. حالة التنفيذ صريحة
من غير افتراضي: اتعمل بتفاصيله زي ما اتكتبت، أو ما
اتعملش تخفيف حماية مية/مستنقعات من غير نص وبيتمسّى كده
ضد البند.
المصدر: World Bank SPD Small Works Appendix B(m)(viii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Details of water and swamp protection mitigations required
undertaken in the reporting period, Appendix B(m)(viii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>اتعمل Undertaken</th>
<th>ما اتعملش None undertaken</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["undertaken"]}</td>
<td class='num'>{totals["none_undertaken"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات حماية مية/مستنقعات — no water/swamp protection records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/water-swamp-protection'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record water/swamp protection</button></form></div>"""
        return page("حماية المية والمستنقعات", body)

    def _water_swamp_protection_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>المنطقة Area: {esc(row["area"])}، التنفيذ
Undertaken: {esc(row["undertaken_state"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(water_swamp_protection_standing(row))}</strong></p>
<form method='post' action='/water-swamp-protection/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/water-swamp-protection/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_water_swamp_protection(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_water_swamp_protection(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/water-swamp-protection")
        self.store.audit(contract_id, "water_swamp_protection", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/water-swamp-protection")

    def water_swamp_protection_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_water_swamp_protection(entry_id)
        if not row:
            return error_page(["water/swamp protection entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_water_swamp_protection(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_water_swamp_protection_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown water/swamp protection action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/water-swamp-protection")
        self.store.audit(row["contract_id"], f"water_swamp_protection_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/water-swamp-protection")

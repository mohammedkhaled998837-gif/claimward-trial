"""Extraction areas page (Appendix B(m)(iii))."""

from __future__ import annotations

from typing import Any

from ..store_extraction_areas import ENTRY_FIELDS, extraction_area_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _area_inputs() -> str:
    return """
<div><label>نوع المنطقة Area type *</label>
<select name='area_type' required>
<option value=''>اختر — choose</option>
<option value='quarry'>محجر — quarry</option>
<option value='borrow_area'>منطقة استعارة — borrow area</option>
<option value='spoil_area'>منطقة مخلفات — spoil area</option>
<option value='asphalt_plant'>مصنع أسفلت — asphalt plant</option>
<option value='batch_plant'>محطة خلط — batch plant</option>
</select></div>
<div><label>اسم المنطقة Area name *</label>
<input name='area_name' required></div>
<div><label>الأنشطة الرئيسية في الفترة Major activities in the period *</label>
<input name='major_activities' required></div>
<div><label>حالة الحماية Protection state *</label>
<select name='protection_state' required>
<option value=''>اختر — choose</option>
<option value='highlights'>فيه أبرز حماية — highlights</option>
<option value='none_reported'>مش متبلغة — none reported</option>
</select></div>
<div><label>أبرز الحماية البيئية والاجتماعية Environmental/social protection highlights</label>
<input name='protection_highlights'></div>"""


class ExtractionAreasMixin(PageHost):
    def extraction_areas_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_extraction_areas(contract_id)
        totals = self.store.extraction_areas_totals(contract_id)
        blocks = [self._extraction_area_block(row) for row in rows]
        body = f"""
<h1>المحاجر ومناطق الاستعارة والمخلفات والمصانع — Quarries, borrow/spoil areas, plants</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل، تحت التخفيفات البيئية، للمحاجر
ومناطق الاستعارة ومناطق المخلفات ومصانع الأسفلت ومحطات
الخلط: الأنشطة الرئيسية اللي اتعملت في فترة التقرير في
كل واحدة، وأبرز الحماية البيئية والاجتماعية: إزالة
الغطاء، تعليم الحدود، إنقاذ التربة السطحية، إدارة
المرور، تخطيط الإغلاق، تنفيذ الإغلاق
(Appendix B(m)(iii)). كل سجل منطقة واحدة في فترة تقرير
واحدة: المرجع وفترة التقرير واسم المنطقة والأنشطة
الرئيسية بيتكتبوا زي ما هما ومفيش حاجة بتتخترع. نوع
المنطقة صريح من غير افتراضي. حالة الحماية صريحة من غير
افتراضي: أبرز حماية زي ما اتكتبت؛ أو مش متبلغة من غير
نص وبيتمسّى مفيش أبرز حماية متبلغة ضد البند.
المصدر: World Bank SPD Small Works Appendix B(m)(iii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under environmental mitigations,
for quarries, borrow areas, spoil areas, asphalt plants
and batch plants, the major activities undertaken in the
reporting period at each, and highlights of environmental
and social protection: land clearing, boundary marking,
topsoil salvage, traffic management, decommissioning
planning, decommissioning implementation,
Appendix B(m)(iii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أبرز حماية Highlights</th>
<th>مش متبلغة None reported</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["highlights"]}</td>
<td class='num'>{totals["none_reported"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات مناطق — no extraction area records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/extraction-areas'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_area_inputs()}
</div>
<button>سجل — Record extraction area</button></form></div>"""
        return page("المحاجر والمناطق والمصانع", body)

    def _extraction_area_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(extraction_area_standing(row))}</strong></p>
<form method='post' action='/extraction-areas/{row["id"]}/correct'>
<div class='grid'>
{_area_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المنطقة — Correct area</button></form>
<form method='post' action='/extraction-areas/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_extraction_area(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_extraction_area(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/extraction-areas")
        self.store.audit(contract_id, "extraction_areas", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/extraction-areas")

    def extraction_area_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_extraction_area(entry_id)
        if not row:
            return error_page(["extraction area entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_extraction_area(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_extraction_area_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown extraction area action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/extraction-areas")
        self.store.audit(row["contract_id"], f"extraction_areas_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/extraction-areas")

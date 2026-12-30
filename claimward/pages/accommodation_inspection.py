"""Accommodation inspection page (Appendix B(f)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_accommodation_inspection import ENTRY_FIELDS, accommodation_inspection_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[3:]


def _inspection_inputs() -> str:
    return """
<div><label>حالة الفحص Inspection state *</label>
<select name='inspection_state' required>
<option value=''>اختر — choose</option>
<option value='inspected'>اتفحص — inspected</option>
<option value='not_yet'>لسه ما اتفحصش — not yet inspected</option>
</select></div>
<div><label>تاريخ آخر فحص Date of last inspection</label>
<input name='last_inspection_date' type='date'></div>
<div><label>أبرز الفحص Highlights of inspection</label>
<input name='highlights'></div>
<div><label>حالة المطابقة Compliance state</label>
<select name='compliance_state'>
<option value=''>اختر — choose</option>
<option value='compliant'>مطابق — compliant</option>
<option value='issues_found'>فيه ملاحظات — issues found</option>
</select></div>"""


class AccommodationInspectionMixin(PageHost):
    def accommodation_inspection_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_accommodation_inspection(contract_id)
        totals = self.store.accommodation_inspection_totals(contract_id)
        blocks = [self._accommodation_inspection_block(row) for row in rows]
        body = f"""
<h1>فحص سكن العمال — Worker accommodation inspection</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لسكن العمال، تقارير التقدم بتشمل تاريخ آخر فحص وأبرز الفحص
بما فيه حالة مطابقة السكن للقانون الوطني والمحلي والممارسة
الجيدة، بما فيها الصرف الصحي والمساحة وغيرها
(Appendix B(f)(ii)). كل سجل سكن واحد في فترة تقرير واحدة:
المرجع والسكن وفترة التقرير بيتكتبوا زي ما هما ومفيش حاجة
بتتخترع. حالة الفحص صريحة من غير افتراضي: اتفحص بتاريخ آخر
فحص وأبرز الفحص وحالة مطابقة صريحة (مطابق أو فيه ملاحظات)؛
أو لسه ما اتفحصش من غير تاريخ ولا أبرز ولا حالة مطابقة
وبيتمسّى لسه ما اتفحصش ضد البند والبند ما قالش فترة فمفيش
فترة بتتخترع.
المصدر: World Bank SPD Small Works Appendix B(f)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(For worker accommodations, progress reports give the date of
last inspection and highlights of inspection including status
of compliance with national and local law and good practice,
including sanitation, space, etc., Appendix B(f)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتفحص Inspected</th>
<th>لسه Not yet</th><th>مطابق Compliant</th>
<th>ملاحظات Issues found</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["inspected"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["compliant"]}</td>
<td class='num'>{totals["issues_found"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات فحص سكن — no accommodation inspection records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/accommodation-inspection'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>السكن Accommodation *</label><input name='accommodation' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_inspection_inputs()}
</div>
<button>سجل — Record accommodation inspection</button></form></div>"""
        return page("فحص سكن العمال", body)

    def _accommodation_inspection_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["accommodation"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(accommodation_inspection_standing(row))}</strong></p>
<form method='post' action='/accommodation-inspection/{row["id"]}/correct'>
<div class='grid'>
{_inspection_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الفحص — Correct inspection</button></form>
<form method='post' action='/accommodation-inspection/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_accommodation_inspection(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_accommodation_inspection(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/accommodation-inspection")
        self.store.audit(contract_id, "accommodation_inspection", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/accommodation-inspection")

    def accommodation_inspection_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_accommodation_inspection(entry_id)
        if not row:
            return error_page(["accommodation inspection entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_accommodation_inspection(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_accommodation_inspection_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown accommodation inspection action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/accommodation-inspection")
        self.store.audit(row["contract_id"], f"accommodation_inspection_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/accommodation-inspection")

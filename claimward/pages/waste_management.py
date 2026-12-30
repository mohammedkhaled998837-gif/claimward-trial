"""Waste management page (Appendix B(m)(vi))."""

from __future__ import annotations

from typing import Any

from ..store_waste_management import ENTRY_FIELDS, waste_management_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _waste_inputs() -> str:
    return """
<div><label>نوع المخلفات Waste type *</label>
<input name='waste_type' required></div>
<div><label>الكمية المتولدة والمدارة زي ما اتكتبت
Quantity generated and managed as typed *</label>
<input name='quantity_generated_managed' required></div>
<div><label>المسار Route *</label>
<select name='route' required>
<option value=''>اختر — choose</option>
<option value='taken_offsite'>اتاخدت بره الموقع — taken offsite</option>
<option value='reused_on_site'>أعيد استخدامها في الموقع — reused on-site</option>
<option value='recycled_on_site'>أعيد تدويرها في الموقع — recycled on-site</option>
<option value='disposed_on_site'>اتخلص منها في الموقع — disposed on-site</option>
</select></div>
<div><label>الكمية اللي اتاخدت بره الموقع Amount taken offsite</label>
<input name='amount_taken_offsite'></div>
<div><label>اتاخدت بواسطة مين Taken offsite by whom</label>
<input name='taken_offsite_by'></div>
<div><label>التعامل في الموقع On-site handling</label>
<input name='onsite_handling'></div>"""


class WasteManagementMixin(PageHost):
    def waste_management_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_waste_management(contract_id)
        totals = self.store.waste_management_totals(contract_id)
        blocks = [self._waste_management_block(row) for row in rows]
        body = f"""
<h1>إدارة المخلفات — Waste management</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل، تحت إجراءات التخفيف البيئية
ومشاكلها: إدارة المخلفات: الأنواع والكميات المتولدة
والمدارة، بما فيها الكمية اللي اتاخدت بره الموقع
(وبواسطة مين) أو أعيد استخدامها/تدويرها/التخلص منها
في الموقع (Appendix B(m)(vi)). كل سجل نوع مخلفات واحد
في فترة تقرير: المرجع وفترة التقرير ونوع المخلفات
والكمية المتولدة والمدارة زي ما اتكتبت (مفيش وحدة أو
تحويل بيتخترع). المسار صريح من غير افتراضي: اتاخدت
بره الموقع بكمية وبواسطة مين زي ما اتكتبوا، أو أعيد
استخدامها/تدويرها/التخلص منها في الموقع بالتعامل في
الموقع زي ما اتكتب وبيتمسّى كده ضد البند.
المصدر: World Bank SPD Small Works Appendix B(m)(vi)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under environmental mitigations
and issues, waste management: types and quantities
generated and managed, including amount taken offsite
(and by whom) or reused/recycled/disposed on-site,
Appendix B(m)(vi).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>بره الموقع Taken offsite</th>
<th>إعادة استخدام Reused on-site</th>
<th>إعادة تدوير Recycled on-site</th>
<th>تخلص في الموقع Disposed on-site</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["taken_offsite"]}</td>
<td class='num'>{totals["reused_on_site"]}</td>
<td class='num'>{totals["recycled_on_site"]}</td>
<td class='num'>{totals["disposed_on_site"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات إدارة مخلفات — no waste management records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/waste-management'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_waste_inputs()}
</div>
<button>سجل — Record waste management</button></form></div>"""
        return page("إدارة المخلفات", body)

    def _waste_management_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(waste_management_standing(row))}</strong></p>
<form method='post' action='/waste-management/{row["id"]}/correct'>
<div class='grid'>
{_waste_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المخلفات — Correct waste management</button></form>
<form method='post' action='/waste-management/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_waste_management(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_waste_management(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/waste-management")
        self.store.audit(contract_id, "waste_management", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/waste-management")

    def waste_management_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_waste_management(entry_id)
        if not row:
            return error_page(["waste management entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_waste_management(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_waste_management_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown waste management action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/waste-management")
        self.store.audit(row["contract_id"], f"waste_management_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/waste-management")

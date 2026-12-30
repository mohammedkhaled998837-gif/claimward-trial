"""C-ESMP/ESIP compliance page (Appendix B(n)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_cesmp_compliance import cesmp_compliance_standing
from ..store_fields import COMPLIANCE_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import COMPLIANCE_CORRECT_FIELDS, compliance_entry_inputs

_entry_inputs = compliance_entry_inputs
_FIELDS = COMPLIANCE_FIELDS
_CORRECT_FIELDS = COMPLIANCE_CORRECT_FIELDS


class CesmpComplianceMixin(PageHost):
    def cesmp_compliance_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_cesmp_compliance(contract_id)
        totals = self.store.cesmp_compliance_totals(contract_id)
        blocks = [self._cesmp_compliance_block(row) for row in rows]
        body = f"""
<h1>التزام C-ESMP/ESIP — C-ESMP/ESIP compliance</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل، تحت الالتزام: حالة الالتزام
بمتطلبات C-ESMP/ESIP: بيان التزام أو قائمة بالمشاكل
والإجراءات المتاخدة (أو اللي هتتاخد) للوصول للالتزام
(Appendix B(n)(ii)). كل سجل متطلب واحد في فترة تقرير:
المرجع وفترة التقرير والمتطلب بيتكتبوا زي ما هما.
الحالة صريحة من غير افتراضي: ملتزم ببيان الالتزام زي
ما اتكتب، أو مشاكل بقائمة المشاكل والإجراءات زي ما
اتكتبت وبيتمسّى كده ضد البند، وخانات الحالة التانية
بتترفض.
المصدر: World Bank SPD Small Works Appendix B(n)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under compliance, the compliance
status of C-ESMP/ESIP requirements: statement of
compliance or listing of issues and actions taken (or to
be taken) to reach compliance, Appendix B(n)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>ملتزم Compliant</th>
<th>مشاكل Issues</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["compliant"]}</td>
<td class='num'>{totals["issues"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات التزام C-ESMP/ESIP — no C-ESMP/ESIP compliance records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/cesmp-compliance'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_entry_inputs()}
</div>
<button>سجل — Record compliance status</button></form></div>"""
        return page("التزام C-ESMP/ESIP", body)

    def _cesmp_compliance_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(cesmp_compliance_standing(row))}</strong></p>
<form method='post' action='/cesmp-compliance/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الالتزام — Correct compliance status</button></form>
<form method='post' action='/cesmp-compliance/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_cesmp_compliance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_cesmp_compliance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/cesmp-compliance")
        self.store.audit(contract_id, "cesmp_compliance", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/cesmp-compliance")

    def cesmp_compliance_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_cesmp_compliance(entry_id)
        if not row:
            return error_page(["C-ESMP/ESIP compliance entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_cesmp_compliance(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_cesmp_compliance_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown C-ESMP/ESIP compliance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/cesmp-compliance")
        self.store.audit(row["contract_id"], f"cesmp_compliance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/cesmp-compliance")

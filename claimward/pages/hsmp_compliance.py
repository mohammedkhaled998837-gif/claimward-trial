"""Health and Safety Management Plan compliance page
(SPD Appendix B(n)(iv))."""

from __future__ import annotations

from typing import Any

from ..store_hsmp_compliance import hsmp_compliance_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "requirement",
    "compliance_state",
    "statement",
    "issues_actions",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>متطلب الخطة Plan requirement *</label>
<input name='requirement' required></div>
<div><label>حالة الالتزام Compliance status *</label>
<select name='compliance_state' required>
<option value=''>اختر — choose</option>
<option value='compliant'>ملتزم — compliant</option>
<option value='issues'>مشاكل — issues</option>
</select></div>
<div><label>بيان الالتزام Statement of compliance</label>
<input name='statement'></div>
<div><label>المشاكل والإجراءات Issues and actions taken/to be taken</label>
<input name='issues_actions'></div>"""


class HsmpComplianceMixin(PageHost):
    def hsmp_compliance_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_hsmp_compliance(contract_id)
        totals = self.store.hsmp_compliance_totals(contract_id)
        blocks = [self._hsmp_compliance_block(row) for row in rows]
        body = f"""
<h1>التزام خطة إدارة الصحة والسلامة — HSMP compliance</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>الالتزام في تقارير التقدم: حالة الالتزام بخطة إدارة
الصحة والسلامة: بيان التزام أو قائمة بالمشاكل والإجراءات
المتاخدة (أو اللي هتتاخد) للوصول للالتزام
(Appendix B(n)(iv)). كل سجل متطلب واحد من الخطة في فترة
تقرير: المرجع وفترة التقرير والمتطلب بيتكتبوا زي ما هما.
حالة الالتزام صريحة من غير افتراضي: ملتزم ببيان الالتزام
زي ما اتكتب ومن غير نص مشاكل، أو مشاكل بقائمة المشاكل
والإجراءات زي ما اتكتبت ومن غير بيان وبيتمسّى مشاكل ضد
البند.
المصدر: World Bank SPD Small Works Appendix B(n)(iv)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Compliance status of Health and Safety Management Plan:
statement of compliance or listing of issues and actions
taken (or to be taken) to reach compliance,
Appendix B(n)(iv).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>ملتزم Compliant</th>
<th>مشاكل Issues</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["compliant"]}</td>
<td class='num'>{totals["issues"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات التزام خطة صحة وسلامة — no HSMP compliance records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/hsmp-compliance'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record HSMP compliance</button></form></div>"""
        return page("التزام خطة إدارة الصحة والسلامة", body)

    def _hsmp_compliance_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>المتطلب Requirement: {esc(row["requirement"])}، الالتزام
Compliance: {esc(row["compliance_state"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(hsmp_compliance_standing(row))}</strong></p>
<form method='post' action='/hsmp-compliance/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/hsmp-compliance/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_hsmp_compliance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_hsmp_compliance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/hsmp-compliance")
        self.store.audit(contract_id, "hsmp_compliance", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/hsmp-compliance")

    def hsmp_compliance_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_hsmp_compliance(entry_id)
        if not row:
            return error_page(["HSMP compliance entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_hsmp_compliance(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_hsmp_compliance_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown HSMP compliance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/hsmp-compliance")
        self.store.audit(row["contract_id"], f"hsmp_compliance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/hsmp-compliance")

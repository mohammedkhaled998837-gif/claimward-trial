"""Consent/permit compliance page (Appendix B(n)(i))."""

from __future__ import annotations

from typing import Any

from ..store_consent_permit_compliance import consent_permit_compliance_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "reporting_period",
    "consent_permit",
    "scope",
    "compliance_state",
    "compliance_statement",
    "issues_actions",
)
_CORRECT_FIELDS = (
    "consent_permit",
    "scope",
    "compliance_state",
    "compliance_statement",
    "issues_actions",
)


def _inputs() -> str:
    return """
<div><label>الموافقة/التصريح Consent/permit *</label>
<input name='consent_permit' required></div>
<div><label>النطاق Scope (الأعمال بما فيها المحاجر — Work incl. quarries) *</label>
<input name='scope' required></div>
<div><label>حالة الالتزام Compliance state *</label>
<select name='compliance_state' required>
<option value=''>اختر — choose</option>
<option value='compliant'>ملتزم — compliant</option>
<option value='issues'>فيه مشاكل — issues</option>
</select></div>
<div><label>بيان الالتزام Statement of compliance</label>
<input name='compliance_statement'></div>
<div><label>المشاكل والإجراءات المتاخدة أو اللي هتتاخد Issues and actions taken/to be taken</label>
<input name='issues_actions'></div>"""


class ConsentPermitComplianceMixin(PageHost):
    def consent_permit_compliance_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_consent_permit_compliance(contract_id)
        totals = self.store.consent_permit_compliance_totals(contract_id)
        blocks = [self._consent_permit_compliance_block(row) for row in rows]
        body = f"""
<h1>التزام الموافقات والتصاريح — Consent/permit compliance</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل حالة الالتزام بشروط كل الموافقات
والتصاريح ذات الصلة للأعمال، بما فيها المحاجر وغيرها:
بيان التزام أو قائمة بالمشاكل والإجراءات المتاخدة (أو
اللي هتتاخد) للوصول للالتزام (Appendix B(n)(i)). كل سجل
موافقة/تصريح واحد في فترة تقرير واحدة: المرجع وفترة
التقرير والموافقة/التصريح والنطاق بيتكتبوا زي ما هما.
حالة الالتزام صريحة من غير افتراضي: ملتزم ببيان الالتزام
زي ما اتكتب؛ أو مشاكل بقائمة المشاكل والإجراءات زي ما
اتكتبت وبيتمسّى مشاكل ضد البند.
المصدر: World Bank SPD Small Works Appendix B(n)(i)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give the compliance status for conditions
of all relevant consents/permits for the Work, including
quarries etc.: statement of compliance or listing of
issues and actions taken (or to be taken) to reach
compliance, Appendix B(n)(i).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>ملتزم Compliant</th>
<th>مشاكل Issues</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["compliant"]}</td>
<td class='num'>{totals["issues"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات التزام — no consent/permit compliance records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/consent-permit-compliance'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_inputs()}
</div>
<button>سجل — Record consent/permit compliance</button></form></div>"""
        return page("التزام الموافقات والتصاريح", body)

    def _consent_permit_compliance_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(consent_permit_compliance_standing(row))}</strong></p>
<form method='post' action='/consent-permit-compliance/{row["id"]}/correct'>
<div class='grid'>
{_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct entry</button></form>
<form method='post' action='/consent-permit-compliance/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_consent_permit_compliance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_consent_permit_compliance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/consent-permit-compliance")
        self.store.audit(contract_id, "consent_permit_compliance", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/consent-permit-compliance")

    def consent_permit_compliance_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_consent_permit_compliance(entry_id)
        if not row:
            return error_page(["consent/permit compliance entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_consent_permit_compliance(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_consent_permit_compliance_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown consent/permit compliance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/consent-permit-compliance")
        self.store.audit(row["contract_id"], f"consent_permit_compliance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/consent-permit-compliance")

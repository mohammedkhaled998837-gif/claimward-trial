"""Defect check / search register page (SPD GCC 36.1)."""

from __future__ import annotations

from ..store_defect_checks import defect_check_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

KIND_LABELS = {
    "check_notification": "فحص وإخطار بعيب — check notification",
    "search_instruction": "تعليمات بحث وكشف — search / uncover instruction",
}


class DefectChecksMixin(PageHost):
    def defect_checks_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        checks = self.store.list_defect_checks(contract_id)
        totals = self.store.defect_check_totals(contract_id)
        blocks = []
        for check in checks:
            standing = defect_check_standing(check)
            if check["outcome"]:
                outcome_text = f"النتيجة Outcome: <strong>{esc(check['outcome'])}</strong> {esc(check['outcome_date'])}"
                outcome_form = f"""
<form method='post' action='/defect-checks/{check["id"]}/withdraw-outcome'>
<input name='reason' placeholder='سبب سحب النتيجة Reason' required>
<button class='secondary'>اسحب النتيجة بسبب — Withdraw outcome</button></form>"""
            else:
                outcome_text = "لسه مفيش نتيجة — awaiting outcome"
                outcome_form = f"""
<form method='post' action='/defect-checks/{check["id"]}/outcome'>
<div class='grid'>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>
<option value='defect_found'>عيب موجود — defect found</option>
<option value='no_defect'>مفيش عيب — no defect</option>
</select></div>
<div><label>تاريخ النتيجة Outcome date *</label>
<input name='outcome_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<button class='secondary'>سجل النتيجة — Record outcome</button></form>"""
            action_name = "cancel" if check["status"] == "standing" else "restore"
            action_label = (
                "الغِ الفحص بسبب — Cancel check" if action_name == "cancel" else "استرجع الفحص بسبب — Restore check"
            )
            blocks.append(f"""
<div class='card'><h2>فحص Check {esc(check["reference"])}</h2>
<p>{esc(KIND_LABELS.get(check["kind"], check["kind"]))} |
تاريخ الفحص/التعليمات Check date: {esc(check["check_date"])} |
الحالة Status: <strong>{esc(check["status"])}</strong><br>
{esc(check["work_description"])}<br>
{outcome_text}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{outcome_form}
<form method='post' action='/defect-checks/{check["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(check["history"])}</small></p></div>""")
        body = f"""
<h1>فحص العيوب والبحث عنها — Defect checks</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مدير المشروع بيفحص شغل المقاول ويخطره بأي عيوب يلاقيها،
والفحص ده مش بيغيّر مسؤولية المقاول عن شغله. ومدير المشروع
يقدر يطلب من المقاول يبحث عن عيب ويكشف ويختبر أي شغل شايف
إنه ممكن يكون فيه عيب (GCC 36.1). سجّل كل فحص وإخطار وكل
تعليمات بحث وكشف ونتيجتها هنا؛ واللي لسه مالوش نتيجة بيظهر
awaiting outcome. المصدر: World Bank SPD Small Works GCC 36.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Project Manager checks the work and notifies Defects
found; checking does not affect the Contractor's
responsibilities; the PM may instruct a search for a Defect
and uncovering and testing of suspect work.)</p>
<div class='card'><h2>الإجماليات — Totals (standing)</h2>
<table><tr><th>فحوص واقفة Standing checks</th>
<th>عيب موجود Defect found</th>
<th>مفيش عيب No defect</th>
<th>مستني نتيجة Awaiting outcome</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["defect_found"]}</td>
<td class='num'>{totals["no_defect"]}</td>
<td class='num'>{totals["awaiting_outcome"]}</td></tr>
</table></div>
{"".join(blocks) or "<p>لسه مفيش فحوص — no defect checks yet.</p>"}
<div class='card'><h2>فحص أو تعليمات بحث جديدة — New check / search instruction</h2>
<form method='post' action='/contracts/{contract_id}/defect-checks'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='check_notification'>فحص وإخطار بعيب — check notification</option>
<option value='search_instruction'>تعليمات بحث وكشف — search instruction</option>
</select></div>
<div><label>تاريخ الفحص/التعليمات Check date *</label>
<input name='check_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>الشغل المفحوص/المطلوب كشفه Work checked / to uncover *</label>
<textarea name='work_description' rows='3' required></textarea>
<button>سجل — Record</button></form></div>"""
        return page("فحص العيوب والبحث عنها", body)

    def create_defect_check(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ("reference", "kind", "check_date", "work_description")}
        try:
            self.store.create_defect_check(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/defect-checks")
        self.store.audit(contract_id, "defect_check", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/defect-checks")

    def defect_check_action(self, check_id: int, form: Form, action: str) -> Response:
        row = self.store.get_defect_check(check_id)
        if not row:
            return error_page(["defect check not found"], status=404)
        try:
            if action == "outcome":
                fields = {k: _first(form, k) for k in ("outcome", "outcome_date")}
                self.store.record_defect_check_outcome(check_id, fields)
            elif action == "withdraw-outcome":
                self.store.withdraw_defect_check_outcome(check_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_defect_check_status(check_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown defect check action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/defect-checks")
        self.store.audit(row["contract_id"], f"defect_check_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/defect-checks")

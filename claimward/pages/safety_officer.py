"""Safety officer supervision page (Appendix B(e)(i))."""

from __future__ import annotations

from typing import Any

from ..store_safety_officer import safety_officer_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "safety_officer",
    "reporting_period",
    "days_worked",
    "full_inspections",
    "partial_inspections",
    "reports_state",
    "reports",
)
_CORRECT_FIELDS = (
    "days_worked",
    "full_inspections",
    "partial_inspections",
    "reports_state",
    "reports",
)


def _count_inputs() -> str:
    return """
<div><label>أيام الشغل Days worked *</label>
<input name='days_worked' required></div>
<div><label>تفتيشات كاملة Full inspections *</label>
<input name='full_inspections' required></div>
<div><label>تفتيشات جزئية Partial inspections *</label>
<input name='partial_inspections' required></div>"""


def _state_inputs() -> str:
    return """
<div><label>حالة التقارير Reports state *</label>
<select name='reports_state' required>
<option value=''>اختر — choose</option>
<option value='reported'>اتبلّغت التقارير لإدارة الإنشاء/المشروع — reports to construction/project management recorded</option>
<option value='not_reported'>لسه ما اتسجلتش — not yet recorded</option>
</select></div>
<div><label>التقارير Reports to construction/project management</label>
<input name='reports'></div>"""


class SafetyOfficerMixin(PageHost):
    def safety_officer_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_safety_officer(contract_id)
        totals = self.store.safety_officer_totals(contract_id)
        blocks = [self._safety_officer_block(row) for row in rows]
        body = f"""
<h1>إشراف مسؤول السلامة — Safety officer supervision</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل الإشراف على الصحة والسلامة: مسؤول السلامة —
عدد أيام الشغل، وعدد التفتيشات الكاملة والجزئية، والتقارير
لإدارة الإنشاء/المشروع (Appendix B(e)(i)). كل سجل مسؤول سلامة
واحد في فترة تقرير واحدة: المرجع ومسؤول السلامة وفترة التقرير
بيتكتبوا زي ما هما، والأيام والتفتيشات أعداد كاملة زي ما اتكتبت
(الصفر مسموح، والسالب وغير الكامل بيترفض بالاسم) ومفيش حاجة
بتتخترع. حالة التقارير صريحة من غير افتراضي: اتبلّغت بالتقارير
لإدارة الإنشاء/المشروع زي ما اتكتبت؛ أو لسه ما اتسجلتش من غير
نص وبيتمسّى كده ضد البند والبند ما قالش فترة فمفيش فترة
بتتخترع.
المصدر: World Bank SPD Small Works Appendix B(e)(i)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Health and safety supervision: safety officer — number days
worked, number of full inspections &amp; partial inspections,
reports to construction/project management, Appendix B(e)(i).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أيام Days</th>
<th>كاملة Full</th><th>جزئية Partial</th>
<th>اتبلّغت Reported</th><th>لسه Not reported</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["days_worked"]}</td>
<td class='num'>{totals["full_inspections"]}</td>
<td class='num'>{totals["partial_inspections"]}</td>
<td class='num'>{totals["reported"]}</td>
<td class='num'>{totals["not_reported"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات إشراف مسؤول سلامة — no safety officer records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/safety-officer'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مسؤول السلامة Safety officer *</label>
<input name='safety_officer' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_count_inputs()}
{_state_inputs()}
</div>
<button>سجل — Record safety officer supervision</button></form></div>"""
        return page("إشراف مسؤول السلامة", body)

    def _safety_officer_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["safety_officer"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(safety_officer_standing(row))}</strong></p>
<form method='post' action='/safety-officer/{row["id"]}/correct'>
<div class='grid'>
{_count_inputs()}
{_state_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الأعداد والحالة — Correct counts and state</button></form>
<form method='post' action='/safety-officer/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_safety_officer(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_safety_officer(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/safety-officer")
        self.store.audit(contract_id, "safety_officer", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/safety-officer")

    def safety_officer_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_safety_officer(entry_id)
        if not row:
            return error_page(["safety officer entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_safety_officer(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_safety_officer_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown safety officer action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/safety-officer")
        self.store.audit(row["contract_id"], f"safety_officer_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/safety-officer")

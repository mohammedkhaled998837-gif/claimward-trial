"""Grievances list register page (SPD Appendix B(k))."""

from __future__ import annotations

from typing import Any

from ..store_grievances_metric import _COLUMNS, grievances_metric_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = _COLUMNS
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>الفئة Category *</label>
<select name='category' required>
<option value=''>اختر — choose</option>
<option value='worker'>شكوى عمال — worker grievance</option>
<option value='community'>شكوى مجتمع — community grievance</option>
</select></div>
<div><label>ادعاء SEA/SH — SEA/SH allegation *</label>
<select name='allegation_state' required>
<option value=''>اختر — choose</option>
<option value='sea_sh'>ادعاء SEA/SH — SEA/SH allegation</option>
<option value='not_sea_sh'>مش ادعاء SEA/SH — not a SEA/SH allegation</option>
</select></div>
<div><label>تاريخ الاستلام Date received *</label>
<input name='date_received' placeholder='2027-02-03' required></div>
<div><label>عمر المشتكي Complainant age *</label>
<input name='complainant_age' required></div>
<div><label>جنس المشتكي Complainant sex *</label>
<input name='complainant_sex' required></div>
<div><label>اتستلمت إزاي How received *</label>
<input name='how_received' required></div>
<div><label>اتحولت لمين Referred to for action *</label>
<input name='referred_to' required></div>
<div><label>حالة الحل Resolution state *</label>
<select name='resolution_state' required>
<option value=''>اختر — choose</option>
<option value='resolved'>اتحلت — resolved</option>
<option value='unresolved'>لسه ما اتحلتش — unresolved</option>
</select></div>
<div><label>الحل Resolution</label>
<input name='resolution'></div>
<div><label>تاريخ الحل Resolution date</label>
<input name='resolution_date' placeholder='2027-02-17'></div>
<div><label>تاريخ إبلاغ المشتكي بالحل Date resolution reported to complainant</label>
<input name='reported_to_complainant_date' placeholder='2027-02-18'></div>
<div><label>متابعة مطلوبة Follow-up *</label>
<select name='follow_up_state' required>
<option value=''>اختر — choose</option>
<option value='required'>متابعة مطلوبة — follow-up required</option>
<option value='none'>مفيش متابعة مطلوبة — no follow-up required</option>
</select></div>
<div><label>المتابعة Follow-up</label>
<input name='follow_up'></div>"""


class GrievancesMetricMixin(PageHost):
    def grievances_metric_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_grievances_metric(contract_id)
        totals = self.store.grievances_metric_totals(contract_id)
        blocks = [self._grievances_metric_block(row) for row in rows]
        body = f"""
<h1>قائمة الشكاوى — Grievances list</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>الشكاوى في تقارير التقدم: قائمة الشكاوى الجديدة
(زي عدد ادعاءات SEA وSH) المستلمة في فترة التقرير وعدد
الشكاوى القديمة اللي لسه ما اتحلتش، بتاريخ الاستلام وعمر
وجنس المشتكي واتستلمت إزاي واتحولت لمين للإجراء والحل
وتاريخه لو اكتمل وتاريخ إبلاغ المشتكي بالحل وأي متابعة
مطلوبة؛ شكاوى عمال وشكاوى مجتمع (Appendix B(k)). كل سجل
شكوى واحدة: المرجع وفترة التقرير وتاريخ الاستلام وجنس
المشتكي وطريقة الاستلام والتحويل بيتكتبوا زي ما هما،
والفئة صريحة عمال أو مجتمع والادعاء صريح SEA/SH أو مش
SEA/SH من غير افتراضي، وعمر المشتكي عدد كامل زي ما اتكتب
(الصفر مسموح، والسالب وغير الكامل بيترفض بالاسم). حالة
الحل صريحة: اتحلت بالحل زي ما اتكتب وتاريخ حل سليم مش
قبل تاريخ الاستلام وتاريخ إبلاغ المشتكي مش قبل تاريخ
الحل؛ أو لسه ما اتحلتش من غير حل ولا تاريخ حل ولا تاريخ
إبلاغ وبيتمسّى لسه ما اتحلتش ضد البند ومفيش تاريخ
بيتخترع. المتابعة صريحة: مطلوبة بنصها زي ما اتكتب، أو
مفيش متابعة مطلوبة من غير نص. اسم المشتكي ما بيتطلبش
وما بيتسجلش.
المصدر: World Bank SPD Small Works Appendix B(k)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Grievances: list new grievances (e.g. number of
allegations of SEA and SH) received in the reporting
period and number of unresolved past grievances by date
received, complainant's age and sex, how received, to whom
referred to for action, resolution and date (if
completed), data resolution reported to complainant, any
required follow-up; worker grievances and community
grievances, Appendix B(k).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>عمال Worker</th>
<th>مجتمع Community</th><th>ادعاءات SEA/SH allegations</th>
<th>اتحلت Resolved</th><th>لسه Unresolved</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["worker"]}</td>
<td class='num'>{totals["community"]}</td>
<td class='num'>{totals["sea_sh"]}</td>
<td class='num'>{totals["resolved"]}</td>
<td class='num'>{totals["unresolved"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات شكاوى — no grievances list records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/grievances-metric'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record grievance</button></form></div>"""
        return page("قائمة الشكاوى", body)

    def _grievances_metric_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>الفئة Category: {esc(row["category"])}، الادعاء
Allegation: {esc(row["allegation_state"])}، الاستلام
Received: {esc(row["date_received"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(grievances_metric_standing(row))}</strong></p>
<form method='post' action='/grievances-metric/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/grievances-metric/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_grievances_metric(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_grievances_metric(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/grievances-metric")
        self.store.audit(contract_id, "grievances_metric", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/grievances-metric")

    def grievances_metric_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_grievances_metric(entry_id)
        if not row:
            return error_page(["grievances list entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_grievances_metric(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_grievances_metric_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown grievances list action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/grievances-metric")
        self.store.audit(row["contract_id"], f"grievances_metric_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/grievances-metric")

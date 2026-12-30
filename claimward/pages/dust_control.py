"""Dust control register page (SPD Appendix B(m)(i))."""

from __future__ import annotations

from typing import Any

from ..store_dust_control import _COLUMNS, dust_control_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = _COLUMNS
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>الأخصائي البيئي Environmentalist *</label>
<input name='environmentalist' required></div>
<div><label>عربيات مياه شغالة Working bowsers *</label>
<input name='working_bowsers' required></div>
<div><label>رشات في اليوم Waterings/day *</label>
<input name='waterings_per_day' required></div>
<div><label>شكاوى Complaints *</label>
<input name='complaints' required></div>
<div><label>تحذيرات الأخصائي البيئي Warnings given by environmentalist *</label>
<input name='warnings_given' required></div>
<div><label>حالة إجراءات الحل Actions to resolve state *</label>
<select name='actions_state' required>
<option value=''>اختر — choose</option>
<option value='taken'>اتعملت — actions taken</option>
<option value='not_yet'>لسه ما اتسجلتش — not yet recorded</option>
<option value='none_needed'>مفيش حاجة مطلوبة — none needed</option>
</select></div>
<div><label>الإجراءات اللي اتعملت Actions taken to resolve</label>
<input name='actions_taken'></div>
<div><label>أبرز ضبط غبار المحجر Quarry dust control highlights *</label>
<input name='quarry_highlights' required></div>
<div><label>نسبة لوريات الصخر/الردم بأغطية % of rock/spoil lorries with covers *</label>
<input name='covers_percent' required></div>
<div><label>حالة إجراءات العربيات من غير أغطية Uncovered vehicle actions state *</label>
<select name='uncovered_state' required>
<option value=''>اختر — choose</option>
<option value='taken'>اتعملت — actions taken</option>
<option value='not_yet'>لسه ما اتسجلتش — not yet recorded</option>
<option value='none_needed'>مفيش حاجة مطلوبة — none needed</option>
</select></div>
<div><label>إجراءات العربيات من غير أغطية Actions taken for uncovered vehicles</label>
<input name='uncovered_actions'></div>"""


class DustControlMixin(PageHost):
    def dust_control_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_dust_control(contract_id)
        totals = self.store.dust_control_totals(contract_id)
        blocks = [self._dust_control_block(row) for row in rows]
        body = f"""
<h1>ضبط الغبار — Dust control</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>التخفيفات والمشاكل البيئية في تقارير التقدم: الغبار —
عدد عربيات المياه الشغالة، وعدد الرشات في اليوم، وعدد
الشكاوى، والتحذيرات اللي اداها الأخصائي البيئي،
والإجراءات اللي اتعملت للحل؛ وأبرز ضبط غبار المحجر
(الأغطية والرشاشات وحالة التشغيل)؛ ونسبة لوريات
الصخر/الردم اللي بأغطية، والإجراءات اللي اتعملت للعربيات
من غير أغطية (Appendix B(m)(i)). كل سجل فترة تقرير
واحدة: المرجع وفترة التقرير والأخصائي البيئي بيتكتبوا زي
ما هما، وعربيات المياه الشغالة والرشات في اليوم والشكاوى
والتحذيرات أعداد كاملة زي ما اتكتبت (الصفر مسموح،
والسالب وغير الكامل بيترفض بالاسم)، وأبرز ضبط غبار
المحجر زي ما اتكتب. حالة إجراءات الحل صريحة من غير
افتراضي: اتعملت بنصها، أو لسه ما اتسجلتش من غير نص
وبيتمسّى كده ضد البند لما الشكاوى أو التحذيرات فوق
الصفر، أو مفيش حاجة مطلوبة من غير نص لما الاتنين صفر.
نسبة الأغطية عدد كامل من صفر لمية زي ما اتكتبت ومابتتحسبش
ولا تتخترع. حالة إجراءات العربيات من غير أغطية صريحة:
اتعملت بنصها، أو لسه ما اتسجلتش من غير نص وبيتمسّى كده
ضد البند تحت مية في المية، أو مفيش حاجة مطلوبة من غير
نص عند مية في المية بس.
المصدر: World Bank SPD Small Works Appendix B(m)(i)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Environmental mitigations and issues: dust — number of
working bowsers, number of waterings/day, number of
complaints, warnings given by environmentalist, actions
taken to resolve; highlights of quarry dust control
(covers, sprays, operational status); % of rock/spoil
lorries with covers, actions taken for uncovered
vehicles, Appendix B(m)(i).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>عربيات مياه Working bowsers</th>
<th>رشات/يوم Waterings/day</th><th>شكاوى Complaints</th>
<th>تحذيرات Warnings given</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["working_bowsers"]}</td>
<td class='num'>{totals["waterings_per_day"]}</td>
<td class='num'>{totals["complaints"]}</td>
<td class='num'>{totals["warnings_given"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات ضبط غبار — no dust control records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/dust-control'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record dust control</button></form></div>"""
        return page("ضبط الغبار", body)

    def _dust_control_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>الأخصائي البيئي Environmentalist: {esc(row["environmentalist"])}،
عربيات المياه Working bowsers: {row["working_bowsers"]}،
الرشات Waterings/day: {row["waterings_per_day"]}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(dust_control_standing(row))}</strong></p>
<form method='post' action='/dust-control/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/dust-control/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_dust_control(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_dust_control(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/dust-control")
        self.store.audit(contract_id, "dust_control", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/dust-control")

    def dust_control_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_dust_control(entry_id)
        if not row:
            return error_page(["dust control entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_dust_control(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_dust_control_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown dust control action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/dust-control")
        self.store.audit(row["contract_id"], f"dust_control_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/dust-control")

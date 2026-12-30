"""Gender metric register page (SPD Appendix B(h))."""

from __future__ import annotations

from typing import Any

from ..store_gender_metric import gender_metric_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "workforce_group",
    "total_workers",
    "female_workers",
    "issues_state",
    "issues_text",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>المجموعة Workforce group *</label>
<select name='workforce_group' required>
<option value=''>اختر — choose</option>
<option value='expats'>مغتربون — expats</option>
<option value='locals'>محليون — locals</option>
</select></div>
<div><label>كل العمال Total workers *</label>
<input name='total_workers' required></div>
<div><label>العمال الإناث Female workers *</label>
<input name='female_workers' required></div>
<div><label>حالة قضايا النوع Gender issues state *</label>
<select name='issues_state' required>
<option value=''>اختر — choose</option>
<option value='dealt'>اتثارت واتعامل معاها — gender issues raised and dealt with</option>
<option value='not_yet'>اتثارت والتعامل لسه ما اتسجلش — raised, dealing not yet recorded</option>
<option value='none'>مفيش قضايا — no gender issues raised</option>
</select></div>
<div><label>القضايا والتعامل Gender issues and dealing</label>
<input name='issues_text'></div>"""


class GenderMetricMixin(PageHost):
    def gender_metric_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_gender_metric(contract_id)
        totals = self.store.gender_metric_totals(contract_id)
        blocks = [self._gender_metric_block(row) for row in rows]
        body = f"""
<h1>النوع — Gender metric</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>النوع في تقارير التقدم (للمغتربين والمحليين كل على حدة):
عدد العمال الإناث ونسبتهم من القوة العاملة وقضايا النوع
المثارة والمتعامل معاها (مع إحالة للشكاوى أو أقسام تانية
حسب الحاجة) (Appendix B(h)). كل سجل مجموعة واحدة في فترة
تقرير واحدة: المرجع وفترة التقرير بيتكتبوا زي ما هما،
والمجموعة صريحة مغتربون أو محليون من غير افتراضي لأن
المقياس للمغتربين والمحليين كل على حدة، وكل العمال واحد
على الأقل والإناث من صفر ومش فوق الكل وبيترفض بالاسم،
ونسبة القوة العاملة بتتحسب الإناث على الكل في مية من
الأعداد المكتوبة وبتتعرض برقمين عشريين والأعداد نفسها
دقيقة ومفيش حاجة بتتخترع. حالة القضايا صريحة: اتثارت
واتعامل معاها بنصها زي ما اتكتب مع إحالة للشكاوى أو أقسام
تانية حسب الحاجة؛ أو اتثارت والتعامل لسه ما اتسجلش بنص
القضايا وبتتمسّى كده ضد البند والبند ما قالش فترة فمفيش
فترة بتتخترع؛ أو مفيش قضايا من غير نص. النسب لكل مجموعة
وما بتتخلطش بين المغتربين والمحليين.
المصدر: World Bank SPD Small Works Appendix B(h)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Gender (for expats and locals separately): number of
female workers, percentage of workforce, gender issues
raised and dealt with (cross-reference grievances or other
sections as needed), Appendix B(h).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>إناث مغتربات Expat female</th>
<th>كل المغتربين Expat total</th><th>نسبة المغتربات Expat %</th>
<th>إناث محليات Local female</th><th>كل المحليين Local total</th>
<th>نسبة المحليات Local %</th><th>اتعامل Dealt</th>
<th>لسه Not yet</th><th>مفيش None</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["expat_female"]}</td>
<td class='num'>{totals["expat_total"]}</td>
<td class='num'>{totals["expat_percent"]}</td>
<td class='num'>{totals["local_female"]}</td>
<td class='num'>{totals["local_total"]}</td>
<td class='num'>{totals["local_percent"]}</td>
<td class='num'>{totals["dealt"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["none"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات نوع — no gender metric records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/gender-metric'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record gender metric</button></form></div>"""
        return page("النوع", body)

    def _gender_metric_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>المجموعة Group: {esc(row["workforce_group"])}، الإناث
Female workers: {row["female_workers"]} من {row["total_workers"]}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(gender_metric_standing(row))}</strong></p>
<form method='post' action='/gender-metric/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المقياس — Correct metric</button></form>
<form method='post' action='/gender-metric/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_gender_metric(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_gender_metric(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/gender-metric")
        self.store.audit(contract_id, "gender_metric", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/gender-metric")

    def gender_metric_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_gender_metric(entry_id)
        if not row:
            return error_page(["gender metric entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_gender_metric(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_gender_metric_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown gender metric action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/gender-metric")
        self.store.audit(row["contract_id"], f"gender_metric_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/gender-metric")

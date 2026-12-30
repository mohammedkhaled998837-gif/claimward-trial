"""SEA/SH prevention training register page (SPD Appendix B(i)(iv))."""

from __future__ import annotations

from typing import Any

from ..store_sea_sh_prevention_training import sea_sh_prevention_training_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "prevention_events",
    "event_dates",
    "workers_in_period",
    "workers_in_past",
    "training_state",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>فعاليات الوقاية Prevention events *</label>
<input name='prevention_events' required></div>
<div><label>تواريخ الفعاليات Event dates</label>
<input name='event_dates' placeholder='2027-02-03, 2027-02-17'></div>
<div><label>عمال خدوا تدريب مدونة السلوك في الفترة Workers receiving Code of Conduct training in the reporting period *</label>
<input name='workers_in_period' required></div>
<div><label>عمال خدوه في الماضي Workers receiving it in the past *</label>
<input name='workers_in_past' required></div>
<div><label>حالة التدريب Training state *</label>
<select name='training_state' required>
<option value=''>اختر — choose</option>
<option value='held'>اتعمل — SEA/SH prevention training held</option>
<option value='not_yet'>لسه ما اتعملش — not yet held</option>
</select></div>"""


class SeaShPreventionTrainingMixin(PageHost):
    def sea_sh_prevention_training_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sea_sh_prevention_training(contract_id)
        totals = self.store.sea_sh_prevention_training_totals(contract_id)
        blocks = [self._sea_sh_prevention_training_block(row) for row in rows]
        body = f"""
<h1>تدريب الوقاية SEA/SH — SEA/SH prevention training</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>التدريب في تقارير التقدم: عدد وتاريخ فعاليات التوعية
و/أو تدريب الوقاية من SEA وSH، بما فيه عدد العمال اللي
خدوا تدريب على مدونة سلوك أفراد المقاول (في فترة التقرير
وفي الماضي) (Appendix B(i)(iv)). كل سجل فترة تقرير واحدة:
المرجع وفترة التقرير بيتكتبوا زي ما هما، والفعاليات
والعمال في الفترة وفي الماضي أعداد كاملة زي ما اتكتبت
(الصفر مسموح، والسالب وغير الكامل بيترفض بالاسم). حالة
التدريب صريحة من غير افتراضي: اتعمل بفعالية واحدة على
الأقل وتواريخ الفعاليات زي ما اتكتبت وكل تاريخ سليم؛ أو
لسه ما اتعملش بصفر فعاليات ومن غير تواريخ وصفر عمال في
الفترة (عدد الماضي بيتسجل زي ما اتكتب) وبيتمسّى تدريب
الوقاية SEA/SH لسه ما اتعملش ضد البند والبند ما قالش فترة
فمفيش فترة بتتخترع. عدد الماضي تراكمي وبيتعرض لكل سجل
وما بيتجمعش عبر السجلات.
المصدر: World Bank SPD Small Works Appendix B(i)(iv)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Training: number and date of SEA and SH prevention
sensitization and/or training events, including number of
workers receiving training on
Code of Conduct for Contractor's Personnel (in the reporting period and in the
past), Appendix B(i)(iv).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتعمل Held</th>
<th>لسه Not yet</th><th>فعاليات Events</th>
<th>عمال في الفترة Workers in period</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["held"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["prevention_events"]}</td>
<td class='num'>{totals["workers_in_period"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات تدريب وقاية — no SEA/SH prevention training records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/sea-sh-prevention-training'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record prevention training</button></form></div>"""
        return page("تدريب الوقاية SEA/SH", body)

    def _sea_sh_prevention_training_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>الفعاليات Events: {row["prevention_events"]}، العمال في
الفترة Workers in period: {row["workers_in_period"]}، في
الماضي in past: {row["workers_in_past"]}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(sea_sh_prevention_training_standing(row))}</strong></p>
<form method='post' action='/sea-sh-prevention-training/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/sea-sh-prevention-training/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sea_sh_prevention_training(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sea_sh_prevention_training(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sea-sh-prevention-training")
        self.store.audit(contract_id, "sea_sh_prevention_training", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sea-sh-prevention-training")

    def sea_sh_prevention_training_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sea_sh_prevention_training(entry_id)
        if not row:
            return error_page(["SEA/SH prevention training entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_sea_sh_prevention_training(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sea_sh_prevention_training_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown prevention training action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sea-sh-prevention-training")
        self.store.audit(row["contract_id"], f"sea_sh_prevention_training_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sea-sh-prevention-training")

"""Sensitization training page (Appendix B(i)(iii))."""

from __future__ import annotations

from typing import Any

from ..store_sensitization_training import ENTRY_FIELDS, sensitization_training_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[3:]


def _count_inputs() -> str:
    return """
<div><label>عدد الفعاليات Number of events *</label>
<input name='events' required></div>
<div><label>تواريخ الفعاليات Dates of events</label>
<input name='event_dates'></div>
<div><label>عمال خدوا التدريب في فترة التقرير Workers receiving training in the reporting period *</label>
<input name='workers_in_period' required></div>
<div><label>عمال خدوا التدريب في الماضي Workers receiving training in the past *</label>
<input name='workers_in_past' required></div>"""


def _state_inputs() -> str:
    return """
<div><label>حالة التدريب Training state *</label>
<select name='training_state' required>
<option value=''>اختر — choose</option>
<option value='held'>اتعملت توعية/تدريب — sensitization/training held</option>
<option value='not_yet'>لسه ما اتعملتش في فترة التقرير — not yet held in the reporting period</option>
</select></div>"""


class SensitizationTrainingMixin(PageHost):
    def sensitization_training_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sensitization_training(contract_id)
        totals = self.store.sensitization_training_totals(contract_id)
        blocks = [self._sensitization_training_block(row) for row in rows]
        body = f"""
<h1>تدريب التوعية — Sensitization training</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل في التدريب: عدد وتواريخ توعية و/أو
تدريب الأمراض المعدية (بما فيها الأمراض المنقولة جنسيًا —
communicable diseases including STDs)، وعدد العمال اللي
خدوا التدريب في فترة التقرير وفي الماضي؛ ونفس الأسئلة
لتوعية النوع (gender sensitization) وتدريب حامل العلم
(flag person training) (Appendix B(i)(iii)). كل سجل موضوع
واحد في فترة تقرير واحدة: المرجع وفترة التقرير بيتكتبوا
زي ما هما، والموضوع صريح من غير افتراضي من التلات أسئلة
اللي المصدر سألها، والفعاليات والعمال في الفترة وفي الماضي
أعداد كاملة زي ما اتكتبت (الصفر مسموح، والسالب وغير
الكامل بيترفض بالاسم). حالة التدريب صريحة من غير
افتراضي: اتعملت بفعالية واحدة على الأقل وتواريخها زي ما
اتكتبت وكل تاريخ سليم؛ أو لسه ما اتعملتش في فترة التقرير
بصفر فعاليات ومن غير تواريخ وصفر عمال في الفترة (عدد
الماضي بيتسجل زي ما اتكتب) وبيتمسّى كده ضد البند والبند
ما قالش فترة فمفيش فترة بتتخترع. عدد الماضي تراكمي،
بيتعرض لكل سجل ومابيتجمعش عبر السجلات.
المصدر: World Bank SPD Small Works Appendix B(i)(iii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Training: number and dates of communicable diseases
(including STDs) sensitization and/or training, no.
workers receiving training (in the reporting period and in
the past); same questions for gender sensitization, flag
person training, Appendix B(i)(iii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتعملت Held</th>
<th>لسه Not yet</th><th>فعاليات Events</th>
<th>عمال في الفترة Workers in period</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["held"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["events"]}</td>
<td class='num'>{totals["workers_in_period"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات تدريب توعية — no sensitization training records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/sensitization-training'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
<div><label>الموضوع Topic *</label>
<select name='topic' required>
<option value=''>اختر — choose</option>
<option value='communicable_diseases'>أمراض معدية (بما فيها المنقولة جنسيًا) — communicable diseases (including STDs)</option>
<option value='gender'>توعية النوع — gender sensitization</option>
<option value='flag_person'>تدريب حامل العلم — flag person training</option>
</select></div>
{_count_inputs()}
{_state_inputs()}
</div>
<button>سجل — Record sensitization training</button></form></div>"""
        return page("تدريب التوعية", body)

    def _sensitization_training_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["topic"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(sensitization_training_standing(row))}</strong></p>
<form method='post' action='/sensitization-training/{row["id"]}/correct'>
<div class='grid'>
{_count_inputs()}
{_state_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الأعداد والحالة — Correct counts and state</button></form>
<form method='post' action='/sensitization-training/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sensitization_training(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sensitization_training(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sensitization-training")
        self.store.audit(contract_id, "sensitization_training", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sensitization-training")

    def sensitization_training_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sensitization_training(entry_id)
        if not row:
            return error_page(["sensitization training entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_sensitization_training(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sensitization_training_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown sensitization training action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sensitization-training")
        self.store.audit(row["contract_id"], f"sensitization_training_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sensitization-training")

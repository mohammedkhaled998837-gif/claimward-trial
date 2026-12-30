"""Regulator interactions register page (SPD Appendix B(c))."""

from __future__ import annotations

from typing import Any

from ..store_regulator_interactions import ENTRY_FIELDS, regulator_interaction_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_OUTCOME_FIELDS = (
    "outcome_state",
    "outcome",
)


def _outcome_inputs() -> str:
    return """
<div><label>حالة النتيجة Outcome state</label>
<select name='outcome_state'>
<option value=''>اختر — choose</option>
<option value='recorded'>النتيجة مسجلة — outcome recorded</option>
<option value='not_yet'>لسه مفيش نتيجة — outcome not yet</option>
</select></div>
<div><label>النتيجة Outcome</label>
<input name='outcome'></div>"""


class RegulatorInteractionsMixin(PageHost):
    def regulator_interactions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_regulator_interactions(contract_id)
        totals = self.store.regulator_interaction_totals(contract_id)
        blocks = [self._regulator_interaction_block(row) for row in rows]
        body = f"""
<h1>التفاعلات مع الجهات الرقابية — Regulator interactions</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل التفاعلات مع الجهات الرقابية: الجهة
والتواريخ والموضوعات والنتائج، ولو مفيش تفاعلات يتبلّغ
بالنفي (Appendix B(c) — report the negative if none). كل سجل
فترة تقرير واحدة: المرجع وفترة التقرير بيتكتبوا زي ما هما
ومفيش حاجة بتتخترع. حالة التفاعل صريحة من غير افتراضي:
تفاعل بجهته وتاريخه وموضوعه وحالة نتيجة صريحة — مسجلة
بنتيجتها زي ما اتكتبت، أو لسه مفيش نتيجة وبتتمسّى مستنية
النتيجة والملحق ما قالش فترة فمفيش فترة بتتخترع؛ أو نفي
من غير أي خانات جهة أو تاريخ أو موضوع أو نتيجة وبيتمسّى
النفي المتبلّغ عن الفترة زي ما الملحق بيطلب.
المصدر: World Bank SPD Small Works Appendix B(c)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Interactions with regulators: identify agency, dates,
subjects, outcomes — report the negative if none,
Appendix B(c).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>تفاعلات Interactions</th>
<th>نفي Negative</th><th>نتيجة مسجلة Outcome recorded</th>
<th>مستنية نتيجة Awaiting outcome</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["interactions"]}</td>
<td class='num'>{totals["negative"]}</td>
<td class='num'>{totals["outcome_recorded"]}</td>
<td class='num'>{totals["awaiting_outcome"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش تفاعلات جهات رقابية مسجلة — no regulator interactions recorded yet.</p>"}
<div class='card'><h2>سجل جديد — New entry</h2>
<form method='post' action='/contracts/{contract_id}/regulator-interactions'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
<div><label>حالة التفاعل Interaction state *</label>
<select name='interaction_state' required>
<option value=''>اختر — choose</option>
<option value='interaction'>فيه تفاعل — interaction</option>
<option value='negative'>مفيش تفاعلات، نفي — negative, none</option>
</select></div>
<div><label>الجهة Agency</label><input name='agency'></div>
<div><label>تاريخ التفاعل Interaction date</label>
<input name='interaction_date' type='date'></div>
<div><label>الموضوع Subject</label><input name='subject'></div>
{_outcome_inputs()}
</div>
<button>سجل — Record entry</button></form></div>"""
        return page("التفاعلات مع الجهات الرقابية", body)

    def _regulator_interaction_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(regulator_interaction_standing(row))}</strong></p>
<form method='post' action='/regulator-interactions/{row["id"]}/correct'>
<div class='grid'>
{_outcome_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة النتيجة — Correct outcome state</button></form>
<form method='post' action='/regulator-interactions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_regulator_interaction(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_regulator_interaction(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/regulator-interactions")
        self.store.audit(contract_id, "regulator_interactions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/regulator-interactions")

    def regulator_interaction_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_regulator_interaction(entry_id)
        if not row:
            return error_page(["regulator interaction entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_OUTCOME_FIELDS, "reason")}
                self.store.correct_regulator_interaction(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_regulator_interaction_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown regulator interaction action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/regulator-interactions")
        self.store.audit(row["contract_id"], f"regulator_interactions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/regulator-interactions")

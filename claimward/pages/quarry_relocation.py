"""Quarry relocation and compensation page (Appendix B(d)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_quarry_relocation import quarry_relocation_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "quarry",
    "reporting_period",
    "relocation_state",
    "details",
)
_CORRECT_FIELDS = (
    "relocation_state",
    "details",
)


def _state_inputs() -> str:
    return """
<div><label>حالة النقل والتعويض Relocation and compensation state *</label>
<select name='relocation_state' required>
<option value=''>اختر — choose</option>
<option value='completed'>اكتمل النقل والتعويض — relocation and compensation completed</option>
<option value='not_completed'>لسه ما اكتملش — not completed</option>
</select></div>
<div><label>تفاصيل الأنشطة والحالة الحالية Details of activities and current status</label>
<input name='details'></div>"""


class QuarryRelocationMixin(PageHost):
    def quarry_relocation_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_quarry_relocation(contract_id)
        totals = self.store.quarry_relocation_totals(contract_id)
        blocks = [self._quarry_relocation_block(row) for row in rows]
        body = f"""
<h1>نقل وتعويض المحاجر — Quarry relocation and compensation</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>للمحاجر، تقارير التقدم بتشمل حالة النقل والتعويض: اكتمل، أو
تفاصيل الأنشطة والحالة الحالية في فترة التقرير
(Appendix B(d)(ii)). كل سجل محجر واحد في فترة تقرير واحدة:
المرجع والمحجر وفترة التقرير بيتكتبوا زي ما هما ومفيش حاجة
بتتخترع. حالة النقل والتعويض صريحة من غير افتراضي: اكتمل من
غير نص تفاصيل وبيتمسّى اكتمل النقل والتعويض؛ أو لسه ما اكتملش
بتفاصيل الأنشطة والحالة الحالية في فترة التقرير زي ما اتكتبت
وبيتمسّى لسه ما اكتملش ضد البند والبند ما قالش فترة فمفيش
فترة بتتخترع.
المصدر: World Bank SPD Small Works Appendix B(d)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(For quarries, progress reports give the status of relocation
and compensation: completed, or details of activities and
current status in the reporting period, Appendix B(d)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اكتمل Completed</th>
<th>لسه Not completed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["completed"]}</td>
<td class='num'>{totals["not_completed"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات نقل وتعويض محاجر — no quarry relocation records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/quarry-relocation'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المحجر Quarry *</label><input name='quarry' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_state_inputs()}
</div>
<button>سجل — Record quarry relocation</button></form></div>"""
        return page("نقل وتعويض المحاجر", body)

    def _quarry_relocation_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["quarry"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(quarry_relocation_standing(row))}</strong></p>
<form method='post' action='/quarry-relocation/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الحالة — Correct state</button></form>
<form method='post' action='/quarry-relocation/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_quarry_relocation(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_quarry_relocation(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/quarry-relocation")
        self.store.audit(contract_id, "quarry_relocation", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/quarry-relocation")

    def quarry_relocation_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_quarry_relocation(entry_id)
        if not row:
            return error_page(["quarry relocation entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_quarry_relocation(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_quarry_relocation_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown quarry relocation action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/quarry-relocation")
        self.store.audit(row["contract_id"], f"quarry_relocation_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/quarry-relocation")

"""Spill clean-ups page (Appendix B(m)(v))."""

from __future__ import annotations

from typing import Any

from ..store_spill_cleanups import ENTRY_FIELDS, spill_cleanups_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _spill_inputs() -> str:
    return """
<div><label>المادة المنسكبة Material spilled *</label>
<input name='material_spilled' required></div>
<div><label>المكان Location *</label>
<input name='location' required></div>
<div><label>الكمية زي ما اتكتبت Amount as typed *</label>
<input name='amount' required></div>
<div><label>الإجراءات المتاخدة Actions taken *</label>
<input name='actions_taken' required></div>
<div><label>التخلص من المادة Material disposal *</label>
<input name='material_disposal' required></div>
<div><label>التلوث Contamination *</label>
<select name='contamination' required>
<option value=''>اختر — choose</option>
<option value='water'>تلوث مية — water contamination</option>
<option value='soil'>تلوث تربة — soil contamination</option>
<option value='water_and_soil'>مية وتربة — water and soil</option>
<option value='no_contamination'>مفيش تلوث مية أو تربة — no water or soil contamination</option>
</select></div>"""


class SpillCleanupsMixin(PageHost):
    def spill_cleanups_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_spill_cleanups(contract_id)
        totals = self.store.spill_cleanups_totals(contract_id)
        blocks = [self._spill_cleanups_block(row) for row in rows]
        body = f"""
<h1>تنظيف الانسكابات — Spill clean-ups</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتشمل، تحت إجراءات التخفيف البيئية
ومشاكلها: تنظيف الانسكابات إن وجدت: المادة المنسكبة
والمكان والكمية والإجراءات المتاخدة والتخلص من المادة
(كل الانسكابات اللي بتسبب تلوث مية أو تربة تتبلغ)
(Appendix B(m)(v)). كل سجل تنظيف انسكاب واحد: المرجع
وفترة التقرير والمادة والمكان والكمية زي ما اتكتبت
(مفيش وحدة أو تحويل بيتخترع) والإجراءات والتخلص
بيتكتبوا زي ما هما. التلوث صريح من غير افتراضي: مية،
تربة، مية وتربة، أو مفيش تلوث مية أو تربة وبيتمسّى
كده ضد البند.
المصدر: World Bank SPD Small Works Appendix B(m)(v)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under environmental mitigations
and issues, spill clean-ups, if any: material spilled,
location, amount, actions taken, material disposal
(report all spills that result in water or soil
contamination), Appendix B(m)(v).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>تلوث مية Water</th>
<th>تلوث تربة Soil</th><th>مية وتربة Water and soil</th>
<th>مفيش تلوث No contamination</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["water"]}</td>
<td class='num'>{totals["soil"]}</td>
<td class='num'>{totals["water_and_soil"]}</td>
<td class='num'>{totals["no_contamination"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات تنظيف انسكابات — no spill clean-up records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/spill-cleanups'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_spill_inputs()}
</div>
<button>سجل — Record spill clean-up</button></form></div>"""
        return page("تنظيف الانسكابات", body)

    def _spill_cleanups_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>فترة التقرير Reporting period: {esc(row["reporting_period"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(spill_cleanups_standing(row))}</strong></p>
<form method='post' action='/spill-cleanups/{row["id"]}/correct'>
<div class='grid'>
{_spill_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الانسكاب — Correct spill clean-up</button></form>
<form method='post' action='/spill-cleanups/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_spill_cleanups(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_spill_cleanups(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/spill-cleanups")
        self.store.audit(contract_id, "spill_cleanups", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/spill-cleanups")

    def spill_cleanups_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_spill_cleanups(entry_id)
        if not row:
            return error_page(["spill clean-up entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_spill_cleanups(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_spill_cleanups_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown spill clean-up action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/spill-cleanups")
        self.store.audit(row["contract_id"], f"spill_cleanups_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/spill-cleanups")

"""Sectional completion register page (SPD GCC 2.2)."""

from __future__ import annotations

from typing import Any

from ..store_sectional_completion import ENTRY_FIELDS, sectional_completion_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("completion_state", "completion_date", "certificate_reference", "reason")


class SectionalCompletionMixin(PageHost):
    def sectional_completion_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sectional_completion(contract_id)
        totals = self.store.sectional_completion_totals(contract_id)
        blocks = [self._sectional_completion_block(row) for row in rows]
        body = f"""
<h1>الإتمام القطاعي — Sectional completion</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو الإتمام القطاعي منصوص عليه في PCC، إشارات GCC للأعمال
وتاريخ الإتمام وتاريخ الإتمام المقصود بتسري على أي قسم من
الأعمال، ما عدا إشارات تاريخ الإتمام وتاريخ الإتمام المقصود
للأعمال كلها (GCC 2.2). كل سجل قسم واحد من الأعمال: اسم
القسم ونطاقه زي ما اتكتبوا، ومرجع PCC اللي منصوص فيه على
الإتمام القطاعي زي ما اتكتب من غير نص بيتخترع، وتاريخ الإتمام
المقصود الخاص بالقسم. سجل واقف باسم الأعمال كلها بيترفض
مسمّيًا GCC 2.2 لأن تواريخ الأعمال كلها هي الاستثناء المنصوص
عليه مش قسم. الإتمام مختار صراحة من غير افتراضي: اكتمل
بتاريخ إتمامه ومرجع شهادته مع بعض، أو لسه ما اكتملش من غير
خانات وبيتمسّى مستني تاريخ إتمامه الخاص. القسم المكتمل
بيتمسّى في معاده لو تاريخه في التاريخ المقصود أو قبله،
ومتأخر بعدد الأيام بالظبط لو بعده، ومفيش مبلغ تعويض بيتخترع.
المصدر: World Bank SPD Small Works GCC 2.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If sectional completion is specified in the PCC, references to
the Works, the Completion Date and the Intended Completion Date
apply to any Section of the Works, other than the whole-Works
dates, GCC 2.2.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اكتمل Completed</th>
<th>لسه ما اكتملش Not yet completed</th><th>في معاده On time</th>
<th>متأخر Late</th><th>أيام التأخير Late days</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["completed"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["on_time"]}</td>
<td class='num'>{totals["late"]}</td>
<td class='num'>{totals["late_days"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش أقسام — no sections yet.</p>"}
<div class='card'><h2>قسم جديد — New section</h2>
<form method='post' action='/contracts/{contract_id}/sectional-completion'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>اسم القسم Section name *</label><input name='section_name' required></div>
<div><label>النطاق Scope *</label><input name='scope' required></div>
<div><label>مرجع PCC PCC reference *</label>
<input name='pcc_reference' required></div>
<div><label>تاريخ الإتمام المقصود Intended Completion Date *</label>
<input name='intended_completion_date' type='date' required></div>
<div><label>الإتمام Completion *</label>
<select name='completion_state' required>
<option value=''>اختر — choose</option>
<option value='completed'>اكتمل — completed</option>
<option value='not_yet'>لسه ما اكتملش — not yet completed</option></select></div>
<div><label>تاريخ الإتمام Completion Date</label>
<input name='completion_date' type='date'></div>
<div><label>مرجع الشهادة Certificate reference</label>
<input name='certificate_reference'></div>
</div>
<button>سجل القسم — Record section</button></form></div>"""
        return page("الإتمام القطاعي", body)

    def _sectional_completion_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>قسم Section {esc(row["reference"])} — {esc(row["section_name"])}</h2>
<p>{esc(row["scope"])}<br>
مرجع PCC PCC reference: {esc(row["pcc_reference"])}<br>
المقصود Intended {esc(row["intended_completion_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(sectional_completion_standing(row))}</strong></p>
<form method='post' action='/sectional-completion/{row["id"]}/correct'>
<div class='grid'>
<div><label>الإتمام Completion *</label>
<select name='completion_state' required>
<option value=''>اختر — choose</option>
<option value='completed'>اكتمل — completed</option>
<option value='not_yet'>لسه ما اكتملش — not yet completed</option></select></div>
<div><label>تاريخ الإتمام Completion Date</label>
<input name='completion_date' type='date'></div>
<div><label>مرجع الشهادة Certificate reference</label>
<input name='certificate_reference'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الإتمام — Correct completion</button></form>
<form method='post' action='/sectional-completion/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sectional_completion(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sectional_completion(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sectional-completion")
        self.store.audit(contract_id, "sectional_completion", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sectional-completion")

    def sectional_completion_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sectional_completion(entry_id)
        if not row:
            return error_page(["sectional completion entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_sectional_completion(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sectional_completion_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown sectional completion action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sectional-completion")
        self.store.audit(row["contract_id"], f"sectional_completion_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sectional-completion")

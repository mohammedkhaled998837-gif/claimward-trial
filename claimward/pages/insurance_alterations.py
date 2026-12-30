"""Insurance alterations register page (SPD GCC 13.3)."""

from __future__ import annotations

from typing import Any

from ..store_insurance_alterations import ENTRY_FIELDS, insurance_alteration_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_APPROVAL_FIELDS = ENTRY_FIELDS[4:]


def _approval_inputs() -> str:
    return """
<div><label>حالة الاعتماد Approval state *</label>
<select name='approval_state' required>
<option value=''>اختر — choose</option>
<option value='approved'>اعتمدها مدير المشروع — approved by the Project Manager</option>
<option value='not_approved'>ما اعتمدهاش مدير المشروع — not approved</option>
<option value='not_yet'>لسه ما اتعتمدتش — not yet approved</option>
</select></div>
<div><label>مرجع القرار Decision reference</label>
<input name='decision_reference'></div>
<div><label>تاريخ القرار Decision date</label>
<input name='decision_date' type='date'></div>"""


class InsuranceAlterationsMixin(PageHost):
    def insurance_alterations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_insurance_alterations(contract_id)
        totals = self.store.insurance_alteration_totals(contract_id)
        blocks = [self._insurance_alteration_block(row) for row in rows]
        body = f"""
<h1>تعديلات شروط التأمين — Insurance alterations</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تعديلات شروط أي تأمين ما تتعملش من غير اعتماد مدير المشروع
(GCC 13.3). كل سجل تعديل واحد مقترح: مرجع البوليصة والتعديل
وتاريخه بيتكتبوا زي ما هما ومفيش حاجة بتتخترع. حالة الاعتماد
صريحة من غير افتراضي: اعتمدها مدير المشروع بمرجع الاعتماد
وتاريخه اللي مش قبل تاريخ التعديل وبتتمسّى التعديل يتعمل؛ أو
ما اعتمدهاش بمرجع القرار وتاريخه وبتتمسّى التعديل ما يتعملش؛
أو لسه ما اتعتمدتش من غير أي خانات وبتتمسّى مستنية اعتماد
مدير المشروع والتعديل ما يتعملش لسه ضد البند، والبند ما قالش
فترة للاعتماد فمفيش فترة بتتخترع.
المصدر: World Bank SPD Small Works GCC 13.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Alterations to the terms of an insurance shall not be made
without the approval of the Project Manager, GCC 13.3.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>معتمدة Approved</th>
<th>مش معتمدة Not approved</th><th>لسه Not yet approved</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["approved"]}</td>
<td class='num'>{totals["not_approved"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش تعديلات شروط تأمين مسجلة — no insurance alterations recorded yet.</p>"}
<div class='card'><h2>تعديل جديد — New alteration</h2>
<form method='post' action='/contracts/{contract_id}/insurance-alterations'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مرجع البوليصة Policy reference *</label>
<input name='policy_reference' required></div>
<div><label>التعديل Alteration *</label><input name='alteration' required></div>
<div><label>تاريخ التعديل Alteration date *</label>
<input name='alteration_date' type='date' required></div>
{_approval_inputs()}
</div>
<button>سجل — Record alteration</button></form></div>"""
        return page("تعديلات شروط التأمين", body)

    def _insurance_alteration_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["policy_reference"])}</h2>
<p>التعديل Alteration: {esc(row["alteration"])} ({esc(row["alteration_date"])})<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(insurance_alteration_standing(row))}</strong></p>
<form method='post' action='/insurance-alterations/{row["id"]}/correct'>
<div class='grid'>
{_approval_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة الاعتماد — Correct approval state</button></form>
<form method='post' action='/insurance-alterations/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_insurance_alteration(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_insurance_alteration(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/insurance-alterations")
        self.store.audit(contract_id, "insurance_alterations", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/insurance-alterations")

    def insurance_alteration_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_insurance_alteration(entry_id)
        if not row:
            return error_page(["insurance alteration entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_APPROVAL_FIELDS, "reason")}
                self.store.correct_insurance_alteration(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_insurance_alteration_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown insurance alteration action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/insurance-alterations")
        self.store.audit(row["contract_id"], f"insurance_alterations_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/insurance-alterations")

"""Ethics requirement page (Appendix A 2.1)."""

from __future__ import annotations

from typing import Any

from ..store_ethics_requirements import ENTRY_FIELDS, ethics_requirements_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _entry_inputs() -> str:
    return """
<div><label>الطرف Party *</label>
<input name='party' required></div>
<div><label>نوع الطرف Party kind *</label>
<select name='party_kind' required>
<option value=''>اختر — choose</option>
<option value='borrower'>مقترض — borrower</option>
<option value='beneficiary'>مستفيد من تمويل البنك — beneficiary of Bank financing</option>
<option value='bidder'>مقدم عرض — bidder / applicant / proposer</option>
<option value='consultant'>استشاري — consultant</option>
<option value='contractor'>مقاول — contractor</option>
<option value='supplier'>مورد — supplier</option>
<option value='subcontractor'>مقاول باطن — sub-contractor</option>
<option value='subconsultant'>استشاري باطن — sub-consultant</option>
<option value='service_provider'>مقدم خدمة — service provider</option>
<option value='agent_declared'>وكيل معلن — declared agent</option>
<option value='agent_undeclared'>وكيل غير معلن — undeclared agent</option>
<option value='personnel'>أفراد — personnel</option>
</select></div>
<div><label>المرحلة Phase *</label>
<select name='phase' required>
<option value=''>اختر — choose</option>
<option value='procurement'>عملية الشراء — procurement process</option>
<option value='selection'>الاختيار — selection</option>
<option value='contract_execution'>تنفيذ العقد — contract execution</option>
</select></div>
<div><label>الوضع Standing *</label>
<select name='standing_kind' required>
<option value=''>اختر — choose</option>
<option value='observed'>اتلاحظ الالتزام — observed</option>
<option value='concern'>فيه قلق — concern</option>
</select></div>
<div><label>بيان الالتزام Statement</label>
<input name='statement'></div>
<div><label>تفاصيل القلق Concern detail</label>
<input name='concern_detail'></div>"""


class EthicsRequirementsMixin(PageHost):
    def ethics_requirements_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_ethics_requirements(contract_id)
        totals = self.store.ethics_requirements_totals(contract_id)
        blocks = [self._ethics_requirements_block(row) for row in rows]
        body = f"""
<h1>متطلب الأخلاقيات — Ethics requirement</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>البنك بيطلب من المقترضين (بما فيهم المستفيدين من تمويل
البنك) ومقدمي العروض والاستشاريين والمقاولين والموردين
ومقاولي واستشاريي الباطن ومقدمي الخدمات وأي وكلاء (معلنين
أو غير معلنين) وأفرادهم، مراعاة أعلى معايير الأخلاقيات
أثناء عملية الشراء والاختيار وتنفيذ عقود ممولة من البنك،
والامتناع عن الغش والفساد (Appendix A 2.1). كل سجل تعهد
طرف واحد: المرجع والتاريخ والطرف بيتكتبوا زي ما هما.
نوع الطرف والمرحلة والوضع صريحين من غير افتراضي: التزام
متلاحظ ببيانه ومن غير نص قلق، أو قلق بتفاصيله ومن غير
بيان وبيتمسّى كده ضد البند، والخانات المتقاطعة بتترفض.
المصدر: World Bank SPD Small Works Appendix A 2.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Bank requires the parties named in Appendix A 2.1 to
observe the highest standard of ethics during procurement,
selection and contract execution, and refrain from Fraud
and Corruption.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>التزام متلاحظ Observed</th>
<th>قلق Concern</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["observed"]}</td>
<td class='num'>{totals["concern"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات متطلب أخلاقيات — no ethics requirement records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/ethics-requirements'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ التسجيل Recorded on *</label>
<input name='recorded_on' required></div>
{_entry_inputs()}
</div>
<button>سجل — Record ethics requirement</button></form></div>"""
        return page("متطلب الأخلاقيات", body)

    def _ethics_requirements_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>تاريخ التسجيل Recorded on: {esc(row["recorded_on"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(ethics_requirements_standing(row))}</strong></p>
<form method='post' action='/ethics-requirements/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct ethics requirement</button></form>
<form method='post' action='/ethics-requirements/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_ethics_requirements(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_ethics_requirements(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/ethics-requirements")
        self.store.audit(contract_id, "ethics_requirements", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/ethics-requirements")

    def ethics_requirements_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_ethics_requirements(entry_id)
        if not row:
            return error_page(["ethics requirement entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_ethics_requirements(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_ethics_requirements_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown ethics requirement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/ethics-requirements")
        self.store.audit(row["contract_id"], f"ethics_requirements_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/ethics-requirements")

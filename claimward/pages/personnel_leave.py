"""Personnel leave register page (SPD GCC 9.4.7)."""

from __future__ import annotations

from typing import Any

from ..store_personnel_leave import ENTRY_FIELDS, LEAVE_BASES, LEAVE_TYPES, personnel_leave_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class PersonnelLeaveMixin(PageHost):
    def personnel_leave_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_personnel_leave(contract_id)
        totals = self.store.personnel_leave_totals(contract_id)
        blocks = [self._leave_block(row) for row in rows]
        body = f"""
<h1>إجازات الأفراد — Personnel leave</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول في كل تعاملاته مع أفراد المقاول يراعي كل الأعياد
المعترف بها والعطلات الرسمية والعادات الدينية أو غيرها وكل
القوانين واللوائح المحلية الخاصة بتشغيل العمالة، ويوفر لأفراد
المقاول إجازة سنوية ومرضية ووضع وعائلية زي ما القوانين المعمول
بها تتطلب أو زي ما المواصفات تنص. نوع الإجازة وأساسها بيتختاروا
صراحة من غير افتراضي، ومرجع الأساس والأعياد والعادات المراعاة
بيتكتبوا زي ما هم ومفيش قانون بيتخترع، والمأخوذ فوق المستحق
بيترفض مسمّيًا GCC 9.4.7 والباقي بيتحسب والمنتهية بتتمسّى.
المصدر: World Bank SPD Small Works GCC 9.4.7
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall pay due regard to recognized festivals,
official holidays, religious or other customs and local labor
laws, and shall provide annual holiday and sick, maternity and
family leave as required by applicable laws or as stated in the
Specification, GCC 9.4.7.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>سنوية Annual</th>
<th>مرضية Sick</th><th>وضع Maternity</th><th>عائلية Family</th>
<th>مستحق Entitlement days</th><th>مأخوذ Taken days</th>
<th>باقي Remaining days</th><th>خلصت Exhausted</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["annual"]}</td>
<td class='num'>{totals["sick"]}</td>
<td class='num'>{totals["maternity"]}</td>
<td class='num'>{totals["family"]}</td>
<td class='num'>{esc(totals["entitlement_days"])}</td>
<td class='num'>{esc(totals["taken_days"])}</td>
<td class='num'>{esc(totals["remaining_days"])}</td>
<td class='num'>{totals["exhausted"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش إجازات — no personnel leave yet.</p>"}
<div class='card'><h2>إجازة جديدة — New leave entitlement</h2>
<form method='post' action='/contracts/{contract_id}/personnel-leave'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>اسم الشخص Person name *</label><input name='person_name' required></div>
<div><label>نوع الإجازة Leave type *</label>
<select name='leave_type' required>
<option value=''>اختر — choose</option>{_options(LEAVE_TYPES)}
</select></div>
<div><label>الأساس Basis *</label>
<select name='basis' required>
<option value=''>اختر — choose</option>{_options(LEAVE_BASES)}
</select></div>
<div><label>مرجع الأساس Basis reference *</label>
<input name='basis_reference' required></div>
<div><label>الأعياد والعادات المراعاة Festivals/customs regarded *</label>
<input name='festival_custom' required></div>
<div><label>بداية الفترة Period start *</label>
<input name='period_start' type='date' required></div>
<div><label>نهاية الفترة Period end *</label>
<input name='period_end' type='date' required></div>
<div><label>أيام الاستحقاق Entitlement days *</label>
<input name='entitlement_days' required></div>
<div><label>الأيام المأخوذة Taken days *</label>
<input name='taken_days' required></div>
</div>
<button>سجل — Record leave</button></form></div>"""
        return page("إجازات الأفراد", body)

    def _leave_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["person_name"])}</h2>
<p>{esc(LEAVE_TYPES.get(row["leave_type"], row["leave_type"]))} |
{esc(LEAVE_BASES.get(row["basis"], row["basis"]))}<br>
مرجع الأساس Basis reference: {esc(row["basis_reference"])}<br>
الأعياد والعادات Festivals/customs: {esc(row["festival_custom"])}<br>
من From: {esc(row["period_start"])} | إلى To: {esc(row["period_end"])}<br>
مستحق Entitlement: {esc(row["entitlement_days"])} |
مأخوذ Taken: {esc(row["taken_days"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(personnel_leave_standing(row))}</strong></p>
<form method='post' action='/personnel-leave/{row["id"]}/correct'>
<div class='grid'>
<div><label>الأيام المأخوذة Taken days *</label>
<input name='taken_days' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المأخوذ — Correct taken days</button></form>
<form method='post' action='/personnel-leave/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_personnel_leave(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_personnel_leave(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/personnel-leave")
        self.store.audit(contract_id, "personnel_leave", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/personnel-leave")

    def personnel_leave_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_personnel_leave(entry_id)
        if not row:
            return error_page(["personnel leave entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("taken_days", "reason")}
                self.store.correct_personnel_leave(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_personnel_leave_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown personnel leave action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/personnel-leave")
        self.store.audit(row["contract_id"], f"personnel_leave_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/personnel-leave")

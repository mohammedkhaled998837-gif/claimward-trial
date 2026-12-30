"""Rate adjustment cap register page (SPD GCC 41.1)."""

from __future__ import annotations

from typing import Any

from ..store_rate_adjustment_cap import ENTRY_FIELDS, rate_adjustment_cap_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_APPROVAL_FIELDS = ENTRY_FIELDS[6:]


def _approval_inputs() -> str:
    return """
<div><label>حالة موافقة صاحب العمل Employer approval state *</label>
<select name='approval_state' required>
<option value=''>اختر — choose</option>
<option value='approved'>موافقة مسبقة — approved (prior)</option>
<option value='not_approved'>مش موافق — not approved</option>
<option value='not_yet'>لسه — not yet</option>
</select></div>
<div><label>مرجع الموافقة/القرار Approval/decision reference</label>
<input name='approval_reference'></div>
<div><label>تاريخ الموافقة/القرار Approval/decision date</label>
<input name='approval_date' type='date'></div>"""


class RateAdjustmentCapMixin(PageHost):
    def rate_adjustment_cap_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_rate_adjustment_cap(contract_id)
        totals = self.store.rate_adjustment_cap_totals(contract_id)
        blocks = [self._rate_adjustment_cap_block(row) for row in rows]
        body = f"""
<h1>سقف تعديل الفئات — Rate adjustment cap</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مدير المشروع ما يعدّلش الفئات بسبب تغيير الكميات لو ده هيزوّد
سعر العقد الأولي أكتر من 15%، إلا بموافقة مسبقة من صاحب العمل.
كل سجل تعديل واحد: البند وتاريخ التعديل زي ما اتكتبوا، وسعر
العقد الأولي وسعر العقد بعد التعديل Decimal موجب بعملة مسماة،
ونسبة التجاوز بتتحسب بالظبط. حالة موافقة صاحب العمل صريحة من
غير افتراضي (موافقة مسبقة بمرجعها وتاريخها اللي مش بعد تاريخ
التعديل، أو مش موافق بمرجع القرار وتاريخه، أو لسه من غير
خانات). اللي تجاوزه 15% أو أقل جوه السقف، واللي فوق 15%
بموافقة مسبقة مسمّى مسموح بيها، واللي فوقها من غيرها مسمّى
ما يتعدّلش إلا بموافقة مسبقة. تصحيح حالة الموافقة وإلغاء
واسترجاع بسبب والتاريخ محفوظ.
المصدر: World Bank SPD Small Works GCC 41.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Project Manager shall not adjust rates from changes in
quantities if thereby the Initial Contract Price is exceeded
by more than 15 percent, except with the prior approval of
the Employer, GCC 41.1.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>جوه السقف Within cap</th>
<th>فوق السقف Over cap</th><th>موافقة Approved</th>
<th>مش موافق Not approved</th><th>لسه Not yet</th>
<th>فوق من غير موافقة Over without approval</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["within_cap"]}</td>
<td class='num'>{totals["over_cap"]}</td>
<td class='num'>{totals["approved"]}</td>
<td class='num'>{totals["not_approved"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["over_without_approval"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش تعديلات — no adjustments yet.</p>"}
<div class='card'><h2>تعديل جديد — New adjustment</h2>
<form method='post' action='/contracts/{contract_id}/rate-adjustment-cap'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>البند BOQ item *</label>
<input name='item' required></div>
<div><label>تاريخ التعديل Adjustment date *</label>
<input name='adjustment_date' type='date' required></div>
<div><label>سعر العقد الأولي Initial Contract Price *</label>
<input name='initial_price' required></div>
<div><label>سعر العقد بعد التعديل Contract Price after adjustment *</label>
<input name='adjusted_price' required></div>
<div><label>العملة Currency *</label>
<input name='currency' required></div>
{_approval_inputs()}
</div>
<button>سجل — Record adjustment</button></form></div>"""
        return page("سقف تعديل الفئات", body)

    def _rate_adjustment_cap_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["item"])}</h2>
<p>تاريخ التعديل Adjusted: {esc(row["adjustment_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(rate_adjustment_cap_standing(row))}</strong></p>
<form method='post' action='/rate-adjustment-cap/{row["id"]}/correct'>
<div class='grid'>
{_approval_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الموافقة — Correct approval</button></form>
<form method='post' action='/rate-adjustment-cap/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_rate_adjustment_cap(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_rate_adjustment_cap(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/rate-adjustment-cap")
        self.store.audit(contract_id, "rate_adjustment_cap", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/rate-adjustment-cap")

    def rate_adjustment_cap_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_rate_adjustment_cap(entry_id)
        if not row:
            return error_page(["rate adjustment cap entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_APPROVAL_FIELDS, "reason")}
                self.store.correct_rate_adjustment_cap(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_rate_adjustment_cap_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown rate adjustment cap action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/rate-adjustment-cap")
        self.store.audit(row["contract_id"], f"rate_adjustment_cap_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/rate-adjustment-cap")

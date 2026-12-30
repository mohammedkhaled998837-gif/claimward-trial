"""Bid security / bid-securing declaration page (ITB 19)."""

from __future__ import annotations

from typing import Any

from ..store_bid_securities import bid_securities_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "furnished_on",
    "bidder",
    "instrument",
    "form_basis",
    "security_form",
    "amount",
    "currency",
    "issuer",
    "valid_until",
    "outcome",
    "held_basis",
    "returned_on",
    "return_basis",
    "forfeit_ground",
    "forfeit_detail",
)
_CORRECT_FIELDS = _FIELDS[2:]


def _entry_inputs() -> str:
    return """
<div><label>مقدم العرض Bidder *</label>
<input name='bidder' required></div>
<div><label>الأداة Instrument *</label>
<select name='instrument' required>
<option value=''>اختر — choose</option>
<option value='bid_securing_declaration'>إقرار ضمان عطاء — Bid-Securing Declaration</option>
<option value='bid_security'>ضمان عطاء — Bid Security</option>
</select></div>
<div><label>أساس نموذج الإقرار Declaration form basis</label>
<input name='form_basis'></div>
<div><label>صورة الضمان Security form</label>
<select name='security_form'>
<option value=''>اختر — choose</option>
<option value='unconditional_guarantee'>ضمان غير مشروط — unconditional guarantee</option>
<option value='irrevocable_letter_of_credit'>اعتماد مستندي غير قابل للإلغاء — irrevocable letter of credit</option>
<option value='cashiers_or_certified_check'>شيك مصرفي/معتمد — cashier's or certified check</option>
<option value='other_bds_security'>ضمان آخر في BDS — other security specified in the BDS</option>
</select></div>
<div><label>المبلغ Amount</label><input name='amount'></div>
<div><label>العملة Currency</label><input name='currency'></div>
<div><label>المُصدِر Issuer</label><input name='issuer'></div>
<div><label>صالح لحد Valid until</label><input name='valid_until'></div>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>
<option value='held'>محتجَز — held</option>
<option value='returned'>اترجّع — returned</option>
<option value='forfeited'>اتصادر — forfeited</option>
</select></div>
<div><label>أساس الاحتجاز Held basis</label>
<input name='held_basis'></div>
<div><label>تاريخ الرجوع Returned on</label>
<input name='returned_on'></div>
<div><label>أساس الرجوع Return basis</label>
<input name='return_basis'></div>
<div><label>سبب المصادرة Forfeit ground</label>
<select name='forfeit_ground'>
<option value=''>اختر — choose</option>
<option value='withdrawn_before_validity_expiry'>سحب العرض قبل انتهاء صلاحيته — withdrew Bid before validity expiry</option>
<option value='failed_to_sign'>ما وقّعش العقد — failed to sign the Contract</option>
<option value='failed_to_furnish_performance'>ما قدّمش ضمان الأداء — failed to furnish Performance Security</option>
</select></div>
<div><label>تفاصيل المصادرة Forfeit detail</label>
<input name='forfeit_detail'></div>"""


class BidSecuritiesMixin(PageHost):
    def bid_securities_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_bid_securities(contract_id)
        totals = self.store.bid_securities_totals(contract_id)
        blocks = [self._bid_securities_block(row) for row in rows]
        body = f"""
<h1>ضمان العطاء — Bid security</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مقدم العرض بيقدّم مع الجزء الفني من عرضه إقرار ضمان
عطاء (نموذج القسم الرابع) أو ضمان عطاء بالمبلغ والعملة
المحددين في BDS، زي ما BDS بيحدد (ITB 19.1/19.2). ضمان
العطاء ضمان عند الطلب: ضمان غير مشروط من بنك أو مؤسسة
مالية غير مصرفية، أو اعتماد مستندي غير قابل للإلغاء،
أو شيك مصرفي/معتمد، أو ضمان آخر محدد في BDS
(ITB 19.3)، وصالح 28 يوم بعد انتهاء صلاحية العرض —
بيتسجل زي ما اتكتب ومبيتحسبش. بيترجّع بأسرع ما يمكن
لما مقدم العرض الناجح يوقّع العقد ويقدّم ضمان الأداء
(والبيئي/الاجتماعي لو مطلوب) (ITB 19.5/19.6)، وممكن
يتصادر لو مقدم العرض سحب عرضه قبل انتهاء صلاحيته أو
الناجح ما وقّعش العقد أو ما قدّمش الضمان (ITB 19.7).
كل سجل أداة واحدة من مقدم عرض واحد: المرجع والتاريخ
ومقدم العرض بيتكتبوا زي ما هما. الأداة وصورة الضمان
والنتيجة صريحين من غير افتراضي، والخانات المتقاطعة
بتترفض، والإقرار ما بيتصادرش.
المصدر: World Bank SPD Small Works ITB 19
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Bidder furnishes a Bid-Securing Declaration or a
Bid Security as specified in the BDS; the security is
returned after signing and furnishing Performance
Security, and may be forfeited on the ITB 19.7 grounds.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>إقرار Declaration</th>
<th>ضمان Security</th><th>محتجَز Held</th>
<th>اترجّع Returned</th><th>اتصادر Forfeited</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["declaration"]}</td>
<td class='num'>{totals["security"]}</td>
<td class='num'>{totals["held"]}</td>
<td class='num'>{totals["returned"]}</td>
<td class='num'>{totals["forfeited"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات ضمان عطاء — no bid security records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/bid-securities'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ التقديم Furnished on *</label>
<input name='furnished_on' required></div>
{_entry_inputs()}
</div>
<button>سجل — Record bid security</button></form></div>"""
        return page("ضمان العطاء", body)

    def _bid_securities_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>تاريخ التقديم Furnished on: {esc(row["furnished_on"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(bid_securities_standing(row))}</strong></p>
<form method='post' action='/bid-securities/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct bid security</button></form>
<form method='post' action='/bid-securities/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_bid_securities(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_bid_securities(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bid-securities")
        self.store.audit(contract_id, "bid_securities", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/bid-securities")

    def bid_securities_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_bid_securities(entry_id)
        if not row:
            return error_page(["bid security entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_bid_securities(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_bid_securities_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown bid security action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/bid-securities")
        self.store.audit(row["contract_id"], f"bid_securities_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/bid-securities")

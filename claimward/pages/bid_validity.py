"""Bid validity page (ITB 18)."""

from __future__ import annotations

from typing import Any

from ..store_bid_validity import bid_validity_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "recorded_on",
    "bidder",
    "valid_until",
    "standing_kind",
    "valid_basis",
    "rejection_basis",
    "extension_kind",
    "extension_detail",
    "extended_until",
    "security_standing",
    "security_extended_until",
    "no_security_basis",
)
_CORRECT_FIELDS = _FIELDS[2:]


def _entry_inputs() -> str:
    return """
<div><label>مقدم العرض Bidder *</label>
<input name='bidder' required></div>
<div><label>صالح لحد Valid until *</label>
<input name='valid_until' required></div>
<div><label>الوضع Standing *</label>
<select name='standing_kind' required>
<option value=''>اختر — choose</option>
<option value='valid'>صالح — valid</option>
<option value='nonresponsive'>غير مستجيب — nonresponsive</option>
</select></div>
<div><label>أساس الصلاحية Valid basis</label>
<input name='valid_basis'></div>
<div><label>أساس الرفض Rejection basis</label>
<input name='rejection_basis'></div>
<div><label>التمديد Extension *</label>
<select name='extension_kind' required>
<option value=''>اختر — choose</option>
<option value='not_requested'>ما اتطلبش — not requested</option>
<option value='granted'>اتمنح — granted</option>
<option value='refused'>اترفض — refused</option>
</select></div>
<div><label>تفاصيل التمديد Extension detail *</label>
<input name='extension_detail' required></div>
<div><label>ممدود لحد Extended until</label>
<input name='extended_until'></div>
<div><label>وضع الضمان Security standing</label>
<select name='security_standing'>
<option value=''>اختر — choose</option>
<option value='security_extended'>الضمان اتمدد — security extended</option>
<option value='no_security_requested'>مفيش ضمان مطلوب — no security requested</option>
</select></div>
<div><label>الضمان ممدود لحد Security extended until</label>
<input name='security_extended_until'></div>
<div><label>أساس مفيش ضمان No-security basis</label>
<input name='no_security_basis'></div>"""


class BidValidityMixin(PageHost):
    def bid_validity_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_bid_validity(contract_id)
        totals = self.store.bid_validity_totals(contract_id)
        blocks = [self._bid_validity_block(row) for row in rows]
        body = f"""
<h1>صلاحية العطاء — Bid validity</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>العطاءات بتفضل صالحة لحد التاريخ المحدد في BDS أو أي
تاريخ ممدود متعدل حسب ITB 8، والعطاء اللي مش صالح لحد
التاريخ ده بيترفض كغير مستجيب (ITB 18.1). في ظروف
استثنائية وقبل الانتهاء، صاحب الشغل ممكن يطلب كتابةً
تمديد الصلاحية؛ ولو ضمان عطاء مطلوب حسب ITB 19 بيتمدد
كمان 28 يوم بعد تاريخ الصلاحية الممدود (بيتسجل زي ما
اتكتب ومابيتحسبش). مقدم العرض ممكن يرفض الطلب من غير
ما يخسر ضمان العطاء (without forfeiting its Bid
Security)، والمنح ما بيسمحش بتعديل العطاء إلا حسب
ITB 18.3 ‏(ITB 18.2). كل سجل صلاحية مقدم عرض واحد:
المرجع والتاريخ ومقدم العرض وتاريخ الصلاحية بيتكتبوا
زي ما هما. الوضع والتمديد صريحين من غير افتراضي،
والخانات المتقاطعة بتترفض.
المصدر: World Bank SPD Small Works ITB 18
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Bids remain valid until the BDS date or any extended
date; a Bidder may refuse an extension request without
forfeiting its Bid Security.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>صالح Valid</th>
<th>غير مستجيب Nonresponsive</th><th>ما اتطلبش Not requested</th>
<th>اتمنح Granted</th><th>اترفض Refused</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["valid"]}</td>
<td class='num'>{totals["nonresponsive"]}</td>
<td class='num'>{totals["not_requested"]}</td>
<td class='num'>{totals["granted"]}</td>
<td class='num'>{totals["refused"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات صلاحية عطاء — no bid validity records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/bid-validity'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ التسجيل Recorded on *</label>
<input name='recorded_on' required></div>
{_entry_inputs()}
</div>
<button>سجل — Record bid validity</button></form></div>"""
        return page("صلاحية العطاء", body)

    def _bid_validity_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>تاريخ التسجيل Recorded on: {esc(row["recorded_on"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(bid_validity_standing(row))}</strong></p>
<form method='post' action='/bid-validity/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct bid validity</button></form>
<form method='post' action='/bid-validity/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_bid_validity(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_bid_validity(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bid-validity")
        self.store.audit(contract_id, "bid_validity", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/bid-validity")

    def bid_validity_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_bid_validity(entry_id)
        if not row:
            return error_page(["bid validity entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_bid_validity(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_bid_validity_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown bid validity action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/bid-validity")
        self.store.audit(row["contract_id"], f"bid_validity_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/bid-validity")

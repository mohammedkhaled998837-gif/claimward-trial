"""Bid exchange rates register page (SPD GCC 48.1)."""

from __future__ import annotations

from typing import Any

from ..money import parse_decimal
from ..store_bid_exchange_rates import ENTRY_FIELDS, RATE_BASES, rate_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class BidExchangeRatesMixin(PageHost):
    def bid_exchange_rates_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_bid_exchange_rates(contract_id)
        totals = self.store.bid_exchange_rate_totals(contract_id)
        conversion = ""
        amount_raw = (query.get("amount") or "").strip()
        currency_raw = (query.get("currency") or "").strip()
        if amount_raw or currency_raw:
            try:
                if not currency_raw:
                    raise ValueError("currency is required — refused, nothing converted")
                amount = parse_decimal(amount_raw, "amount")
                result = self.store.convert_bid_exchange(contract_id, currency_raw, amount)
                conversion = (
                    f"<div class='card'><h2>التحويل — Conversion</h2>"
                    f"<p><strong>{esc(result['standing'])}</strong></p></div>"
                )
            except ValueError as exc:
                conversion = f"<div class='card'><h2>التحويل — Conversion</h2><p>{esc(str(exc))}</p></div>"
        blocks = [self._rate_block(row) for row in rows]
        currencies = ", ".join(totals["currencies"]) or "لسه مفيش — none yet"
        body = f"""
<h1>أسعار صرف العطاء — Bid exchange rates</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو الدفع بعملات غير عملة بلد صاحب العمل المحددة في
الشروط الخاصة، أسعار الصرف المستخدمة في حساب المبالغ
المستحقة هي الأسعار المذكورة في عطاء المقاول (GCC 48.1).
سجّل كل عملة دفع بسعرها في العطاء واتجاهه المختار صراحة
ومرجع العطاء وتاريخه؛ سعر واحد واقف لكل عملة، والتحويل
بيستخدم سعر العطاء وبيتمسّى ببنده، والعملة اللي مش
متسجلة بتترفض مسمّاة ومفيش سعر بيتخترع.
المصدر: World Bank SPD Small Works GCC 48.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Where payments are made in currencies other than the
currency of the Employer's country specified in the PCC, the
exchange rates used for calculating the amounts to be paid
shall be the exchange rates stated in the Contractor's Bid.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>العملات Currencies</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td>{esc(currencies)}</td></tr></table></div>
{conversion}
<div class='card'><h2>تحويل بسعر العطاء — Convert at the bid rate</h2>
<form method='get' action='/contracts/{contract_id}/bid-exchange-rates'>
<div class='grid'>
<div><label>المبلغ Amount *</label><input name='amount' required></div>
<div><label>عملة الدفع Payment currency *</label>
<input name='currency' required></div>
</div>
<button>حوّل — Convert</button></form></div>
{"".join(blocks) or "<p>لسه مفيش أسعار صرف — no bid exchange rates yet.</p>"}
<div class='card'><h2>سعر صرف عطاء جديد — New bid exchange rate</h2>
<form method='post' action='/contracts/{contract_id}/bid-exchange-rates'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>عملة الدفع Payment currency *</label>
<input name='payment_currency' required></div>
<div><label>عملة بلد صاحب العمل Employer-country currency (PCC) *</label>
<input name='employer_currency' required></div>
<div><label>سعر العطاء Bid rate *</label><input name='rate' required></div>
<div><label>اتجاه السعر Rate basis *</label>
<select name='rate_basis' required>
<option value=''>اختر — choose</option>{_options(RATE_BASES)}
</select></div>
<div><label>مرجع العطاء Bid reference *</label>
<input name='bid_reference' required></div>
<div><label>تاريخ العطاء Bid date *</label>
<input name='bid_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<button>سجل السعر — Record bid exchange rate</button></form></div>"""
        return page("أسعار صرف العطاء", body)

    def _rate_block(self, row: dict[str, Any]) -> str:
        return f"""
<div class='card'><h2>سعر صرف Bid rate {esc(row["reference"])}</h2>
<p>{esc(row["payment_currency"])} / {esc(row["employer_currency"])}<br>
السعر Rate: {esc(row["rate"])} ({esc(RATE_BASES[row["rate_basis"]])})<br>
العطاء Bid: {esc(row["bid_reference"])} | {esc(row["bid_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(rate_standing(row))}</strong></p>
<form method='post' action='/bid-exchange-rates/{row["id"]}/correct'>
<div class='grid'>
<div><label>سعر العطاء Bid rate *</label>
<input name='rate' value='{esc(row["rate"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السعر — Correct rate</button></form>
{entry_card_tail("bid-exchange-rates", row, [], "الغِ السجل بسبب — Cancel entry", "استرجع السجل بسبب — Restore entry")}"""

    def create_bid_exchange_rate(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_bid_exchange_rate(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bid-exchange-rates")
        self.store.audit(contract_id, "bid_exchange_rate", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/bid-exchange-rates")

    def bid_exchange_rate_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_bid_exchange_rate(entry_id)
        if not row:
            return error_page(["bid exchange rate entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("rate", "reason")}
                self.store.correct_bid_exchange_rate(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_bid_exchange_rate_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown bid exchange rate action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/bid-exchange-rates")
        self.store.audit(row["contract_id"], f"bid_exchange_rate_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/bid-exchange-rates")

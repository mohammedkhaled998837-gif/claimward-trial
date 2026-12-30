"""Contract exchange rates register page (SPD GCC 43.1)."""

from __future__ import annotations

from typing import Any

from ..store_contract_exchange_rates import ENTRY_FIELDS, contract_exchange_rate_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class ContractExchangeRatesMixin(PageHost):
    def contract_exchange_rates_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_contract_exchange_rates(contract_id)
        totals = self.store.contract_exchange_rate_totals(contract_id)
        blocks = [self._contract_exchange_rate_block(row) for row in rows]
        body = f"""
<h1>أسعار صرف العقد — Contract exchange rates</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>توقع التدفق النقدي المحدّث بيضم عملات العقد المختلفة محولة
بأسعار صرف العقد (GCC 43.1). كل سجل سعر صرف واحد مكتوب في
العقد: العملتين مكتوبين صراحة ومختلفتين، والسعر رقم موجب،
واتجاهه مختار صراحة من غير تخمين، ومرجع مصدره في العقد
وتاريخه. سعر واقف واحد لكل زوج عملات؛ التاني الواقف لنفس
الزوج ولو معكوس بيترفض باسمه. التصحيح والإلغاء والاسترجاع
بسبب مكتوب والتاريخ محفوظ. توقع بعملة تانية بيتحول لعملة
العقد بالسعر الواقف وبيتقارن بالمعتمد فعليًا، ولو مفيش سعر
مسجل للزوج بيتمسى مش متحول ومفيش سعر بيتخترع. دي أسعار
العقد لتحويل التوقعات، مش أسعار العطاء في GCC 48.1.
المصدر: World Bank SPD Small Works GCC 43.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Updated cash flow forecast includes the Contract's different
currencies converted as necessary using the Contract exchange
rates, GCC 43.1; one standing rate per currency pair, direction
chosen explicitly, no rate invented.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أزواج العملات Currency pairs</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td>{esc(", ".join(totals["pairs"]))}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش أسعار صرف عقد مسجلة — no Contract exchange rates recorded yet.</p>"}
<div class='card'><h2>سعر جديد — New rate</h2>
<form method='post' action='/contracts/{contract_id}/contract-exchange-rates'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>من عملة From currency *</label><input name='from_currency' required></div>
<div><label>إلى عملة To currency *</label><input name='to_currency' required></div>
<div><label>السعر Rate *</label><input name='rate' required inputmode='decimal'></div>
<div><label>اتجاه السعر Rate basis *</label>
<select name='rate_basis' required>
<option value=''>اختر — choose</option>
<option value='to_per_from'>وحدات عملة الوصول لكل وحدة بداية — to-currency units per 1 from-currency unit</option>
<option value='from_per_to'>وحدات عملة البداية لكل وحدة وصول — from-currency units per 1 to-currency unit</option>
</select></div>
<div><label>مرجع المصدر في العقد Source reference *</label>
<input name='source_reference' required></div>
<div><label>تاريخ السعر Rate date *</label>
<input name='rate_date' type='date' required></div>
</div>
<button>سجل — Record rate</button></form></div>"""
        return page("أسعار صرف العقد", body)

    def _contract_exchange_rate_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["from_currency"])} / {esc(row["to_currency"])}</h2>
<p>السعر Rate: {esc(row["rate"])} ({esc(row["rate_basis"])})<br>
المصدر Source: {esc(row["source_reference"])} ({esc(row["rate_date"])})<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(contract_exchange_rate_standing(row))}</strong></p>
<form method='post' action='/contract-exchange-rates/{row["id"]}/correct'>
<div class='grid'>
<div><label>السعر المصحح Corrected rate *</label>
<input name='rate' required inputmode='decimal'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السعر — Correct rate</button></form>
<form method='post' action='/contract-exchange-rates/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_contract_exchange_rate(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_contract_exchange_rate(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/contract-exchange-rates")
        self.store.audit(contract_id, "contract_exchange_rates", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/contract-exchange-rates")

    def contract_exchange_rate_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_contract_exchange_rate(entry_id)
        if not row:
            return error_page(["contract exchange rate entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("rate", "reason")}
                self.store.correct_contract_exchange_rate(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_contract_exchange_rate_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown contract exchange rate action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/contract-exchange-rates")
        self.store.audit(row["contract_id"], f"contract_exchange_rates_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/contract-exchange-rates")

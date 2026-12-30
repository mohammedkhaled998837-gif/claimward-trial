"""Commission disclosure register page (SPD GCC 25.2)."""

from __future__ import annotations

from typing import Any

from ..store_commissions import ENTRY_FIELDS, KINDS, PAYMENT_STATES, STAGES, commission_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


class CommissionsMixin(PageHost):
    def commissions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_commissions(contract_id)
        totals = self.store.commission_totals(contract_id)
        money_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td>{esc(PAYMENT_STATES[state])}</td>"
            f"<td class='num'>{esc(str(amount))}</td></tr>"
            for (currency, state), amount in sorted(totals["by_currency_state"].items())
        )
        blocks = [self._commission_block(row) for row in rows]
        body = f"""
<h1>إفصاح العمولات — Commission disclosure</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>صاحب العمل بيطلب من المقاول يفصح عن أي عمولات أو أتعاب
اتدفعت أو لسه هتتدفع لوكلاء أو أي طرف تاني بخصوص عملية
العطاء أو تنفيذ العقد، والإفصاح لازم يشمل على الأقل اسم
وعنوان الوكيل أو الطرف التاني، والمبلغ والعملة، وغرض
العمولة أو الإكرامية أو الأتعاب (GCC 25.2؛ و25.1 الالتزام
بإرشادات البنك لمكافحة الفساد وإطار العقوبات). سجّل كل
إفصاح هنا بنوعه ومرحلته وحالة دفعه مختارين صراحة من غير
افتراضي، واسم الوكيل وعنوانه والمبلغ بعملته المسماة والغرض
وتاريخ الإفصاح؛ اللي اتدفع بتاريخ دفعه، واللي لسه هيتدفع
سجّل دفعه لما يحصل. المجاميع بالعملة وحالة الدفع لوحدها،
والعملات مش بتتخلط ولا بتتحول.
المصدر: World Bank SPD Small Works GCC 25.1–25.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Disclose commissions or fees paid or to be paid to agents
or any other party re the bidding process or execution,
with name, address, amount, currency and purpose.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>عطاء Bidding</th>
<th>تنفيذ Execution</th><th>اتدفعت Paid</th>
<th>لسه هتتدفع To be paid</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["bidding"]}</td>
<td class='num'>{totals["execution"]}</td>
<td class='num'>{totals["paid"]}</td>
<td class='num'>{totals["to_be_paid"]}</td></tr></table>
<table><tr><th>العملة Currency</th><th>حالة الدفع Payment state</th>
<th>المبلغ Amount</th></tr>{money_rows}</table></div>
{"".join(blocks) or "<p>لسه مفيش إفصاحات — no disclosures yet.</p>"}
<div class='card'><h2>إفصاح جديد — New disclosure</h2>
<form method='post' action='/contracts/{contract_id}/commissions'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='commission'>عمولة — commission</option>
<option value='gratuity'>إكرامية — gratuity</option>
<option value='fee'>أتعاب — fee</option>
</select></div>
<div><label>المرحلة Stage *</label>
<select name='stage' required>
<option value=''>اختر — choose</option>
<option value='bidding'>عملية العطاء — bidding process</option>
<option value='execution'>تنفيذ العقد — execution</option>
</select></div>
<div><label>اسم الوكيل/الطرف Agent name *</label><input name='agent_name' required></div>
<div><label>عنوان الوكيل/الطرف Agent address *</label><input name='agent_address' required></div>
<div><label>المبلغ Amount *</label><input name='amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>حالة الدفع Payment state *</label>
<select name='payment_state' required>
<option value=''>اختر — choose</option>
<option value='paid'>اتدفعت — paid</option>
<option value='to_be_paid'>لسه هتتدفع — to be paid</option>
</select></div>
<div><label>تاريخ الدفع Paid date (لو اتدفعت)</label>
<input name='paid_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>تاريخ الإفصاح Disclosed *</label>
<input name='disclosed_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>الغرض Purpose *</label>
<textarea name='purpose' rows='3' required></textarea>
<button>سجل الإفصاح — Record disclosure</button></form></div>"""
        return page("إفصاح العمولات", body)

    def _commission_block(self, row: dict[str, Any]) -> str:
        forms = []
        if row["payment_state"] == "paid":
            forms.append(f"""
<form method='post' action='/commissions/{row["id"]}/withdraw-paid'>
<input name='reason' placeholder='سبب سحب الدفع Reason' required>
<button class='secondary'>اسحب الدفع بسبب — Withdraw payment</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/commissions/{row["id"]}/record-paid'>
<label>تاريخ الدفع Paid date *</label>
<input name='paid_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل الدفع — Record payment</button></form>""")
        forms.append(f"""
<form method='post' action='/commissions/{row["id"]}/correct'>
<div class='grid'>
<div><label>اسم الوكيل Agent name *</label>
<input name='agent_name' value='{esc(row["agent_name"])}' required></div>
<div><label>العنوان Address *</label>
<input name='agent_address' value='{esc(row["agent_address"])}' required></div>
<div><label>الغرض Purpose *</label>
<input name='purpose' value='{esc(row["purpose"])}' required></div>
<div><label>المبلغ Amount *</label>
<input name='amount' value='{esc(row["amount"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الإفصاح — Correct disclosure</button></form>""")
        return f"""
<div class='card'><h2>إفصاح Disclosure {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(STAGES[row["stage"]])} |
{esc(row["agent_name"])}, {esc(row["agent_address"])}<br>
المبلغ Amount: <strong>{esc(row["amount"])} {esc(row["currency"])}</strong> |
{esc(PAYMENT_STATES[row["payment_state"]])}
{f" {esc(row['paid_date'])}" if row["paid_date"] else ""}<br>
الغرض Purpose: {esc(row["purpose"])}<br>
اتُفصح Disclosed: {esc(row["disclosed_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(commission_standing(row))}</strong></p>
{entry_card_tail("commissions", row, forms, "الغِ الإفصاح بسبب — Cancel entry", "استرجع الإفصاح بسبب — Restore entry")}"""

    def create_commission(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_commission(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/commissions")
        self.store.audit(contract_id, "commission", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/commissions")

    def commission_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_commission(entry_id)
        if not row:
            return error_page(["commission entry not found"], status=404)
        try:
            if action == "record-paid":
                self.store.record_commission_paid(entry_id, {"paid_date": _first(form, "paid_date")})
            elif action == "withdraw-paid":
                self.store.withdraw_commission_paid(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("agent_name", "agent_address", "purpose", "amount", "reason")}
                self.store.correct_commission(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_commission_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown commission action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/commissions")
        self.store.audit(row["contract_id"], f"commission_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/commissions")

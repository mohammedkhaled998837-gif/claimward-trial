"""Avoidable costs register page (SPD GCC 42.5)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_avoidable_costs import ENTRY_FIELDS, avoidable_costs_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[5:]


def _state_inputs() -> str:
    return """
<div><label>حالة الإنذار المبكر Early warning state *</label>
<select name='warning_state' required>
<option value=''>اختر — choose</option>
<option value='given'>اتعطى — given</option>
<option value='not_given'>ما اتعطاش — not given</option>
</select></div>
<div><label>تاريخ الإنذار Warning date</label>
<input name='warning_date' type='date'></div>
<div><label>مرجع الإنذار Warning reference</label>
<input name='warning_reference'></div>
<div><label>حالة التقييم Assessment state *</label>
<select name='assessment_state' required>
<option value=''>اختر — choose</option>
<option value='avoidable'>كان ممكن تتجنب — avoidable</option>
<option value='unavoidable'>ما كانش ممكن تتجنب — unavoidable</option>
<option value='not_yet'>لسه ما اتقيّمتش — not yet assessed</option>
</select></div>
<div><label>المبلغ اللي كان ممكن يتجنب Avoidable amount</label>
<input name='avoidable_amount'></div>
<div><label>تاريخ التقييم Assessment date</label>
<input name='assessment_date' type='date'></div>
<div><label>مرجع التقييم Assessment reference</label>
<input name='assessment_reference'></div>"""


class AvoidableCostsMixin(PageHost):
    def avoidable_costs_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_avoidable_costs(contract_id)
        totals = self.store.avoidable_costs_totals(contract_id)
        blocks = [self._avoidable_costs_block(row) for row in rows]

        def money(by_currency: dict[str, Decimal]) -> str:
            return "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}" for currency, amount in sorted(by_currency.items())
            )

        body = f"""
<h1>تكاليف كان ممكن تتجنب — Avoidable costs</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول مالوش حق في دفع إضافي عن تكاليف كان ممكن تتجنب
لو كان ادّى إنذار مبكر. كل سجل مطالبة دفع إضافي واحدة:
التغيير أو التكلفة بتتكتب زي ما هي، والمبلغ المطالب بيه
Decimal بعملة مسماة ومفيش مبلغ أو عملة بيتخترعوا. حالة
الإنذار المبكر صريحة من غير افتراضي: اتعطى بتاريخه ومرجعه،
أو ما اتعطاش من غير خانات. والتقييم صريح: كان ممكن تتجنب
بالمبلغ المقيّم (موجب ومش فوق المطالب بيه وإلا بيترفض
مسمّيًا البند والمبلغين) وتاريخ التقييم مش قبل المطالبة
ومرجعه، وبيتمسّى مالوش حق في المبلغ ده ضد البند والباقي
بيظهر؛ أو ما كانش ممكن تتجنب بتاريخ ومرجع ومن غير مبلغ؛ أو
لسه ما اتقيّمتش من غير خانات وبتتمسّى مستنية التقييم،
والبند مافيهوش مدة للتقييم ومفيش مدة بتتخترع. الإجماليات
لكل عملة لوحدها ومابتتخلطش.
المصدر: World Bank SPD Small Works GCC 42.5
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall not be entitled to additional payment
for costs that could have been avoided by giving early
warning, GCC 42.5.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>إنذار اتعطى Warning given</th>
<th>ما اتعطاش Not given</th><th>كان ممكن تتجنب Avoidable</th>
<th>ما كانش ممكن Unavoidable</th><th>لسه Not yet assessed</th>
<th>المطالب بيه لكل عملة Claimed by currency</th>
<th>مش من حقه لكل عملة Not entitled by currency</th>
<th>الباقي لكل عملة Remainder by currency</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["given"]}</td>
<td class='num'>{totals["not_given"]}</td>
<td class='num'>{totals["avoidable"]}</td>
<td class='num'>{totals["unavoidable"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td>{money(totals["claimed_by_currency"]) or "—"}</td>
<td>{money(totals["avoidable_by_currency"]) or "—"}</td>
<td>{money(totals["remainder_by_currency"]) or "—"}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش مطالبات تكاليف — no avoidable cost claims yet.</p>"}
<div class='card'><h2>مطالبة جديدة — New claim</h2>
<form method='post' action='/contracts/{contract_id}/avoidable-costs'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>التغيير أو التكلفة Variation / cost *</label>
<input name='variation_cost' required></div>
<div><label>المبلغ المطالب بيه Claimed amount *</label>
<input name='claimed_amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>تاريخ المطالبة Claim date *</label>
<input name='claim_date' type='date' required></div>
{_state_inputs()}
</div>
<button>سجل — Record claim</button></form></div>"""
        return page("تكاليف كان ممكن تتجنب", body)

    def _avoidable_costs_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        claimed = f"{row['currency']} {format(Decimal(row['claimed_amount']), 'f')}"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["variation_cost"])}</h2>
<p>المطالب بيه Claimed: {esc(claimed)}<br>
اتطالبت Claimed on: {esc(row["claim_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(avoidable_costs_standing(row))}</strong></p>
<form method='post' action='/avoidable-costs/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الإنذار والتقييم — Correct warning/assessment</button></form>
<form method='post' action='/avoidable-costs/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_avoidable_costs(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_avoidable_costs(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/avoidable-costs")
        self.store.audit(contract_id, "avoidable_costs", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/avoidable-costs")

    def avoidable_costs_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_avoidable_costs(entry_id)
        if not row:
            return error_page(["avoidable cost entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_avoidable_costs(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_avoidable_costs_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown avoidable cost action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/avoidable-costs")
        self.store.audit(row["contract_id"], f"avoidable_costs_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/avoidable-costs")

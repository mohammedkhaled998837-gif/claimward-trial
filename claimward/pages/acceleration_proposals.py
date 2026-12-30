"""Acceleration proposals register page (SPD GCC 32.1-32.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_acceleration_proposals import ENTRY_FIELDS, acceleration_proposals_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[6:]


def _decision_inputs() -> str:
    return """
<div><label>حالة القرار Decision state *</label>
<select name='decision_state' required>
<option value=''>اختر — choose</option>
<option value='accepted'>اتقبل — accepted</option>
<option value='not_accepted'>ما اتقبلش — not accepted</option>
<option value='not_yet'>لسه ما اتقررش — not yet decided</option>
</select></div>
<div><label>تاريخ القرار Decision date</label>
<input name='decision_date' type='date'></div>
<div><label>مرجع القرار Decision reference</label>
<input name='decision_reference'></div>
<div><label>مرجع التغيير Variation reference</label>
<input name='variation_reference'></div>"""


class AccelerationProposalsMixin(PageHost):
    def acceleration_proposals_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_acceleration_proposals(contract_id)
        totals = self.store.acceleration_proposals_totals(contract_id)
        blocks = [self._acceleration_proposals_block(row) for row in rows]

        def money(by_currency: dict[str, Decimal]) -> str:
            return "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}" for currency, amount in sorted(by_currency.items())
            )

        body = f"""
<h1>مقترحات التعجيل — Acceleration proposals</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لما صاحب العمل عايز المقاول يخلّص قبل تاريخ الإنجاز
المقصود، مدير المشروع بيطلب من المقاول مقترحات مسعّرة
للتعجيل اللازم؛ ولو صاحب العمل قبلها، تاريخ الإنجاز
المقصود بيتعدّل وبيتأكد من الطرفين. كل سجل مقترح مسعّر
واحد: المرجع والنطاق زي ما اتكتبوا، وتاريخ المقترح،
والمبلغ المسعّر Decimal بعملة مسماة ومفيش مبلغ أو عملة
بيتخترعوا، وتاريخ الإنهاء المبكر المقترح مش قبل تاريخ
المقترح. حالة القرار صريحة من غير افتراضي: اتقبل بتاريخ
القبول مش قبل المقترح ومرجعه ومرجع التغيير اللي بيُعامل
بيه، وبيتمسّى داخل في سعر العقد ومُعامل كتغيير؛ أو ما
اتقبلش بتاريخ ومرجع ومن غير مرجع تغيير؛ أو لسه ما اتقررش
من غير خانات وبيتمسّى مستني قبول صاحب العمل، والبند
مافيهوش مدة للقرار ومفيش مدة بتتخترع. الإجماليات لكل
عملة لوحدها ومابتتخلطش.
المصدر: World Bank SPD Small Works GCC 32.1-32.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If the Contractor's priced proposals for an acceleration are
accepted by the Employer, they are incorporated in the Contract
Price and treated as a Variation, GCC 32.2.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتقبل Accepted</th>
<th>ما اتقبلش Not accepted</th><th>لسه Not yet decided</th>
<th>المسعّر لكل عملة Proposed by currency</th>
<th>الداخل في سعر العقد لكل عملة Incorporated by currency</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["accepted"]}</td>
<td class='num'>{totals["not_accepted"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td>{money(totals["proposed_by_currency"]) or "—"}</td>
<td>{money(totals["incorporated_by_currency"]) or "—"}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش مقترحات تعجيل — no acceleration proposals yet.</p>"}
<div class='card'><h2>مقترح جديد — New proposal</h2>
<form method='post' action='/contracts/{contract_id}/acceleration-proposals'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النطاق Scope *</label><input name='scope' required></div>
<div><label>تاريخ المقترح Proposal date *</label>
<input name='proposal_date' type='date' required></div>
<div><label>المبلغ المسعّر Priced amount *</label>
<input name='priced_amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>تاريخ الإنهاء المبكر المقترح Proposed earlier finish *</label>
<input name='target_date' type='date' required></div>
{_decision_inputs()}
</div>
<button>سجل — Record proposal</button></form></div>"""
        return page("مقترحات التعجيل", body)

    def _acceleration_proposals_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        priced = f"{row['currency']} {format(Decimal(row['priced_amount']), 'f')}"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["scope"])}</h2>
<p>المسعّر Priced: {esc(priced)}<br>
اتقدم Proposed on: {esc(row["proposal_date"])}<br>
الإنهاء المبكر المقترح Proposed earlier finish: {esc(row["target_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(acceleration_proposals_standing(row))}</strong></p>
<form method='post' action='/acceleration-proposals/{row["id"]}/correct'>
<div class='grid'>
{_decision_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح القرار — Correct decision</button></form>
<form method='post' action='/acceleration-proposals/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_acceleration_proposals(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_acceleration_proposals(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/acceleration-proposals")
        self.store.audit(contract_id, "acceleration_proposals", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/acceleration-proposals")

    def acceleration_proposals_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_acceleration_proposals(entry_id)
        if not row:
            return error_page(["acceleration proposal entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_acceleration_proposals(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_acceleration_proposals_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown acceleration proposal action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/acceleration-proposals")
        self.store.audit(row["contract_id"], f"acceleration_proposals_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/acceleration-proposals")

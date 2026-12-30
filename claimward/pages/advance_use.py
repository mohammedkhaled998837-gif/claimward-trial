"""Advance payment use page (SPD GCC 53.2)."""

from __future__ import annotations

from typing import Any

from ..store_advance_use import ENTRY_FIELDS, EVIDENCE, PURPOSES, SPECIFIC, use_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class AdvanceUseMixin(PageHost):
    def advance_use_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_advance_use(contract_id)
        totals = self.store.advance_use_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{amounts['total']}</td>"
            f"<td class='num'>{amounts['demonstrated']}</td>"
            f"<td class='num'>{amounts['not_demonstrated']}</td>"
            f"<td class='num'>{amounts['not_permitted']}</td></tr>"
            for currency, amounts in sorted(totals["by_currency"].items())
        )
        blocks = [self._advance_use_block(row) for row in rows]
        body = f"""
<h1>استخدام الدفعة المقدمة — Advance payment use</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>الدفعة المقدمة بتستخدم بس للدفع للمعدات والآلات والخامات
ومصاريف التعبئة المطلوبة خصيصًا لتنفيذ العقد. والمقاول لازم
يثبت إنها اتستخدمت كده بتسليم صور فواتير أو مستندات تانية
لمدير المشروع (GCC 53.2). الغرض وكونه مطلوب خصيصًا للعقد
والدليل المتسلم بيتختاروا صراحة من غير افتراضي؛ والاستخدام
بره القايمة أو اللي مش مطلوب خصيصًا بيتمسّى إنه مش مسموح،
والمسموح من غير دليل لسه بيتمسّى إنه لسه ما اتثبتش.
المصدر: World Bank SPD Small Works GCC 53.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The advance payment is to be used only to pay for Equipment,
Plant, Materials, and mobilization expenses required
specifically for execution of the Contract, and the Contractor
shall demonstrate that use by supplying copies of invoices or
other documents to the Project Manager, GCC 53.2.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<p>واقفة Standing: <strong>{totals["standing"]}</strong> |
مثبتة Demonstrated: <strong>{totals["demonstrated"]}</strong> |
لسه ما اتثبتتش Not yet demonstrated:
<strong>{totals["not_demonstrated"]}</strong> |
مش مسموحة Not permitted: <strong>{totals["not_permitted"]}</strong></p>
<table><tr><th>العملة Currency</th><th>الإجمالي Total</th>
<th>مثبت Demonstrated</th><th>لسه ما اتثبتش Not yet demonstrated</th>
<th>مش مسموح Not permitted (GCC 53.2)</th></tr>
{currency_rows}</table>
<p>العملات مابتتخلطش — currencies are never mixed.</p></div>
{"".join(blocks) or "<p>لسه مفيش استخدام للدفعة المقدمة متسجل — no advance payment use recorded yet.</p>"}
<div class='card'><h2>استخدام جديد — New use</h2>
<form method='post' action='/contracts/{contract_id}/advance-use'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ الاستخدام Use date *</label>
<input name='use_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>الغرض Purpose *</label>
<select name='purpose' required>
<option value=''>اختر — choose</option>
<option value='equipment'>معدات — Equipment (53.2)</option>
<option value='plant'>آلات ومحطات — Plant (53.2)</option>
<option value='materials'>خامات — Materials (53.2)</option>
<option value='mobilization'>مصاريف تعبئة — Mobilization expenses (53.2)</option>
<option value='other'>استخدام آخر — Other use</option>
</select></div>
<div><label>اسم الاستخدام الآخر Other use name</label>
<input name='purpose_other_name'></div>
<div><label>مطلوب خصيصًا للعقد؟ Required specifically? *</label>
<select name='specifically_required' required>
<option value=''>اختر — choose</option>
<option value='specifically_required'>مطلوب خصيصًا لتنفيذ العقد — Required specifically (53.2)</option>
<option value='not_specifically_required'>مش مطلوب خصيصًا — Not specifically required</option>
</select></div>
<div><label>المبلغ Amount *</label><input name='amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>الدليل المتسلم لمدير المشروع Evidence supplied *</label>
<select name='evidence' required>
<option value=''>اختر — choose</option>
<option value='invoice_copy'>صورة فاتورة — Copy of invoice (53.2)</option>
<option value='other_document'>مستند آخر — Other document (53.2)</option>
<option value='none_yet'>لسه مفيش — None yet</option>
</select></div>
<div><label>اسم المستند الآخر Other document name</label>
<input name='evidence_other_name'></div>
<div><label>مرجع الدليل Evidence reference</label>
<input name='evidence_reference'></div>
<div><label>تاريخ التسليم لمدير المشروع Supplied date</label>
<input name='supplied_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='2' required></textarea>
<button>سجل — Record</button></form></div>"""
        return page("استخدام الدفعة المقدمة", body)

    def _advance_use_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ القيد بسبب — Cancel entry" if action_name == "cancel" else "استرجع القيد بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>استخدام Use {esc(row["reference"])}</h2>
<p>الغرض Purpose: <strong>{esc(PURPOSES[row["purpose"]])}</strong>
{esc(row["purpose_other_name"])}<br>
{esc(SPECIFIC[row["specifically_required"]])}<br>
التاريخ Date: {esc(row["use_date"])} |
المبلغ Amount: <strong>{esc(row["amount"])} {esc(row["currency"])}</strong> |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الدليل Evidence: {esc(EVIDENCE[row["evidence"]])}
{esc(row["evidence_other_name"])} {esc(row["evidence_reference"])}
{esc(row["supplied_date"] or "")}<br>
{esc(use_standing(row))}<br>
الوصف Description: {esc(row["description"])}</p>
<form method='post' action='/advance-use/{row["id"]}/correct'>
<div class='grid'>
<div><label>المبلغ Amount *</label>
<input name='amount' value='{esc(row["amount"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المبلغ — Correct amount</button></form>
<form method='post' action='/advance-use/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_advance_use(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_advance_use(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/advance-use")
        self.store.audit(contract_id, "advance_use", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/advance-use")

    def advance_use_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_advance_use(entry_id)
        if not row:
            return error_page(["advance use entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("amount", "reason")}
                self.store.correct_advance_use(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_advance_use_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown advance use action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/advance-use")
        self.store.audit(row["contract_id"], f"advance_use_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/advance-use")

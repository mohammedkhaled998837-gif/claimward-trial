"""Termination payment certificates page (SPD GCC 62.1-62.2)."""

from __future__ import annotations

from typing import Any

from ..store_termination_payments import BASES, ENTRY_FIELDS, certificate_result
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class TerminationPaymentsMixin(PageHost):
    def termination_payments_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_termination_payments(contract_id)
        totals = self.store.termination_payment_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{bucket['due_contractor']}</td>"
            f"<td class='num'>{bucket['debt_employer']}</td>"
            f"<td class='num'>{bucket['excess_advance']}</td></tr>"
            for currency, bucket in sorted(totals["by_currency"].items())
        )
        blocks = [self._termination_payment_block(row) for row in rows]
        body = f"""
<h1>الدفع عند الإنهاء — Payment upon termination</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو العقد اتنهى لإخلال جوهري من المقاول، مدير المشروع بيصدر
شهادة بقيمة الشغل المنفذ والخامات المطلوبة ناقص الدفعات
المقدمة المستلمة لحد تاريخ الشهادة وناقص النسبة المحددة في
الشروط الخاصة من قيمة الشغل غير المكتمل؛ وتعويضات تأخير
إضافية مابتتطبقش، ولو المستحق لصاحب العمل زاد عن المستحق
للمقاول الفرق دين على المقاول لصاحب العمل (GCC 62.1). ولو
الإنهاء لملاءمة صاحب العمل أو لإخلال جوهري منه، الشهادة
بتشمل الشغل والخامات وتكلفة إزالة المعدات المعقولة وإعادة
العاملين المشتغلين في الأعمال فقط وحماية وتأمين الأعمال،
ناقص الدفعات المقدمة (GCC 62.2). الأساس بيتختار صراحة
ونسبة الشروط الخاصة بتتكتب من الشروط الخاصة نفسها، مفيش
نسبة افتراضية. المصدر: World Bank SPD Small Works GCC
62.1–62.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Contractor fundamental breach: work done and Materials
ordered less advance payments received and less the PCC
percentage of the work not completed; additional Liquidated
Damages do not apply; any excess due to the Employer is a
debt payable to the Employer, GCC 62.1. Employer convenience
or fundamental breach: work, Materials, removal of
Equipment, repatriation of personnel employed solely on the
Works, and protecting and securing the Works, less advance
payments, GCC 62.2.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<p>واقفة Standing: <strong>{totals["standing"]}</strong> |
إخلال مقاول Contractor breach:
<strong>{totals["per_basis"]["contractor_fundamental_breach"]}</strong> |
ملاءمة Convenience:
<strong>{totals["per_basis"]["employer_convenience"]}</strong> |
إخلال صاحب عمل Employer breach:
<strong>{totals["per_basis"]["employer_fundamental_breach"]}</strong></p>
<table><tr><th>العملة Currency</th>
<th>مستحق للمقاول Due to Contractor</th>
<th>دين لصاحب العمل Debt to Employer (62.1)</th>
<th>دفعة مقدمة زائدة Excess advance (62.2)</th></tr>
{currency_rows}</table>
<p>العملات مابتتخلطش — currencies are never mixed.</p></div>
{"".join(blocks) or "<p>لسه مفيش شهادات دفع عند إنهاء — no termination payment certificates recorded yet.</p>"}
<div class='card'><h2>شهادة جديدة — New certificate</h2>
<form method='post' action='/contracts/{contract_id}/termination-payments'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>أساس الإنهاء Basis *</label>
<select name='basis' required>
<option value=''>اختر — choose</option>
<option value='contractor_fundamental_breach'>إخلال جوهري من المقاول — Contractor fundamental breach (62.1)</option>
<option value='employer_convenience'>ملاءمة صاحب العمل — Employer convenience (62.2)</option>
<option value='employer_fundamental_breach'>إخلال جوهري من صاحب العمل — Employer fundamental breach (62.2)</option>
</select></div>
<div><label>تاريخ الإنهاء Termination date *</label>
<input name='termination_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>تاريخ الشهادة Certificate date *</label>
<input name='certificate_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>قيمة الشغل المنفذ Work done *</label><input name='work_done' required></div>
<div><label>الخامات المطلوبة Materials ordered *</label><input name='materials_ordered' required></div>
<div><label>الدفعات المقدمة المستلمة Advance payments received *</label><input name='advance_received' required></div>
<div><label>قيمة الشغل غير المكتمل Work not completed (62.1)</label><input name='work_not_completed'></div>
<div><label>نسبة الشروط الخاصة PCC percentage (62.1)</label><input name='pcc_percent'></div>
<div><label>إزالة المعدات Removal of Equipment (62.2)</label><input name='removal_cost'></div>
<div><label>إعادة العاملين Repatriation (62.2)</label><input name='repatriation_cost'></div>
<div><label>حماية وتأمين الأعمال Protecting &amp; securing (62.2)</label><input name='protection_cost'></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل — Record</button></form></div>"""
        return page("الدفع عند الإنهاء", body)

    def _termination_payment_block(self, row: dict[str, Any]) -> str:
        net, meaning = certificate_result(row)
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ الشهادة بسبب — Cancel certificate"
            if action_name == "cancel"
            else "استرجع الشهادة بسبب — Restore certificate"
        )
        return f"""
<div class='card'><h2>شهادة Certificate {esc(row["reference"])}</h2>
<p>الأساس Basis: <strong>{esc(BASES[row["basis"]])}</strong><br>
الإنهاء Termination: {esc(row["termination_date"])} |
الشهادة Certificate: {esc(row["certificate_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الشغل Work done: {esc(row["work_done"])} {esc(row["currency"])} |
الخامات Materials: {esc(row["materials_ordered"])} |
الدفعة المقدمة Advance: {esc(row["advance_received"])}<br>
الصافي Net: <strong>{net} {esc(row["currency"])}</strong> —
{esc(meaning)}<br>
الوصف Description: {esc(row["description"])}</p>
<form method='post' action='/termination-payments/{row["id"]}/correct'>
<div class='grid'>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الوصف — Correct description</button></form>
<form method='post' action='/termination-payments/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_termination_payment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_termination_payment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/termination-payments")
        self.store.audit(contract_id, "termination_payment", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/termination-payments")

    def termination_payment_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_termination_payment(entry_id)
        if not row:
            return error_page(["termination payment entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_termination_payment(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_termination_payment_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown termination payment action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/termination-payments")
        self.store.audit(row["contract_id"], f"termination_payment_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/termination-payments")

"""Price-index correction register page (SPD GCC 49.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_index_corrections import ENTRY_FIELDS, SETTLEMENTS, correction_amount, correction_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


class IndexCorrectionsMixin(PageHost):
    def index_corrections_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_index_corrections(contract_id)
        totals = self.store.index_correction_totals(contract_id)
        blocks = [self._correction_block(row) for row in rows]
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td>"
            f"<td class='num'>{_fmt(sums['pending'])}</td>"
            f"<td class='num'>{_fmt(sums['included'])}</td></tr>"
            for currency, sums in sorted(totals["by_currency"].items())
        )
        body = f"""
<h1>تصحيح مؤشرات الأسعار — Price-index corrections</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو قيمة مؤشر اتغيرت بعد ما اتستخدمت في حساب، الحساب بيتصحح
والتسوية بتتعمل في شهادة الدفع الجاية (GCC 49.2). التصحيح =
المبلغ × Bc × (المصحح − الأصلي) ÷ Io بمعامل GCC 49.1، وكل
مدخل بيتكتب صراحة من العقد وPCC ومفيش قيمة افتراضية. المؤشر
المصحح اللي يساوي الأصلي بيترفض: مفيش تغيير فمفيش تصحيح.
المصدر: World Bank SPD Small Works GCC 49.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If the value of the index is changed after it has been used in a
calculation, the calculation shall be corrected and an adjustment
made in the next payment certificate.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مستنية Pending</th>
<th>دخلت Included</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["pending"]}</td>
<td class='num'>{totals["included"]}</td></tr></table>
<table><tr><th>العملة Currency</th><th>مستنية Pending</th>
<th>دخلت Included</th></tr>{currency_rows}</table>
<p>العملات مابتتخلطش — currencies are never mixed.</p></div>
{"".join(blocks) or "<p>لسه مفيش تصحيحات — no index corrections yet.</p>"}
<div class='card'><h2>تصحيح جديد — New index correction</h2>
<form method='post' action='/contracts/{contract_id}/index-corrections'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>المؤشر Index name *</label><input name='index_name' required></div>
<div><label>شهر الفاتورة Invoiced month YYYY-MM *</label>
<input name='invoiced_month' required></div>
<div><label>المبلغ الأساسي Base amount *</label>
<input name='base_amount' required></div>
<div><label>المعامل Bc من PCC Coefficient Bc *</label>
<input name='coefficient_b' required></div>
<div><label>المؤشر الأساسي Io Base index *</label>
<input name='base_index' required></div>
<div><label>المؤشر المستخدم Original index *</label>
<input name='original_index' required></div>
<div><label>المؤشر المصحح Corrected index *</label>
<input name='corrected_index' required></div>
<div><label>التسوية Settlement *</label>
<select name='settlement' required>
<option value=''>اختر — choose</option>{_options(SETTLEMENTS)}
</select></div>
<div><label>مرجع الشهادة Certificate reference (included only)</label>
<input name='certificate_reference'></div>
<div><label>تاريخ الشهادة Certificate date (included only)</label>
<input name='certificate_date'></div>
</div>
<button>سجل التصحيح — Record correction</button></form></div>"""
        return page("تصحيح مؤشرات الأسعار", body)

    def _correction_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["currency"])}
{esc(_fmt(correction_amount(row)))}</h2>
<p>المؤشر Index: {esc(row["index_name"])} {esc(row["invoiced_month"])}<br>
المبلغ الأساسي Base amount: {esc(row["base_amount"])} × Bc
{esc(row["coefficient_b"])} × ({esc(row["corrected_index"])} −
{esc(row["original_index"])}) ÷ {esc(row["base_index"])}<br>
التسوية Settlement: {esc(SETTLEMENTS[row["settlement"]])}
{esc(row["certificate_reference"])} {esc(row["certificate_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(correction_standing(row))}</strong></p>
<form method='post' action='/index-corrections/{row["id"]}/correct'>
<div class='grid'>
<div><label>المؤشر المصحح Corrected index *</label>
<input name='corrected_index' required></div>
<div><label>التسوية Settlement *</label>
<select name='settlement' required>
<option value=''>اختر — choose</option>{_options(SETTLEMENTS)}
</select></div>
<div><label>مرجع الشهادة Certificate reference</label>
<input name='certificate_reference'></div>
<div><label>تاريخ الشهادة Certificate date</label>
<input name='certificate_date'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct entry</button></form>
<form method='post' action='/index-corrections/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_index_correction(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_index_correction(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/index-corrections")
        self.store.audit(contract_id, "index_correction", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/index-corrections")

    def index_correction_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_index_correction(entry_id)
        if not row:
            return error_page(["index correction entry not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "corrected_index",
                        "settlement",
                        "certificate_reference",
                        "certificate_date",
                        "reason",
                    )
                }
                self.store.correct_index_correction(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_index_correction_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown index correction action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/index-corrections")
        self.store.audit(row["contract_id"], f"index_correction_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/index-corrections")

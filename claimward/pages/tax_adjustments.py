"""Tax adjustment register page (SPD GCC 47.1)."""

from __future__ import annotations

from typing import Any

from ..store_tax_adjustments import ENTRY_FIELDS, KINDS, tax_standing, window_start
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


class TaxAdjustmentsMixin(PageHost):
    def tax_adjustments_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_tax_adjustments(contract_id)
        totals = self.store.tax_adjustment_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(cur)}</td><td class='num'>{esc(vals['eligible'])}</td>"
            f"<td class='num'>{esc(vals['adjusted'])}</td></tr>"
            for cur, vals in sorted(totals["currencies"].items())
        )
        blocks = [self._tax_block(row) for row in rows]
        body = f"""
<h1>تعديل الضرائب — Tax adjustments</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مدير المشروع بيعدّل سعر العقد لو الضرائب أو الرسوم أو أي
جبايات تانية اتغيرت بين تاريخ 28 يوم قبل تقديم العطاءات
للعقد وتاريخ آخر شهادة إتمام. التعديل هو التغيير في مبلغ
الضريبة المستحقة على المقاول، بشرط إن التغييرات دي ما
تكونش منعكسة أصلًا في سعر العقد ولا نتيجة لبند GCC 49.
سجّل كل تغيير هنا بنوعه المختار صراحة وتاريخه وتاريخ تقديم
العطاء والمبلغ المتغير بعملته المسماة، واختار صراحة هل هو
منعكس أصلًا أو نتيجة GCC 49؛ النافذة بتتحسب شاملة الطرفين
وبتتسمّى لكل سجل، والمستبعد بيتمسّى بسبب استبعاده ومش
بيتعدّل، والتعديل نفسه واقعة بتتسجل بتاريخها ومرجعها على
المستحق بس.
المصدر: World Bank SPD Small Works GCC 47.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Project Manager adjusts the Contract Price if taxes,
duties or other levies changed between 28 days before bid
submission and the last Completion certificate, by the
change in tax payable, provided not already reflected in
the Contract Price and not a GCC 49 result.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مستحقة Eligible</th>
<th>مستبعدة Excluded</th><th>اتعدّلت Adjusted</th>
<th>مستنية التعديل Awaiting adjustment</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["eligible"]}</td>
<td class='num'>{totals["excluded"]}</td>
<td class='num'>{totals["adjusted"]}</td>
<td class='num'>{totals["awaiting_adjustment"]}</td></tr></table>
<table><tr><th>العملة Currency</th><th>مستحق Eligible</th>
<th>اتعدّل Adjusted</th></tr>{currency_rows}</table></div>
{"".join(blocks) or "<p>لسه مفيش تغييرات ضرائب — no tax changes yet.</p>"}
<div class='card'><h2>تغيير ضريبة جديد — New tax change</h2>
<form method='post' action='/contracts/{contract_id}/tax-adjustments'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Levy kind *</label>
<select name='levy_kind' required>
<option value=''>اختر — choose</option>
<option value='tax'>ضريبة — tax</option>
<option value='duty'>رسوم جمركية — duty</option>
<option value='other_levy'>جباية أخرى — other levy</option>
</select></div>
<div><label>تاريخ التغيير Change date *</label>
<input name='change_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>تاريخ تقديم العطاء Bid submission *</label>
<input name='bid_submission_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>آخر شهادة إتمام Last Completion certificate</label>
<input name='last_completion_certificate_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>التغيير في المستحق Amount change *</label>
<input name='amount_change' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>منعكس أصلًا في السعر Already reflected *</label>
<select name='already_reflected' required>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه — yes</option>
<option value='no'>لأ — no</option>
</select></div>
<div><label>نتيجة GCC 49 — GCC 49 result *</label>
<select name='price_adjustment_result' required>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه — yes</option>
<option value='no'>لأ — no</option>
</select></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل التغيير — Record tax change</button></form></div>"""
        return page("تعديل الضرائب", body)

    def _tax_block(self, row: dict[str, Any]) -> str:
        standing = tax_standing(row)
        forms = []
        if row["adjusted_date"]:
            forms.append(f"""
<form method='post' action='/tax-adjustments/{row["id"]}/withdraw-adjustment'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب التعديل بسبب — Withdraw adjustment</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/tax-adjustments/{row["id"]}/adjust'>
<div class='grid'>
<div><label>تاريخ التعديل Adjusted *</label>
<input name='adjusted_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مرجع التعديل Adjustment reference *</label>
<input name='adjustment_reference' required></div>
</div>
<button class='secondary'>سجل تعديل مدير المشروع — Record PM adjustment</button></form>""")
        forms.append(f"""
<form method='post' action='/tax-adjustments/{row["id"]}/correct'>
<div class='grid'>
<div><label>التغيير في المستحق Amount change *</label>
<input name='amount_change' value='{esc(row["amount_change"])}' required></div>
<div><label>العملة Currency *</label>
<input name='currency' value='{esc(row["currency"])}' required></div>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المبلغ والوصف — Correct amount &amp; description</button></form>""")
        last = row["last_completion_certificate_date"] or "لسه ما صدرتش — not yet issued"
        return f"""
<div class='card'><h2>تغيير ضريبة Tax change {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["levy_kind"]])} | {esc(row["amount_change"])} {esc(row["currency"])}<br>
اتغير Changed: {esc(row["change_date"])} |
النافذة Window: {esc(window_start(row["bid_submission_date"]))}
(28 يوم قبل العطاء {esc(row["bid_submission_date"])}) لحد to {esc(last)}<br>
منعكس أصلًا Already reflected: {esc(row["already_reflected"])} |
نتيجة GCC 49 result: {esc(row["price_adjustment_result"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوصف Description: {esc(row["description"])}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("tax-adjustments", row, forms, "الغِ السجل بسبب — Cancel entry", "استرجع السجل بسبب — Restore entry")}"""

    def create_tax_adjustment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_tax_adjustment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/tax-adjustments")
        self.store.audit(contract_id, "tax_adjustment", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/tax-adjustments")

    def tax_adjustment_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_tax_adjustment(entry_id)
        if not row:
            return error_page(["tax adjustment entry not found"], status=404)
        try:
            if action == "adjust":
                fields = {k: _first(form, k) for k in ("adjusted_date", "adjustment_reference")}
                self.store.record_tax_adjustment(entry_id, fields)
            elif action == "withdraw-adjustment":
                self.store.withdraw_tax_adjustment(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("amount_change", "currency", "description", "reason")}
                self.store.correct_tax_adjustment(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_tax_adjustment_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown tax adjustment action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/tax-adjustments")
        self.store.audit(row["contract_id"], f"tax_adjustment_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/tax-adjustments")

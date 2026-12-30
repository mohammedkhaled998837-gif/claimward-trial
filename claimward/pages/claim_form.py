"""New-claim form rendering."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from ..money import ZERO, fmt, fmt_plain, fmt_qty
from .common import PageHost, Response, Row, _select, error_page, esc, legacy_mismatch_warning, page


class ClaimFormMixin(PageHost):
    def _claim_form_fields(
        self, contract: Row, previous_per_item: dict[str, Row], values: dict[str, str] | None = None
    ) -> str:
        values = values or {}
        rows = []
        book = {c["code"]: c for c in self.store.measure_book_check(contract["id"])}
        for item in self.store.list_items(contract["id"]):
            prev = previous_per_item.get(item["code"], {})
            prev_qty = prev.get("cum_qty", ZERO)
            current_val = values.get(f"current_{item['id']}", "")
            cum_val = values.get(f"cum_{item['id']}", "")
            check = book.get(item["code"])
            if check and check["book_lines"]:
                # The book is compared with the cumulative quantity
                # in this claim -- previous certified + entered
                # current, or the entered cumulative -- never with
                # previous certified alone.  Nothing entered yet:
                # the book figure is shown with no differs note.
                claim_cum = self._entered_claim_cum(prev_qty, current_val, cum_val)
                differs = claim_cum is not None and check["book_qty"] != claim_cum
                book_cell = fmt_qty(check["book_qty"]) + (
                    f" — مختلف عن تراكمي المستخلص {fmt_qty(claim_cum)}،"
                    " راجعه واكتب كميتك بنفسك (مش هيتملى لوحده)"
                    f" — differs from the claim cumulative {fmt_qty(claim_cum)};"
                    " shown only, never filled in"
                    if differs
                    else ""
                )
            else:
                book_cell = "—"
            rows.append(f"""
<tr><td class='code'>{esc(item["code"])}</td><td>{esc(item["description"])}</td>
<td>{esc(item["unit"])}</td>
<td class='num'>{fmt_qty(item["boq_qty"])}</td>
<td class='num'>{fmt(item["rate"])}</td>
<td class='num'>{fmt_qty(prev_qty)}</td>
<td class='num'>{book_cell}</td>
<td><input class='qty' name='current_{item["id"]}' inputmode='decimal'
 value='{esc(current_val)}' placeholder='كمية الشهر'></td>
<td><input class='qty' name='cum_{item["id"]}' inputmode='decimal'
 value='{esc(cum_val)}' placeholder='أو التراكمي'></td></tr>""")
        return f"""
<table><tr><th>البند Code</th><th>البيان Description</th><th>الوحدة</th>
<th>كمية المقايسة BOQ qty</th><th>الفئة Rate</th>
<th>سابق معتمد Prev. certified</th>
<th>دفتر الحصر Measurement book</th>
<th>حالي Current qty</th><th>تراكمي Cumulative qty</th></tr>
{"".join(rows)}</table>
<p><small>اكتب كمية الشهر <em>أو</em> الكمية التراكمية لكل بند — البرنامج
هيحسب التانية. البند اللي يعدّي كمية المقايسة هيتعلّم عليه ومش هيتوقف.
Enter either this month's quantity or the cumulative quantity; the other
is computed. A blank item is unentered — write 0 for no work this month,
or confirm the blank items at submission. Exceeding the BOQ quantity is
flagged, never blocked.</small></p>"""

    @staticmethod
    def _entered_claim_cum(prev_qty: Decimal, current_val: str, cum_val: str) -> Decimal | None:
        """Cumulative quantity entered in the claim, if any.

        The entered cumulative wins; otherwise previous certified +
        entered current.  Blank or unreadable entries give None --
        the quantity parser refuses unreadable entries by name, and
        a blank item has no claim cumulative to compare yet.
        """
        for raw, base in ((cum_val, ZERO), (current_val, prev_qty)):
            text = str(raw or "").strip()
            if not text:
                continue
            try:
                return base + Decimal(text)
            except InvalidOperation:
                return None
        return None

    def _book_claim_notes(self, contract_id: int, claimed: Row | None) -> str:
        """Measurement-book differs notes for a submitted claim.

        The same comparison as beside the draft -- book quantity
        against the cumulative quantity in the claim as submitted --
        kept on the claim page after submission, so submitting does
        not make the warning disappear.
        """
        if not claimed:
            return ""
        cum_by_code = {line["code"]: Decimal(line["cum_qty"]) for line in claimed["lines"]}
        notes = []
        for check in self.store.measure_book_check(contract_id):
            claim_cum = cum_by_code.get(check["code"])
            if check["book_lines"] and claim_cum is not None and check["book_qty"] != claim_cum:
                notes.append(
                    f"<p class='warn'>دفتر الحصر — Measurement book: بند {esc(check['code'])}"
                    f" دفتره {fmt_qty(check['book_qty'])} — مختلف عن تراكمي المستخلص"
                    f" {fmt_qty(claim_cum)} — differs from the claim cumulative"
                    f" {fmt_qty(claim_cum)}; shown only, never filled in.</p>"
                )
        return "".join(notes)

    def new_claim_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد غير موجود"], status=404)
        if not self.store.list_items(contract_id):
            return error_page(
                ["استورد المقايسة الأول — import the BOQ before the first claim"], f"/contracts/{contract_id}"
            )
        _, per_item = self.store.previous_position(contract_id)
        prev_delay, prev_ld = self._previous_delay(contract_id)
        body = f"""
<p><a href='/contracts/{contract_id}'>← {esc(contract["name"])}</a></p>
<h1>مستخلص جديد — New payment claim</h1>
{legacy_mismatch_warning(per_item)}
<form method='post' action='/contracts/{contract_id}/claims'>
<div class='grid'>
<div><label>من تاريخ — Period from *</label>
<input name='period_from' required placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>إلى تاريخ — Period to *</label>
<input name='period_to' required placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>تاريخ شهادة الإتمام — Completion certificate date</label>
<input name='completion_certificate_date'
 placeholder='YYYY-MM-DD أو DD/MM/YYYY'>
<small>مطلوب في المستخلص الختامي؛ أيام التأخير هتتحسب منه مقابل
تاريخ الإتمام التعاقدي.</small></div>
<div><label>أيام التأخير التراكمية — Delay days to date</label>
<input name='delay_days' inputmode='decimal'
 placeholder='اكتب نفس السابق المعتمد لو مفيش تغيير'>
<small>السابق المعتمد: {fmt_plain(prev_delay)} يوم
(غرامة مخصومة تراكميًا {fmt(prev_ld)} {esc(contract["currency"])}) —
previous certified cumulative delay. اكتب نفس الرقم لو مفيش تغيير؛
أي نقص عنه تصحيح بيرجّع غرامة اتخصمت ولازم له سبب مكتوب تحت.
لو سجلت شهادة الإتمام وسيبت الخانة فاضية، البرنامج هيحسب
الأيام منها ويعرضها. لو كتبت رقم مختلف عن المحسوب، اكتب سبب
التصحيح تحت.</small></div>
<div><label>أيام التعجيل المدفوعة — Paid acceleration days (GCC 52.1)</label>
<input name='acceleration_days_paid' inputmode='numeric'
 placeholder='اكتب 0 لو مفيش — write 0 if none'>
<small>مطلوبة في الختامي لو الإتمام بدري وفيه مكافأة؛ بتتخصم من أيام
الإنهاء المبكر. Required on an early final claim with a bonus.</small></div>
<div><label>سبب تصحيح أيام التأخير / المكافأة — Delay/bonus correction reason</label>
<input name='delay_days_reason'
 placeholder='مثال: مدّ معتمد — approved extension of time'></div>
<div><label>صرف محتجز بمبلغ (لو يدوي بس — لو طريقة الصرف يدوية) —
Manual retention release{" *" if contract["retention_release_mode"] == "manual" else ""}</label>
<input name='retention_release'{
            " required" if contract["retention_release_mode"] == "manual" else ""
        } inputmode='decimal'
 placeholder='اكتب 0 لو مفيش صرف'></div>
<div><label>استرداد دفعة بمبلغ (لو يدوي بس — لو طريقة الاسترداد يدوية) —
Manual advance recovery{" *" if contract["advance_recovery_method"] == "manual" else ""}</label>
<input name='advance_recovery'{
            " required" if contract["advance_recovery_method"] == "manual" else ""
        } inputmode='decimal'
 placeholder='اكتب 0 لو الاسترداد مش يدوي'></div>
<div><label>مبلغ فروق أسعار متفاوض عليه / تصحيح مؤشر — Negotiated price amount / index correction</label>
<input name='price_adjustment_manual' inputmode='decimal' placeholder='اكتب 0 لو مفيش'>
<small>للمبلغ المتفاوض عليه (FAR) أو سطر تصحيح مؤشر في المستخلص
التالي؛ المعادلة GCC 49 بتتحسب من إعدادات العقد.</small></div>
<div><label>سبب مبلغ فروق الأسعار — Price amount reason</label>
<input name='price_adjustment_reason' placeholder='مرجع الاتفاق أو إشعار تصحيح المؤشر'></div>
<div><label>أعدّه مهندس المكتب الفني — Prepared by (engineer) *</label>
<input name='prepared_by' value='{esc(contract.get("engineer") or "")}'>
<small>الاسم ظاهر هنا وتقدر تغيّره؛ بيتحفظ على المستخلص ده زي ما هو
وقت التقديم ومش هيتغير لو اتغير اسم العقد بعدين. Shown here and
editable; frozen on this claim at submission.</small></div>
<div><label>استشاري المالك — Consultant *</label>
<input name='consultant_name' value='{esc(contract["consultant"])}'>
<small>ظاهر وقابل للتعديل، وبيتحفظ على المستخلص ده. Shown, editable,
frozen on this claim.</small></div>
<div><label>سبب تصحيح كمية سالبة — Negative-quantity correction reason</label>
<input name='correction_reason'
 placeholder='مطلوب لو كمية حالية سالبة (GCC 44.6)'>
<small>لو كمية بند نقصت عن السابق المعتمد، اكتب السبب هنا.
Required when a current quantity is negative.</small></div>
<div><label>مستخلص ختامي؟ — Final claim?</label>
{
            _select(
                "is_final",
                [
                    ("no", "مستخلص شهري — interim claim"),
                    ("yes", "مستخلص ختامي — final claim"),
                    ("retention_release", "صرف باقي المحتجز بعد فترة الضمان — retention release after defects period"),
                ],
            )
        }</div>
</div>
{self._claim_form_fields(contract, per_item)}
<button type='submit'>إنشاء المستخلص كمسودة — Create draft claim</button>
</form>"""
        return page("مستخلص جديد", body)

"""The action forms under the claim page, by claim status.

Composed into ClaimPageMixin (claim_page.py), which renders the
page itself; the forms post to the claim action routes.
"""

from __future__ import annotations

from ..money import ZERO, fmt, fmt_plain
from .common import PageHost, Row, _encoding_select, _select, esc


class ClaimPageFormsMixin(PageHost):
    def _claim_actions(self, claim: Row, contract: Row, items: list[Row]) -> str:
        claim_id = claim["id"]
        item_options = [("", "— خصم مبلغ عام / general amount —")] + [
            (str(i["id"]), f"{i['code']} — {i['description']}") for i in items
        ]
        item_select = (
            "<select name='item_id'>"
            + "".join(f"<option value='{esc(v)}'>{esc(label)}</option>" for v, label in item_options)
            + "</select>"
        )
        sheet_item_select = (
            "<select name='item_id' required>"
            + "".join(f"<option value='{i['id']}'>{esc(i['code'])} — {esc(i['description'])}</option>" for i in items)
            + "</select>"
        )

        blocks = []
        if claim["status"] == "draft":
            _, per_item = self.store.previous_position(contract["id"], before_number=claim["number"])
            quantities = self.store.claim_quantities(claim_id)
            values = {}
            for item in items:
                if item["id"] in quantities:
                    prev_qty = per_item.get(item["code"], {}).get("cum_qty", ZERO)
                    values[f"current_{item['id']}"] = str(quantities[item["id"]] - prev_qty)
            missing = self._missing_quantity_codes(claim)
            missing_block = ""
            if missing:
                missing_block = f"""
<div class='warn'>بنود لسه كميتها مش مدخلة: {esc(", ".join(missing))} —
اكتب كميتها (0 لو مفيش شغل الشهر ده) أو استورد الحصر، أو أكّد عند
التقديم إنها من غير شغل. Items not yet entered:
{esc(", ".join(missing))}.</div>
<label><input type='checkbox' name='confirm_no_work' value='1'>
أؤكد إن البنود الفاضية ({esc(", ".join(missing))}) مفيهاش شغل الشهر
ده — I confirm the blank items had no work this month</label>"""
            prev_delay, prev_ld = self._previous_delay(
                contract["id"], before_number=claim["number"], supersedes_id=claim.get("supersedes_id")
            )
            blocks.append(f"""
<div class='card noprint'><h2>تعديل كميات الحصر — Edit quantities</h2>
<form method='post' action='/claims/{claim_id}/quantities'>
<div class='grid'>
<div><label>تاريخ شهادة الإتمام — Completion certificate date</label>
<input name='completion_certificate_date'
 value='{esc(claim.get("completion_certificate_date") or "")}'
 placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>أيام التأخير التراكمية</label>
<input name='delay_days' value='{esc(claim["delay_days_cumulative"])}'>
<small>السابق المعتمد: {fmt_plain(prev_delay)} يوم
(غرامة مخصومة تراكميًا {fmt(prev_ld)} {esc(contract["currency"])}) —
previous certified cumulative delay. أي نقص عنه تصحيح بيرجّع غرامة
اتخصمت ولازم له سبب مكتوب. سيبها فاضية مع شهادة الإتمام ليحسبها
البرنامج منها.</small></div>
<div><label>أيام التعجيل المدفوعة (GCC 52.1)</label>
<input name='acceleration_days_paid' inputmode='numeric'
 value='{esc(claim.get("acceleration_days_paid") or "")}'
 placeholder='اكتب 0 لو مفيش'></div>
<div><label>سبب تصحيح أيام التأخير / المكافأة</label>
<input name='delay_days_reason'
 value='{esc(claim.get("delay_days_reason") or "")}'></div>
<div><label>صرف محتجز يدوي (لو يدوي بس){" *" if contract["retention_release_mode"] == "manual" else ""}</label>
<input name='retention_release'{" required" if contract["retention_release_mode"] == "manual" else ""}
 value='{esc(claim["retention_release_manual"])}'></div>
<div><label>استرداد دفعة يدوي (لو يدوي بس){" *" if contract["advance_recovery_method"] == "manual" else ""}</label>
<input name='advance_recovery'{" required" if contract["advance_recovery_method"] == "manual" else ""}
 value='{esc(claim["advance_recovery_manual"])}'></div>
<div><label>مبلغ فروق أسعار / تصحيح مؤشر</label>
<input name='price_adjustment_manual' inputmode='decimal'
 value='{esc(claim.get("price_adjustment_manual") or "0")}'></div>
<div><label>سبب مبلغ فروق الأسعار</label>
<input name='price_adjustment_reason'
 value='{esc(claim.get("price_adjustment_reason") or "")}'></div>
<div><label>أعدّه مهندس المكتب الفني — Prepared by *</label>
<input name='prepared_by' value='{esc(claim.get("prepared_by") or contract.get("engineer") or "")}'></div>
<div><label>استشاري المالك — Consultant *</label>
<input name='consultant_name' value='{esc(claim.get("consultant_name") or contract["consultant"])}'></div>
<div><label>سبب تصحيح كمية سالبة — Correction reason</label>
<input name='correction_reason' value='{esc(claim.get("correction_reason") or "")}'
 placeholder='مطلوب لو كمية حالية سالبة (GCC 44.6)'></div>
<div><label>مستخلص ختامي؟</label>
{
                _select(
                    "is_final",
                    [("no", "شهري — interim"), ("yes", "ختامي — final"), ("retention_release", "صرف باقي المحتجز")],
                    "retention_release" if claim["is_final"] == 2 else "yes" if claim["is_final"] else "no",
                )
            }</div>
</div>
{self._claim_form_fields(contract, per_item, values)}
<button type='submit'>حفظ الكميات — Save quantities</button>
</form>
<h3>أو استورد الحصر من ملف — Or import measurements (.csv/.xlsx)</h3>
<p><small>الأعمدة: رقم البند، كمية حالية أو تراكمية، وممكن مكان وأبعاد
وعدد وتاريخ وحاصر لكشوف الحصر. كل الغلطات هتظهر مرة واحدة برقم السطر،
وملف فيه غلطة مش هيغيّر أي كمية.</small></p>
<form method='post' enctype='multipart/form-data'
action='/claims/{claim_id}/import-measurements'>
{_encoding_select()}
<label><input type='checkbox' name='confirm_negative' value='1'>
أؤكد أي كمية حالية سالبة كتصحيح لعمل سبق اعتماده (GCC 44.6) —
confirm negative current quantities as corrections</label>
<input type='file' name='measurements_file' accept='.csv,.xlsx' required>
<button class='secondary' type='submit'>استيراد الحصر — Import</button>
</form>
<form method='post' action='/claims/{claim_id}/submit'
 style='margin-top:1rem'>
{missing_block}
<label><input type='checkbox' name='confirm_sheet_mismatch' value='1'>
أؤكد أي فرق بين مجموع كشوف حصر بند وكميته الحالية في المستخلص —
confirm a measurement-sheet total differing from the claimed
current quantity</label>
<label><input type='checkbox' name='confirm_sanity' value='1'>
أؤكد أن قيمة المستخلص صحيحة حتى لو أكبر من 10 أضعاف قيمة العقد،
وأن مبلغ فروق الأسعار اليدوي صحيح حتى لو أكبر من قيمة العقد
المعدّلة كلها — confirm gross over 10x contract value and a manual
price adjustment over the whole revised contract value</label>
<label>تاريخ التقديم المسجل — Submitted date *</label>
<input name='submitted_date' required
 placeholder='YYYY-MM-DD أو DD/MM/YYYY'>
<small>التاريخ اللي اتقدّم فيه المستخلص فعلًا، مش تاريخ ضغط الزرار.
The date the claim was actually submitted, recorded by you.</small>
<button type='submit'>تقديم المستخلص وتجميد أرقامه —
Submit claim and freeze its figures</button>
</form></div>""")
        if claim["status"] in ("draft", "submitted"):
            blocks.append(f"""
<div class='card noprint'><h2>إضافة كشف حصر — Add measurement sheet</h2>
<form method='post' action='/claims/{claim_id}/measurement-sheets'>
<div class='grid'>
<div><label>البند *</label>{sheet_item_select}</div>
<div><label>المكان/المحور — Location/axis</label><input name='location'></div>
<div><label>الأبعاد — Dimensions</label><input name='dimensions'></div>
<div><label>العدد — Count</label><input name='count'></div>
<div><label>الكمية الناتجة — Quantity *</label>
<input name='quantity' required inputmode='decimal'></div>
<div><label>التاريخ — Date</label>
<input name='measured_on' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>الحاصر — Measured by</label><input name='measured_by'></div>
<div><label>ملاحظات — Notes</label><input name='notes'
 placeholder='مثال: تشمل كمية أعيد تنفيذها بعد رفضها'></div>
</div>
<label><input type='checkbox' name='confirm_sanity' value='1'>
أؤكد الكمية حتى لو الأبعاد × العدد مش مساوياها (تحويل وحدات مثلًا) —
confirm quantity even if dimensions x count differs (e.g. unit conversion)</label>
<button class='secondary' type='submit'>إضافة كشف الحصر — Add sheet</button>
</form></div>""")
        if claim["status"] == "submitted":
            blocks.append(f"""
<div class='card noprint'><h2>خصم الاستشاري — Consultant deduction</h2>
<p><small>سجّل خصم كام وليه. الكمية المخصومة من بند هتتشال من المعتمد،
والمستخلص الجاي هيبدأ من المعتمد مش من المطلوب.</small></p>
<form method='post' action='/claims/{claim_id}/deductions'>
<div class='grid'>
<div><label>البند — Item</label>{item_select}</div>
<div><label>كمية مخصومة — Quantity deducted</label>
<input name='qty_deducted' inputmode='decimal' value='0'></div>
<div><label>مبلغ مخصوم — Amount deducted</label>
<input name='amount_deducted' inputmode='decimal' value='0'></div>
<div><label>السبب مكتوب — Reason *</label>
<input name='reason' required placeholder='مثال: أعمال مرفوضة لحين إعادة الاختبار'></div>
</div>
<button class='secondary' type='submit'>تسجيل الخصم — Record deduction</button>
</form>
<form method='post' enctype='multipart/form-data'
action='/claims/{claim_id}/deductions' style='margin-top:1rem'>
{_encoding_select()}
<input type='file' name='deductions_file' accept='.csv,.xlsx'>
<button class='secondary' type='submit'>
استيراد خصومات من ملف — Import deductions file</button>
</form>
<form method='post' action='/claims/{claim_id}/return'
 style='margin-top:1rem'>
<label>تاريخ الإرجاع — Return date *</label>
<input name='return_date' required placeholder='YYYY-MM-DD أو DD/MM/YYYY'>
<label>سبب الإرجاع مكتوب — Return reason *</label>
<input name='return_reason' required
 placeholder='مثال: كشوف حصر بندين مرفوضة'>
<button class='secondary' type='submit'>تسجيل إرجاع المستخلص للتصحيح —
Record return for rework</button>
<small>النسخة المقدّمة هتفضل محفوظة زي ما هي، والتصليح في نسخة
معادة بنفس الرقم. The submitted version stays preserved; rework is a
new version of the same claim number.</small>
</form>
<form method='post' action='/claims/{claim_id}/unsubmit'
 style='margin-top:1rem'>
<button class='secondary' type='submit'>سحب التقديم للتصحيح —
Withdraw submission to correct it</button>
</form>
<form method='post' action='/claims/{claim_id}/certify'
 style='margin-top:1rem'>
<label>تاريخ الشهادة على الورق — Certificate date *</label>
<input name='certificate_date' required
 placeholder='YYYY-MM-DD أو DD/MM/YYYY'>
<small>استحقاق الدفع بيتحسب من التاريخ المسجل ده، مش من ضغط
الزرار. Payment due is counted from this recorded date, never from
a button press.</small>
<label><input type='checkbox' name='confirm_sanity' value='1'>
أؤكد أن مبلغ فروق الأسعار اليدوي صحيح حتى لو أكبر من قيمة العقد
المعدّلة كلها — confirm a manual price adjustment over the whole
revised contract value</label>
<label><input type='checkbox' name='confirm_negative_net' value='1'>
أؤكد اعتماد صافي سالب لو الخصم أكبر من المستخلص —
confirm a negative certified net</label>
<label><input type='checkbox' name='confirm_sheet_mismatch' value='1'>
أؤكد أي فرق بين مجموع كشوف حصر بند وكميته الحالية في المستخلص —
confirm a measurement-sheet total differing from the claimed
current quantity</label>
<label><input type='checkbox' name='confirm_overpaid' value='1'>
أؤكد اعتماد نسخة مصححة صافيها أقل من المدفوع على الأصلية
(الفرق مدفوع زيادة مستحق الرد) — confirm certifying a corrected
version below what was already paid (the difference is overpaid,
owed back)</label>
<button type='submit'>اعتماد المستخلص بالأرقام المعتمدة —
Certify claim at the certified figures</button>
</form></div>""")
            blocks.append(self._withholding_actions(claim))
        if claim["status"] == "returned":
            blocks.append(f"""
<div class='card noprint'><h2>مستخلص مرتجع — Returned claim</h2>
<p>اترجع بتاريخ {esc(claim.get("returned_date"))}:
{esc(claim.get("return_reason"))}. النسخة دي محفوظة زي ما اتقدّمت
ومش هتتعدل. اعمل نسخة معادة وصلّحها وقدّمها تاني، أو الغي الإرجاع
لو اتسجل بالغلط ولسه مفيش نسخة معادة.</p>
<form method='post' action='/claims/{claim_id}/rework'>
<button type='submit'>إنشاء نسخة معادة للتصحيح — Create reworked version</button>
</form>
<form method='post' action='/claims/{claim_id}/undo-return'
 style='margin-top:.6rem'>
<button class='secondary' type='submit'>إلغاء الإرجاع (اتسجل بالغلط) —
Undo return recorded by mistake</button>
</form></div>""")
        if claim["status"] == "certified":
            blocks.append(f"""
<div class='ok noprint'>المستخلص معتمد وأرقامه مجمّدة. إعادة طباعته بعد
مستخلصات لاحقة هتطلّع نفس أرقام الاعتماد. المستخلص الجاي بيبدأ من المعتمد.
Certified and frozen; the next claim starts from these figures.
<form method='post' action='/claims/{claim_id}/supersede'
 style='margin-top:.6rem'>
<button class='secondary' type='submit'>إصدار نسخة مصححة من المستخلص —
Issue a corrected version (original preserved)</button>
</form></div>""")
        if claim["status"] == "draft":
            blocks.append(f"""
<div class='card noprint'>
<form method='post' action='/claims/{claim_id}/cancel'>
<button class='secondary' type='submit'>إلغاء المسودة —
Cancel this draft claim</button>
</form></div>""")
        return "".join(blocks)

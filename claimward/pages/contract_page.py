"""Contract detail page handler."""

from __future__ import annotations

from ..money import Rounding, fmt
from .claim_blocks import paid_actually
from .common import (
    PageHost,
    Query,
    Response,
    Row,
    _encoding_select,
    _select,
    _settings_lines,
    error_page,
    esc,
    legacy_mismatch_warning,
    page,
)
from .contract_nav import grouped_links, monthly_links
from .contract_tables import boq_page_count, claims_table, items_table
from .contract_variations import variation_blocks
from .contracts import boq_reconciliation_block


def _unrepaired_forward_vo_warning(variations: list[Row]) -> str:
    """Warn, naming the VO, when an old file's certified record was
    not enough to repair a forward rate change's value on upgrade:
    the stored value was left as it was, never guessed."""
    names = [
        str(vo["number"])
        for vo in variations
        if vo.get("applied")
        and not vo.get("withdrawn")
        and any(
            line.get("rate_change_scope") == "from_now" and line.get("certified_qty_before") is None
            for line in vo.get("lines", [])
        )
    ]
    if not names:
        return ""
    joined = "، ".join(esc(name) for name in names)
    return (
        "<div class='warn'>تحذير: سجل الاعتماد في الملف القديم مش كفاية"
        f" نعرف منه الكمية المعتمدة قبل أمر التغيير {joined}، فاتسابت"
        " قيمته القديمة زي ما هي من غير تخمين — راجعها بالإيد. "
        "Warning: the certified record in this older file is not enough"
        f" to know the quantity certified before variation order {joined},"
        " so its stored value was left unchanged, never guessed —"
        " check it by hand.</div>"
    )


class ContractPageMixin(PageHost):
    def contract_page(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد غير موجود — contract not found"], status=404)
        rnd = Rounding(contract["rounding_rule"])
        items = self.store.list_items(contract_id)
        boq_total = self.store.boq_total(contract_id, rnd)
        revised = self.store.revised_contract_value(contract)
        claims = self.store.list_claims(contract_id)
        variations = self.store.list_variations(contract_id)
        previous, per_item = self.store.previous_position(contract_id)
        paid = paid_actually(self.store, contract_id)

        notice = ""
        if query.get("imported"):
            notice = f"<div class='ok'>تم استيراد {esc(query['imported'])} بند في المقايسة — BOQ items imported.</div>"
        elif query.get("vo"):
            notice = "<div class='ok'>تم تسجيل أمر التغيير — variation recorded.</div>"

        boq_page_raw = str(query.get("boq_page") or "1").strip()
        pages = boq_page_count(len(items))
        if not boq_page_raw.isdigit() or not 1 <= int(boq_page_raw) <= pages:
            return error_page(
                [
                    f"boq_page must be a whole number from 1 to {pages} "
                    f"for this contract's {len(items):,} BOQ items — "
                    "رقم صفحة بنود المقايسة بره النطاق"
                ],
                f"/contracts/{contract_id}",
            )
        items_html = items_table(contract_id, items, rnd, int(boq_page_raw))
        claims_html = claims_table(claims)
        vo_blocks = variation_blocks(variations, contract)

        body = f"""
<p><a href='/'>← كل العقود — All contracts</a></p>
<h1>{esc(contract["name"])}</h1>
{notice}
{legacy_mismatch_warning(per_item)}
{_unrepaired_forward_vo_warning(variations)}
<div class='card'>
<p>المشروع: {esc(contract["project"])} | المالك: {esc(contract["owner"])} |
الاستشاري: {esc(contract["consultant"])} |
مهندس المكتب الفني: {esc(contract.get("engineer") or "—")} |
البلد — Country: {esc(contract.get("country") or "مش مسجل — صحّحه من إعدادات العقد")} |
العملة: {esc(contract["currency"])}<br>
نظام العقد: {esc(contract["rule_set"])}<br>
قيمة العقد الأصلية: <span class='num'>{fmt(contract["contract_amount"])}</span>
| إجمالي المقايسة المستوردة: <span class='num'>{fmt(boq_total)}</span>
| القيمة بعد أوامر التغيير المعتمدة:
<span class='num'>{fmt(revised)}</span> {esc(contract["currency"])}
{boq_reconciliation_block(contract, boq_total, sum(1 for i in items if i["source"] == "boq"))}<br>
{_settings_lines(contract, revised)}<br>
المعتمد تراكميًا لحد دلوقتي:
<span class='num'>{fmt(previous["gross_cum"])}</span> |
صافي المعتمد — Net certified تراكميًا:
<span class='num'>{fmt(previous["net_paid_cum"])}</span> |
المدفوع فعلًا — Actually paid: <span class='num'>{fmt(paid)}</span> |
الباقي — Remaining: <span class='num'>{fmt(previous["net_paid_cum"] - paid)}</span><br>
</p>
</div>
{self._position_block(contract)}
{self._payments_block(contract)}
{monthly_links(contract_id)}
{grouped_links(contract_id)}
<h2>بنود المقايسة — Bill of quantities</h2>
{items_html}
<div class='card noprint'><h2>استيراد المقايسة من إكسيل — Import BOQ (.xlsx / .csv)</h2>
<p><small>الأعمدة: رقم البند، البيان، الوحدة، الكمية، الفئة — بالعربي أو
الإنجليزي. هتشوف معاينة وكل الغلطات برقم السطر قبل ما يتسجل أي حاجة،
وملف فيه غلطة مش هيستورد أي بند.
Columns: code, description, unit, quantity, rate (Arabic or English).
You preview every row and every error with its row number before anything
is saved; a file with errors imports nothing.</small></p>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/import-boq'>
{_encoding_select()}
<input type='file' name='boq_file' accept='.xlsx,.csv' required>
<button type='submit'>معاينة الاستيراد — Preview import</button>
</form></div>
<form method='post' action='/contracts/{contract_id}/reverse-boq'
 class='noprint'>
<button class='secondary' type='submit'>عكس استيراد المقايسة —
Reverse BOQ import</button>
<small>بيشتغل بس لو مفيش مستخلصات أو أوامر تغيير مبنية عليها.</small>
</form>
<h2>المستخلصات — Payment claims</h2>
{claims_html}
<div class='card noprint'><h2>فحص ملف حصر قبل إنشاء المستخلص —
Check a measurement file before creating a claim</h2>
<p><small>ارفع ملف الحصر هنا لفحصه ضد بنود المقايسة: كل الغلطات هتظهر
مرة واحدة برقم السطر، والفحص مش هيسجّل أي كمية ولا هيعمل مستخلص —
الاستيراد الفعلي بيتم جوه مسودة المستخلص. Check a measurement file
against the BOQ before any claim exists; checking records nothing and
creates no claim — import happens inside the draft claim.</small></p>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/check-measurements'>
{_encoding_select()}
<input type='file' name='measurements_file' accept='.csv,.xlsx' required>
<button class='secondary' type='submit'>فحص ملف الحصر —
Check measurement file</button>
</form></div>
{self._audit_block(contract_id)}
<form method='post' action='/contracts/{contract_id}/delete' class='noprint'>
<button class='secondary' type='submit'>حذف العقد (قبل أي مستخلص) —
Delete contract (only before any claim)</button>
</form>
<h2>أوامر التغيير — Variation orders</h2>
{"".join(vo_blocks) or "<p>لسه مفيش أوامر تغيير.</p>"}
<div class='card noprint'><h2>استيراد أمر تغيير من ملف —
Import variation order file</h2>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/import-variation'>
{_encoding_select()}
<label>لو أمر التغيير استخدم كود بند موجود بفئة مختلفة — VO reused code</label>
<select name='vo_resolution'>
<option value=''>— اسألني / ask me (قرار مطلوب) —</option>
<option value='additional_qty_boq_rate'>كمية إضافية من البند الحالي بفئة المقايسة</option>
<option value='rate_change'>تغيير فئة معتمد من دلوقتي — الكميات المعتمدة قبل كده بفئتها القديمة</option>
<option value='rate_change_includes_certified'>تغيير فئة معتمد يشمل الكميات المعتمدة قبل كده — الفرق سطر مسمّى في المستخلص الجاي</option>
</select>
<label><input type='checkbox' name='confirm_full_qty_rate_change' value='1'> أؤكد إن الكمية المضافة تساوي كمية البند كلها مع تغيير فئة (الكمية هتتضاعف) — confirm added qty equals the whole item qty with a rate change</label>
<label><input type='checkbox' name='confirm_sanity' value='1'> أؤكد قيمة أمر التغيير حتى لو أكبر من 10 أضعاف قيمة العقد الأصلية — confirm VO value over 10x contract amount</label>
<p><small>كمية أمر التغيير هي الزيادة بس؛ 0 = تغيير فئة بس — qty_delta is the increase only; 0 = rate change only.</small></p>
<input type='file' name='variation_file' accept='.csv,.xlsx' required>
<button class='secondary' type='submit'>استيراد أمر التغيير</button>
</form></div>
<div class='card noprint'><h2>أمر تغيير جديد — New variation order</h2>
<form method='post' action='/contracts/{contract_id}/variations'>
<div class='grid'>
<div><label>رقم أمر التغيير — VO number *</label>
<input name='number' required></div>
<div><label>العنوان — Title</label><input name='title'></div>
<div><label>معتمد؟ — Approved?</label>
{_select("approved", [("yes", "معتمد — approved"), ("no", "لسه غير معتمد — not yet approved")])}</div>
<div><label>تاريخ التعليم — Instruction date</label>
<input name='instruction_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>تاريخ الاعتماد — Approval date</label>
<input name='approval_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>مرجع الاعتماد — Approval reference</label>
<input name='approval_ref'></div>
</div>
<p><small>بنود أمر التغيير، سطر لكل بند بالصيغة:
<code>code, description, unit, qty_delta, rate</code> — بند موجود اكتب رقمه
وتغيّر الكمية (ممكن سالب؛ 0 = تغيير فئة بس)، والفئة بس لو اتغيرت؛ بند جديد اكتب بيانه ووحدته
وكميته وفئته. One line per item; existing code + quantity change, or a new
item with description, unit, quantity and rate.</small></p>
<textarea name='lines' rows='5' cols='80' required
placeholder='VO-1, عزل مائي Waterproofing, m2, 250, 180'></textarea>
<label>لو أمر التغيير استخدم كود بند موجود بفئة مختلفة — VO reused code at a different rate</label>
<select name='vo_resolution'>
<option value=''>— اسألني / ask me (قرار مطلوب) —</option>
<option value='additional_qty_boq_rate'>كمية إضافية من البند الحالي بفئة المقايسة</option>
<option value='rate_change'>تغيير فئة معتمد من دلوقتي — الكميات المعتمدة قبل كده بفئتها القديمة</option>
<option value='rate_change_includes_certified'>تغيير فئة معتمد يشمل الكميات المعتمدة قبل كده — الفرق سطر مسمّى في المستخلص الجاي</option>
</select>
<label><input type='checkbox' name='confirm_full_qty_rate_change' value='1'> أؤكد إن الكمية المضافة تساوي كمية البند كلها مع تغيير فئة (الكمية هتتضاعف) — confirm added qty equals the whole item qty with a rate change</label>
<label><input type='checkbox' name='confirm_sanity' value='1'> أؤكد قيمة أمر التغيير حتى لو أكبر من 10 أضعاف قيمة العقد الأصلية — confirm VO value over 10x contract amount</label>
<p><button type='submit'>تسجيل أمر التغيير — Record variation</button></p>
</form></div>"""
        return page(contract["name"], body)

"""Home page handler."""

from __future__ import annotations

from ..domain import ADVANCE_RECOVERY_METHODS, RETENTION_RELEASE_MODES
from ..money import ROUNDING_RULES, fmt
from .common import PageHost, Response, _price_fields, _rule_source_links, _select, esc, page


class HomeMixin(PageHost):
    def home(self) -> Response:
        contracts = self.store.list_contracts()
        rows = "".join(
            f"<tr><td><a href='/contracts/{c['id']}'>{esc(c['name'])}</a></td>"
            f"<td>{esc(c['project'])}</td><td>{esc(c['owner'])}</td>"
            f"<td>{esc(c['currency'])}</td>"
            f"<td class='num'>{fmt(c['contract_amount'])}</td></tr>"
            for c in contracts
        )
        listing = (
            "<table><tr><th>العقد Contract</th><th>المشروع Project</th>"
            "<th>المالك Owner</th><th>العملة Currency</th>"
            f"<th>قيمة العقد Amount</th></tr>{rows}</table>"
            if contracts
            else "<p>لسه مفيش عقود. أنشئ أول عقد من النموذج اللي تحت — "
            "No contracts yet; create the first one below.</p>"
        )
        body = f"""
<h1>Claimward — المستخلصات الشهرية</h1>
<p>برنامج المكتب الفني للمقاول: مقايسة، حصر شهري، أوامر تغيير معتمدة،
مستخلص بمحتجز واسترداد دفعة مقدمة وغرامة تأخير، وخصم الاستشاري —
والمستخلص اللي بعده يبدأ من المعتمد مش من المطلوب.</p>
{listing}
<p><a href='/portfolio'>كل العقود — Portfolio</a> | <a href='/workload'>حمل الشغل — Workload</a> | <a href='/report'>تقرير ربع سنوي / سنوي — Quarterly / annual report</a> |
<a href='/backup'>نسخة احتياطية — Backup download</a></p>
<div class='card'><h2>استرجاع نسخة — Restore backup</h2>
<p><small>الاسترجاع بيتحقق من سلامة الملف وبيحذّر لو النسخة أقدم من
شغل معتمد حالي (rollback) ولازم تأكيد صريح.</small></p>
<form method='post' action='/restore' enctype='multipart/form-data'>
<input type='file' name='backup_file' required>
<label><input type='checkbox' name='confirm_rollback' value='1'>
أؤكد الاسترجاع حتى لو رجّع شغل معتمد — confirm rollback</label>
<button>استرجاع Restore</button></form></div>
<div class='card'><h2>عقد جديد — New contract</h2>
<p><small>كل نسبة ومعدل هنا من عقدك الموقّع. البرنامج مش هيقترح قيمة
ولا هيستخدم قيمة افتراضية مستخبية: اللي ما تختاروش هيتطلب منك.
Every percentage and rate comes from your signed contract; nothing is
pre-filled or assumed.</small></p>
<form method='post' action='/contracts'>
<div class='grid'>
<div><label>اسم العقد — Contract name *</label>
<input name='name' required></div>
<div><label>المشروع — Project</label><input name='project'></div>
<div><label>المالك — Owner</label><input name='owner'></div>
<div><label>الاستشاري — Consultant</label><input name='consultant'></div>
<div><label>مهندس المكتب الفني الحالي — Current technical-office engineer</label>
<input name='engineer'></div>
<div><label>شهر بداية السنة المالية — Fiscal year start month *</label>
{_select("fiscal_year_start_month", [(str(m), f"{m}") for m in range(1, 13)])}
<small>إعداد باسمك للتقارير ربع السنوية؛ البرنامج مش هيخمنه.
Your named setting for quarterly reports; never assumed.</small></div>
<div><label>رقم العقد — Contract number</label>
<input name='contract_number'></div>
<div><label>المقاول — Contractor</label><input name='contractor'></div>
<div><label>عنوان المقاول — Contractor address</label>
<input name='contractor_address'></div>
<div><label>المستفيد من الدفع — Payee (لو مختلف)</label>
<input name='payee'></div>
<div><label>جهة الاتصال للاستفسار — Contact</label>
<input name='contact'></div>
<div><label>البلد — Country *</label>
<input name='country' required placeholder='اكتب بلد العقد'>
<small>إعداد باسمك لكل عقد؛ البرنامج مش هيخمن البلد ولا هيستخدم
قيمة افتراضية. Your named setting per contract; never assumed.</small></div>
<div><label>العملة — Currency * (مثال: جنيه مصري EGP)</label>
<input name='currency' required placeholder='اكتب عملة العقد'></div>
<div><label>نظام العقد — Contract rule set *</label>
{
            _select(
                "rule_set",
                [
                    (
                        "World Bank SPD Small Works (September 2025)",
                        "World Bank SPD Small Works — نسخة سبتمبر 2025 (الأحدث)",
                    ),
                    ("World Bank SPD Small Works (Dec 2019)", "World Bank SPD Small Works — نسخة ديسمبر 2019"),
                    (
                        "FAR construction clauses (52.232-5 / 52.232-27)",
                        "FAR 52.232-5 / 52.232-27 — بنود البناء الأمريكية",
                    ),
                    ("other", "نظام آخر — أكتبه في اسم العقد / other (name it)"),
                ],
            )
        }
{_rule_source_links()}</div>
<div><label>قيمة العقد الأصلية — Original contract amount *</label>
<input name='contract_amount' required inputmode='decimal'></div>
<div><label>تاريخ الإتمام التعاقدي — Completion date</label>
<input name='completion_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>نسبة المحتجز % — Retention % *</label>
<input name='retention_pct' required inputmode='decimal'
 placeholder='من عقدك — اكتب 0 لو مفيش محتجز'></div>
<div><label>صرف المحتجز — Retention release *</label>
{_select("retention_release_mode", list(RETENTION_RELEASE_MODES.items()))}</div>
<div><label>الدفعة المقدمة — Advance payment *</label>
{
            _select(
                "advance_kind",
                [
                    ("percent", "نسبة % من قيمة العقد — % of contract amount"),
                    ("amount", "مبلغ ثابت — fixed amount"),
                    ("none", "مفيش دفعة مقدمة — no advance payment"),
                ],
            )
        }</div>
<div><label>قيمة الدفعة المقدمة (% أو مبلغ) — Advance value</label>
<input name='advance_value' inputmode='decimal'></div>
<div><label>طريقة استرداد الدفعة — Advance recovery method *</label>
{_select("advance_recovery_method", list(ADVANCE_RECOVERY_METHODS.items()))}</div>
<div><label>قيمة الاسترداد (% من الحالي، أو عدد الأقساط) —
Recovery value</label>
<input name='advance_recovery_value' inputmode='decimal'></div>
<div><label>غرامة التأخير — Delay damages rate *</label>
{
            _select(
                "ld_rate_kind",
                [
                    ("amount_per_day", "مبلغ عن كل يوم — amount per day"),
                    ("percent_per_day", "نسبة % من قيمة العقد عن كل يوم — % per day"),
                    ("none", "مفيش غرامة تأخير — no delay damages"),
                ],
            )
        }</div>
<div><label>قيمة معدل الغرامة — Damages rate value</label>
<input name='ld_rate_value' inputmode='decimal'></div>
<div><label>حد الغرامة الأقصى — Delay damages cap *</label>
{
            _select(
                "ld_cap_kind",
                [
                    ("amount", "مبلغ أقصى — maximum amount"),
                    ("percent", "نسبة % من قيمة العقد — % of contract value"),
                    ("none", "بدون حد أقصى في العقد — no cap in the contract"),
                ],
            )
        }</div>
<div><label>قيمة الحد الأقصى — Cap value</label>
<input name='ld_cap_value' inputmode='decimal'></div>
<div><label>أساس حساب النسب — Percentage basis *</label>
{
            _select(
                "ld_cap_basis",
                [
                    ("original", "قيمة العقد الأصلية — original contract amount"),
                    ("revised", "القيمة بعد أوامر التغيير المعتمدة — revised value"),
                ],
            )
        }</div>
<div><label>فترة ضمان العيوب (يوم) — Defects liability period (days) *</label>
<input name='defects_liability_days' inputmode='numeric'
 placeholder='بالأيام كما في PCC 38.1 من عقدك — اكتب 0 لو مفيش فترة ضمان'>
<small>الشروط الخاصة PCC لبند GCC 38.1 بتحدد فترة ضمان العيوب بعدد
أيام بالضبط، فاكتب الرقم كما هو من عقدك الموقّع. The PCC for GCC 38.1
states the defects liability period as an exact number of days; enter
that number from your signed contract.</small></div>
<div><label>أو فترة ضمان العيوب (شهر) — Or defects liability period (months)</label>
<input name='defects_liability_months' inputmode='numeric'
 placeholder='للعقود المسجلة بالشهور بس — واحدة من الاتنين، مش الاتنين'></div>
<div><label>مكافأة الإنهاء المبكر (GCC 52.1) — Early-completion bonus</label>
{
            _select(
                "bonus_rate_kind",
                [
                    ("amount_per_day", "مبلغ عن كل يوم تقويمي بدري — amount per early calendar day"),
                    ("percent_per_day", "نسبة % من سعر العقد النهائي عن كل يوم — % of final contract price per day"),
                    ("none", "مفيش مكافأة في العقد — no bonus in the contract"),
                ],
                required=False,
            )
        }
<small>سيبها فاضية لو لسه ما سجلتهاش؛ البرنامج مش هيخمنها ولا ينسخها من الغرامة — leave blank if not recorded yet; never guessed or copied from damages.</small></div>
<div><label>قيمة معدل المكافأة — Bonus rate value</label>
<input name='bonus_rate_value' inputmode='decimal'></div>
<div><label>حد المكافأة الأقصى — Bonus cap</label>
{
            _select(
                "bonus_cap_kind",
                [
                    ("amount", "مبلغ أقصى — maximum amount"),
                    ("percent", "نسبة % من سعر العقد النهائي — % of final contract price"),
                    ("none", "بدون حد أقصى في العقد — no cap in the contract"),
                ],
                required=False,
            )
        }</div>
<div><label>قيمة حد المكافأة — Bonus cap value</label>
<input name='bonus_cap_value' inputmode='decimal'></div>
<div><label>أساس نسبة المكافأة — Bonus percentage basis</label>
{
            _select(
                "bonus_cap_basis",
                [
                    ("original", "قيمة العقد الأصلية — original contract amount"),
                    ("revised", "السعر النهائي بعد أوامر التغيير — revised/final contract price"),
                ],
                required=False,
            )
        }</div>
<div><label>استحقاق الدفع بعد الشهادة (يوم) —
Payment due days after certificate *</label>
<input name='payment_due_days' required inputmode='numeric'
 placeholder='من عقدك، مثال 28 في GCC 45.1'></div>
<div><label>قاعدة إعادة التسعير عند تجاوز الكمية —
Overrun re-rating rule *</label>
{
            _select(
                "rerate_mode",
                [
                    (
                        "adjustment_decision",
                        "تُعدَّل الفئة بقرار معتمد إذا تجاوزت الكمية النهائية الحدين اللي تحت "
                        "(GCC 41.1) — adjusted rate by approved decision past both thresholds",
                    ),
                    ("no_adjustment", "مفيش إعادة تسعير في العقد — no re-rating in this contract"),
                ],
            )
        }</div>
<div><label>حد اختلاف الكمية % — Quantity-difference threshold %</label>
<input name='rerate_qty_threshold_pct' inputmode='decimal'
 placeholder='من عقدك، مثال 25 في GCC 41.1'></div>
<div><label>حد قيمة التغيير % من قيمة العقد الأولية —
Change-value threshold % of initial contract price</label>
<input name='rerate_value_threshold_pct' inputmode='decimal'
 placeholder='من عقدك، مثال 1 في GCC 41.1'></div>
{_price_fields()}
<div><label>قاعدة التقريب — Rounding rule *</label>
{_select("rounding_rule", list(ROUNDING_RULES.items()))}</div>
</div>
<p><button type='submit'>إنشاء العقد — Create contract</button></p>
</form></div>"""
        return page("المستخلصات", body)

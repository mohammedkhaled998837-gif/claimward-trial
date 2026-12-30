# Claimward — checklist for the printed/exported claim pack
# قائمة مراجعة المستخلص المطبوع والمصدَّر وكشوف الحصر

This is the checklist for the document pack the technical-office engineer
(مهندس المكتب الفني) prints or exports so that the engineer and the owner's
consultant (استشاري المالك) can check and sign it: the payment claim
(المستخلص), the item table, the measurement sheets (كشوف الحصر), and the
supporting statements.

## How to read the grounding tags

Every requirement below carries one of these tags, so nobody mistakes a
layout choice for a contract rule:

- **[User's day]** — required by the engineer's working day in
  `docs/user-day.md` (import BOQ, enter measured quantities, add approved
  variation orders, compute previous/current/cumulative, record the
  consultant's deduction with its reason, next claim starts from certified,
  final claim).
- **[SPD GCC n]** — World Bank SPD Small Works, September 2025 version (the
  version recorded in `docs/sources.md`), General Conditions clause *n*:
  https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt
- **[FAR 52.232-5]** — Payments under Fixed-Price Construction Contracts:
  https://www.acquisition.gov/far/52.232-5
- **[FAR 52.232-27]** — Prompt Payment for Construction Contracts:
  https://www.acquisition.gov/far/52.232-27
- **[Presentation]** — a presentation need of the user (the engineer and the
  consultant need to see it to sign), **not** a rule from any source above.
  The user's contract or office practice decides its exact form.

Numbers that come from the signed contract — retention %, advance % or
amount, delay-damages rate and cap, currency, rounding rule — are printed
**as actually used on this claim**, taken from the named contract settings.
No percentage in this checklist is a default or a suggestion; if a setting
is missing, the claim is not printed until the user supplies it.
[User's day; SPD GCC 50, 51, 53 — the numbers live in the contract's
Particular Conditions, not in the GCC]

---

## 1. Document identification — بيانات المستخلص

- [ ] Claim number (رقم المستخلص) and whether it is an interim claim
      (مستخلص جارٍ / شهري) or the final claim (المستخلص الختامي).
      [User's day; Presentation]
- [ ] Claim period: from date and to date (فترة المستخلص: من / إلى), and the
      submission date (تاريخ التقديم). [User's day; Presentation]
- [ ] Project name (اسم المشروع), contract name and contract number
      (اسم العقد ورقمه). [User's day; FAR 52.232-27 proper-invoice contents
      include the contract/order number]
- [ ] Owner/employer (المالك / جهة الإسناد), contractor (المقاول), and
      consultant (الاستشاري) names as recorded on the contract.
      [User's day; Presentation]
- [ ] Contractor name and address, payee name and address if different
      (اسم وعنوان المقاول والمستفيد من الدفع), and a contact for questions
      about the claim (جهة الاتصال للاستفسار عن المستخلص).
      [FAR 52.232-27 proper invoice; Presentation otherwise]
- [ ] Document state printed on the pack: **claimed** (المطلوب) as submitted,
      or **certified** (المعتمد) after the consultant's review — never an
      unlabelled mixture of the two (see §9). [User's day; SPD GCC 44]
- [ ] Revision/version of the printed pack and the date it was generated
      (إصدار المستند وتاريخ إصداره), so a reprint can be told apart from the
      version that was signed. [Presentation]
- [ ] Page numbers "page X of Y" (صفحة س من ص) and a list of attachments
      (قائمة المرفقات: كشوف الحصر، أوامر التغيير، …). [Presentation]

## 2. Named contract settings actually used — إعدادات العقد المستخدمة فعلًا

Printed on the claim itself, not buried in program settings, so the
consultant signs knowing exactly which numbers produced the money:

- [ ] Rule set name (مجموعة القواعد / صيغة العقد), e.g. "World Bank SPD
      Small Works" or "FAR construction clauses", with the version where
      the source has one. The two rule sets differ (notably on retention)
      and must never be blended silently. [User's day; SPD GCC 44–51;
      FAR 52.232-5; FAR 52.232-27]
- [ ] Currency (العملة): name and code, as chosen by the user — never
      assumed. If the contract pays in more than one currency, the
      proportion and exchange rate used for this claim.
      [User's day; SPD GCC 45.3, 48]
- [ ] Retention percentage (نسبة المحتجز / التأمين المحتجز) from the signed
      contract, and the amount it was applied to on this claim (the base).
      [User's day; SPD GCC 50.1 — proportion stated in the Particular
      Conditions; FAR 52.232-5(e) — retainage only under its conditions,
      so under a FAR setting the printed basis must say why retention was
      or was not taken]
- [ ] Advance payment (الدفعة المقدمة): percentage or amount from the
      contract, amount actually paid, and the recovery method used
      (طريقة الاسترداد — e.g. a fixed percentage of each interim claim, or
      proportionate deduction following the schedule of completed
      percentages). [User's day; SPD GCC 53]
- [ ] Delay-damages terms (غرامة التأخير): rate per day (قيمة الغرامة عن
      اليوم), the cap (الحد الأقصى للغرامة), and the intended completion
      date they run from (تاريخ الإتمام التعاقدي).
      [User's day; SPD GCC 51 — rate and maximum are contract numbers]
- [ ] Rounding rule (قاعدة التقريب) in words: what is rounded (each line,
      each total), to how many decimals, and how halves are treated; and
      that totals are the sum of the rounded lines if that is the rule.
      Money is Decimal; the rule is the user's written choice — no source
      above specifies one. [User's day]
- [ ] Original contract price (قيمة العقد الأصلية), approved variation
      orders total (إجمالي أوامر التغيير المعتمدة), and revised contract
      value (قيمة العقد المعدّلة) — three separate figures, so "how much
      has the contract grown?" is answerable from the claim face.
      [User's day; SPD GCC 40, 42]

## 3. Claim summary — ملخص المستخلص

The money lines, in this order, each labelled in Arabic and English, each
showing this claim and cumulative-to-date where the consultant needs both:

- [ ] Gross value of work executed to date (إجمالي قيمة الأعمال المنفذة حتى
      تاريخه) — cumulative measured quantity × rate, item by item (§4).
      [User's day; SPD GCC 40, 44.3–44.5; FAR 52.232-5(b) estimates of
      work accomplished]
- [ ] Less: cumulative amount previously **certified** (يُخصم: إجمالي المعتمد
      السابق) — the claim is the value executed less what was already
      certified, never less what was merely claimed.
      [User's day; SPD GCC 44.1]
- [ ] Gross amount of this claim (إجمالي قيمة مستخلص الشهر قبل الخصومات).
      [User's day]
- [ ] Less: retention withheld on this claim (المحتجز من هذا المستخلص),
      with the % and base from §2, and cumulative retention held to date
      (إجمالي المحتجز حتى تاريخه). [User's day; SPD GCC 45.1, 50.1;
      FAR 52.232-5(e)]
- [ ] Less: advance-payment recovery on this claim (استرداد الدفعة المقدمة
      من هذا المستخلص), cumulative recovered (إجمالي المسترد), and advance
      balance remaining after this claim (المتبقي من الدفعة المقدمة) —
      recovery never exceeds the balance outstanding.
      [User's day; SPD GCC 45.1, 53.3]
- [ ] Less: delay damages deducted on this claim (غرامة التأخير المخصومة من
      هذا المستخلص), with the days and reason shown (§7), and cumulative
      damages deducted to date (إجمالي الغرامات المخصومة) so damages are
      never deducted twice. [User's day; SPD GCC 51]
- [ ] Less: any other deduction or withholding (خصومات أخرى), each as its
      own line with amount, cause, and release condition — never folded
      into another line. This covers, where the contract has them,
      uncorrected-defect costs, withholding for unperformed obligations,
      tax adjustments, and price adjustment.
      [SPD GCC 39, 44.6–44.9, 47, 49; Presentation for the layout]
- [ ] **Net amount payable on this claim** (صافي المستحق صرفه في هذا
      المستخلص), in figures and, if the office requires it, in words
      (بالأرقام والحروف). [User's day; Presentation for the words]
- [ ] Cumulative net certified/paid to date including this claim (إجمالي
      صافي المعتمد / المصروف حتى تاريخه شاملًا هذا المستخلص).
      [User's day; Presentation]
- [ ] Payment due date (تاريخ استحقاق الصرف) under the named rule set:
      certificate date plus the contract's payment period (SPD: within
      28 days of the certificate, GCC 45.1; FAR progress payment: 14 days
      after the proper request is received, 52.232-27). Printed as a date,
      with the rule named next to it — the period is a rule-set setting,
      not a universal number. [SPD GCC 45.1; FAR 52.232-27]

## 4. Item-by-item table — جدول بنود الأعمال

One row per BOQ item (بند) and per approved variation-order item, grouped
so original items and VO items are distinguishable:

- [ ] Item code (كود البند) and description (بيان الأعمال) in the language(s)
      of the BOQ — Arabic, English, or both as imported. [User's day]
- [ ] Unit (الوحدة) and rate (الفئة / سعر الوحدة). An item with no rate
      entered is not paid under SPD GCC 45.4, so a blank rate on a claimed
      row must be visible, never silently zero. [User's day; SPD GCC 45.4]
- [ ] BOQ quantity (كمية المقايسة) and BOQ amount (قيمة البند بالمقايسة).
      [User's day; SPD GCC 40]
- [ ] Previous certified quantity and amount (الكمية والقيمة المعتمدة
      السابقة). [User's day; SPD GCC 44.1]
- [ ] Current quantity and amount (كمية وقيمة الشهر الحالي).
      [User's day; SPD GCC 44.1]
- [ ] Cumulative quantity and amount (الكمية والقيمة التراكمية حتى تاريخه),
      equal to previous + current on every row. [User's day]
- [ ] Percentage complete per item (نسبة الإنجاز للبند) where the office
      uses it. [Presentation]
- [ ] Overrun flag (تجاوز كمية المقايسة): any item whose cumulative
      quantity passes its BOQ quantity is visibly flagged with the excess
      quantity and percentage — not capped, not hidden. Where the rule set
      has a re-rating threshold (SPD GCC 41: final quantity differing by
      more than the stated threshold, with the stated contract-price
      condition), the flag says the threshold is crossed and the rate
      actually used; a re-rated item shows the adjusted rate and its
      approval reference, entered by the user, never computed silently.
      [User's day; SPD GCC 41]
- [ ] Negative current quantity (كمية سالبة في الشهر) — e.g. an item
      previously certified now reduced in light of later information —
      shown as a negative line with its reason, not netted away inside
      another item. [SPD GCC 44.6; User's day]
- [ ] Subtotals per section/group (مجاميع الأقسام) if the BOQ is grouped,
      and the table total tying exactly to the gross figures in §3.
      [Presentation; User's day for the tie-out]
- [ ] Items with no work this month either shown with zero current or
      omitted by a stated rule — the pack says which, so a missing row is
      never ambiguous. [Presentation]

## 5. Measurement sheets — كشوف الحصر

Behind every current quantity, so the consultant can re-measure:

- [ ] One sheet (or sheet section) per item claimed this month, headed with
      the item code and description matching §4 exactly (كود وبيان البند).
      [User's day; Presentation]
- [ ] For each measurement line: location/axis (الموقع / المحور), dimensions
      (الأبعاد), count (العدد), the arithmetic that produces the quantity
      (طريقة الحساب), and the resulting quantity (الكمية الناتجة) with its
      unit. [User's day]
- [ ] Sheet subtotal (إجمالي كشف الحصر للبند) tying exactly to the current
      quantity in §4 — or, if the sheet records cumulative measurement,
      tying to the cumulative quantity, with the sheet saying which.
      [User's day; Presentation]
- [ ] Date measured (تاريخ الحصر) and who measured (القائم بالحصر), and who
      checked it (المراجع) where the office records a checker.
      [User's day; Presentation]
- [ ] References to sketches, drawings, or photos relied on (مرجع الرسومات /
      الصور) where they exist. [Presentation]
- [ ] Re-measured or rectified work (أعمال أُعيد حصرها بعد إصلاح) identified
      as such, with a reference to the earlier deduction it answers (§9),
      so re-claimed work is never mistaken for new work. [User's day]
- [ ] Quantities keep the decimals the measurement needs (e.g. tonnes to
      three decimals); rounding applies to money by the §2 rule, and the
      sheet does not round quantities behind the consultant's back.
      [User's day]

## 6. Variation orders — أوامر التغيير

- [ ] Summary of approved variation orders (أوامر التغيير المعتمدة): VO
      number (رقم أمر التغيير), approval date and reference (تاريخ ومرجع
      الاعتماد), description (البيان), VO value (قيمة أمر التغيير), value
      executed to date (المنفذ حتى تاريخه), and value executed this claim
      (المنفذ في هذا المستخلص). [User's day; SPD GCC 42]
- [ ] Rate basis per VO item: BOQ rate or new rate (أساس التسعير: فئة
      المقايسة أو فئة مستجدة), with the quotation/approval reference for a
      new rate. [SPD GCC 42]
- [ ] Unapproved instructions (تعليمات غير معتمدة بعد), if recorded at all,
      listed separately and kept out of every money total until approval
      is recorded. [User's day]
- [ ] Compensation events / other contract-price adjustments (أحداث
      التعويض وتعديلات قيمة العقد), where the contract has them: cause,
      amount, and effect on contract value and/or completion date.
      [SPD GCC 46; Presentation for the layout]

## 7. Retention, advance, and delay-damages statements
## كشوف المحتجز والدفعة المقدمة وغرامة التأخير

Each statement reconciles opening balance → this claim → closing balance:

- [ ] Retention statement (كشف المحتجز): cumulative withheld before this
      claim, withheld on this claim, released to date (المفرج عنه), any
      retention substituted by a bank guarantee (المستبدل بخطاب ضمان), and
      balance still held (رصيد المحتجز المتبقي) with its release condition
      (شرط الإفراج). Under SPD GCC 50.2 half is repaid on the Certificate
      of Completion and half after the Defects Liability Period with all
      notified defects corrected; under FAR 52.232-5(e) release follows
      satisfactory progress / substantial completion — the statement names
      the rule set it is following. [User's day; SPD GCC 50;
      FAR 52.232-5(e)]
- [ ] Advance statement (كشف الدفعة المقدمة): advance paid and its date,
      guarantee reference if recorded (مرجع خطاب ضمان الدفعة المقدمة),
      cumulative recovered before this claim, recovered on this claim by
      the §2 method, and balance remaining (المتبقي). Total recovered
      never exceeds the advance paid. [User's day; SPD GCC 53]
- [ ] Delay-damages statement (كشف غرامة التأخير): intended completion date
      (تاريخ الإتمام التعاقدي), any extension of time granted (مدد الإطالة
      المعتمدة) and the revised date, days late charged (أيام التأخير
      المحسوبة), rate per day, cap, damages for this claim, cumulative
      deducted, and cap headroom remaining (المتبقي حتى الحد الأقصى). The
      reason damages apply this month is written, not implied. If an
      extension is granted after damages were deducted, the correction
      appears as its own line in the next claim, not as an edit of this
      one. [User's day; SPD GCC 51]
- [ ] If no delay damages apply, the statement still appears or the summary
      says "none this claim" (لا توجد غرامة هذا الشهر) — silence is not a
      statement. [Presentation]

## 8. Cross-checks the pack must pass before printing
## مراجعات حسابية قبل الطباعة

- [ ] Every row: previous + current = cumulative, for quantity and amount.
      [User's day]
- [ ] Item-table current total = gross amount of this claim in §3;
      cumulative total = gross value executed to date. [User's day]
- [ ] Summary arithmetic: gross − retention − advance recovery − delay
      damages − other deductions = net payable, to the smallest currency
      unit under the §2 rounding rule. [User's day]
- [ ] Cumulative columns reconcile with the previous claim's certified
      figures — the pack names the previous claim number it starts from
      (المستخلص السابق المعتمد). [User's day; SPD GCC 44.1]
- [ ] No blank money cell where a figure belongs: zero is printed as zero
      (or a stated dash convention), never left empty to be filled in by
      hand after signing. [Presentation]

## 9. Claimed versus certified — المطلوب مقابل المعتمد

The distinction the whole program pivots on:

- [ ] As submitted, the pack is labelled **claimed** (المطلوب) with the net
      amount claimed (صافي المطلوب). [User's day]
- [ ] After review, the certified copy (النسخة المعتمدة) shows, per
      deduction: item (البند), quantity deducted (الكمية المخصومة) and/or
      amount deducted (قيمة الخصم), and the **written reason** (سبب الخصم —
      rejected work أعمال مرفوضة, missing test اختبار ناقص, re-measurement
      إعادة حصر, …). [User's day; SPD GCC 44.2–44.6 — the certifier
      determines the value of work executed and may reduce previously
      certified items]
- [ ] Certified gross and certified net (إجمالي وصافي المعتمد) next to the
      claimed figures, and the total difference (إجمالي الفرق بين المطلوب
      والمعتمد). [User's day]
- [ ] A statement on the certified copy that the next claim's "previous"
      starts from these certified figures (يبدأ المستخلص التالي من المعتمد
      وليس من المطلوب). [User's day; SPD GCC 44.1]
- [ ] The claimed version is preserved as submitted; certification creates
      the certified record, it does not overwrite the claim.
      [User's day; Presentation]
- [ ] Under a FAR setting: the contractor's signed certification
      (إقرار المقاول) required by FAR 52.232-5(c) accompanies every
      progress-payment request — amounts only for conforming performance,
      subcontractors/suppliers paid from previous payments, exclusions
      stated — or payment shall not be made. The itemization substantiating
      the request (amounts by element of work; subcontractor amounts and
      amounts previously paid to them) is included where that rule set
      applies. [FAR 52.232-5(b)–(c)]

## 10. Signatures and dates — التوقيعات والتواريخ

- [ ] Prepared by: technical-office engineer (إعداد: مهندس المكتب الفني) —
      name, signature, date (الاسم والتوقيع والتاريخ). [User's day;
      Presentation]
- [ ] Contractor's authorized signatory (المقاول / المفوض بالتوقيع) — name,
      signature, date, and stamp if the office uses one (الختم).
      [Presentation; FAR 52.232-5(c) for the signed certification]
- [ ] Consultant / Project Manager / Contracting Officer certification block
      (اعتماد الاستشاري / مدير المشروع): certified amount in figures (قيمة
      المعتمد بالأرقام), name, signature, date of certification (تاريخ
      الاعتماد) — the date the payment period in §3 runs from.
      [User's day; SPD GCC 44.2, 45.1; FAR 52.232-5(b)]
- [ ] Owner/employer approval block (اعتماد المالك) where the contract
      requires it. [Presentation — the sources above put certification
      with the Project Manager / Contracting Officer; an extra owner block
      is office practice, not a rule]
- [ ] Each signature block states what the signer is signing: claim as
      submitted, or amount as certified (التوقيع على المطلوب أو على
      المعتمد) — one block never serves both. [Presentation; User's day]

## 11. Final claim — المستخلص الختامي (differences from an interim claim)

Everything above, plus:

- [ ] Labelled final (ختامي) on every page, with the completion /
      taking-over dates (تاريخ الإتمام / الاستلام الابتدائي) and the
      Certificate of Completion reference. [User's day; SPD GCC 57]
- [ ] Final cumulative quantity per item against BOQ quantity, overruns and
      underruns shown plainly (الكميات النهائية مقابل كميات المقايسة:
      الزيادة والنقص). [User's day; SPD GCC 41]
- [ ] Final contract value actually earned (القيمة النهائية المستحقة
      للعقد): work done at contract and VO rates; total certified to date
      (إجمالي المعتمد); total net paid including this claim (إجمالي صافي
      المصروف شاملًا هذا المستخلص) — the three closing numbers.
      [User's day]
- [ ] Retention settlement (تسوية المحتجز): total withheld, released with
      this claim, released earlier, and any balance still held with the
      condition and expected date for its release (e.g. the second half
      after the Defects Liability Period under SPD GCC 50.2) — a remaining
      balance is shown, never forgotten. [User's day; SPD GCC 50.2]
- [ ] Advance settlement (تسوية الدفعة المقدمة): total advance paid, total
      recovered including this claim — equal, with the final recovery
      exactly the remaining balance, never an overshoot.
      [User's day; SPD GCC 53]
- [ ] Delay-damages settlement (تسوية غرامة التأخير): total days late,
      rate, cap check, total deducted including this claim, any balance
      still to deduct or refund. [User's day; SPD GCC 51]
- [ ] Detailed final account (الحساب الختامي التفصيلي) of the total amount
      the contractor considers payable, submitted before the end of the
      Defects Liability Period under SPD GCC 59, with the Defects
      Liability Certificate (شهادة فترة الضمان / إصلاح العيوب) reference
      when issued. [SPD GCC 59]
- [ ] Under a FAR setting: completion and acceptance of all work stated
      (إتمام وقبول جميع الأعمال), the properly executed voucher, and the
      release of all claims (إبراء / تنازل عن المطالبات) with any excepted
      claims listed explicitly (المطالبات المستثناة).
      [FAR 52.232-5(h); FAR 52.232-27 final-payment due date]
- [ ] Outstanding deductions and unresolved consultant deductions listed
      with reasons (الخصومات المعلقة وأسبابها), so the file closes with
      nothing unexplained. [User's day; Presentation]

## 12. Export and reprint integrity — سلامة التصدير وإعادة الطباعة

- [ ] The exported file (PDF/Excel/print) shows the same figures as the
      screen summary it was generated from — no recomputation difference
      between screen, print, and export. [User's day; Presentation]
- [ ] Reprinting an earlier claim after later claims exist reproduces that
      claim **as certified at the time**, not as today's data would
      recompute it. [User's day]
- [ ] Arabic text renders correctly (right-to-left, joined letters) and
      numbers/dates are unambiguous in both languages; a date is printed in
      one stated format throughout the pack (صيغة تاريخ موحدة).
      [Presentation; User's day — real files arrive in more than one date
      format, the printed pack must not]
- [ ] Totals that continue across pages carry forward labelled
      (منقول / مرحّل) so a detached page cannot be misread.
      [Presentation]

---

## Sources

- World Bank SPD Small Works, September 2025 (version recorded in
  `docs/sources.md`), GCC clauses 39–51, 53, 57, 59:
  https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt
- FAR 52.232-5, Payments under Fixed-Price Construction Contracts:
  https://www.acquisition.gov/far/52.232-5
- FAR 52.232-27, Prompt Payment for Construction Contracts:
  https://www.acquisition.gov/far/52.232-27
- The engineer's day: `docs/user-day.md`. Clause-by-clause notes and the
  rule-set comparison: `docs/sources.md`.

Retention %, advance %/amount and recovery schedule, delay-damages rate and
cap, currency, and the rounding rule are the user's contract settings,
printed as used. Nothing in this checklist supplies a value for them.

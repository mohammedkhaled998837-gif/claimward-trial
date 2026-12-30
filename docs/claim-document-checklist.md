# Claimward — checklist for the printed/exported claim pack

This is the checklist for the document pack the technical-office engineer
prints or exports so that the engineer and the owner's consultant can check
and sign it: the payment claim, the item table, the measurement sheets, and
the supporting statements.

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
is missing, the claim is not printed until the user supplies it. [User's
day; SPD GCC 50, 51, 53 — the numbers live in the contract's Particular
Conditions, not in the GCC]

---

## 1. Document identification

- [ ] Claim number and whether it is an interim/monthly claim or the final
      claim. [User's day; Presentation]
- [ ] Claim period: from date and to date, and the submission date. [User's
      day; Presentation]
- [ ] Project name, contract name and contract number. [User's day; FAR
      52.232-27 proper-invoice contents include the contract/order number]
- [ ] Owner/employer/awarding authority, contractor, and consultant names as
      recorded on the contract. [User's day; Presentation]
- [ ] Contractor name and address, payee name and address if different, and
      a contact for questions about the claim. [FAR 52.232-27 proper
      invoice; Presentation otherwise]
- [ ] Document state printed on the pack: **claimed** as submitted, or
      **certified** after the consultant's review — never an unlabelled
      mixture of the two (see §9). [User's day; SPD GCC 44]
- [ ] Revision/version of the printed pack and the date it was generated, so
      a reprint can be told apart from the version that was signed.
      [Presentation]
- [ ] Page numbers "page X of Y" and a list of attachments (measurement
      sheets, variation orders, …). [Presentation]

## 2. Named contract settings actually used

Printed on the claim itself, not buried in program settings, so the
consultant signs knowing exactly which numbers produced the money:

- [ ] Rule set name (contract form), e.g. "World Bank SPD Small Works" or
      "FAR construction clauses", with the version where the source has one.
      The two rule sets differ (notably on retention) and must never be
      blended silently. [User's day; SPD GCC 44–51; FAR 52.232-5; FAR
      52.232-27]
- [ ] Currency: name and code, as chosen by the user — never assumed. If the
      contract pays in more than one currency, the proportion and exchange
      rate used for this claim. [User's day; SPD GCC 45.3, 48]
- [ ] Retention percentage from the signed contract, and the amount it was
      applied to on this claim (the base). [User's day; SPD GCC 50.1 —
      proportion stated in the Particular Conditions; FAR 52.232-5(e) —
      retainage only under its conditions, so under a FAR setting the
      printed basis must say why retention was or was not taken]
- [ ] Advance payment: percentage or amount from the contract, amount
      actually paid, and the recovery method used (e.g. a fixed percentage
      of each interim claim, or proportionate deduction following the
      schedule of completed percentages). [User's day; SPD GCC 53]
- [ ] Delay-damages terms: rate per day, the cap, and the intended
      completion date they run from. [User's day; SPD GCC 51 — rate and
      maximum are contract numbers]
- [ ] Rounding rule in words: what is rounded (each line, each total), to
      how many decimals, and how halves are treated; and that totals are the
      sum of the rounded lines if that is the rule. Money is Decimal; the
      rule is the user's written choice — no source above specifies one.
      [User's day]
- [ ] Original contract price, approved variation orders total, and revised
      contract value — three separate figures, so "how much has the contract
      grown?" is answerable from the claim face. [User's day; SPD GCC 40,
      42]

## 3. Claim summary

The money lines, in this order, each labelled in English, each
showing this claim and cumulative-to-date where the consultant needs both:

- [ ] Gross value of work executed to date — cumulative measured quantity ×
      rate, item by item (§4). [User's day; SPD GCC 40, 44.3–44.5; FAR
      52.232-5(b) estimates of work accomplished]
- [ ] Less: cumulative amount previously **certified** — the claim is the
      value executed less what was already certified, never less what was
      merely claimed. [User's day; SPD GCC 44.1]
- [ ] Gross amount of this claim (this month, before deductions). [User's
      day]
- [ ] Less: retention withheld on this claim, with the % and base from §2,
      and cumulative retention held to date. [User's day; SPD GCC 45.1,
      50.1; FAR 52.232-5(e)]
- [ ] Less: advance-payment recovery on this claim, cumulative recovered,
      and advance balance remaining after this claim — recovery never
      exceeds the balance outstanding. [User's day; SPD GCC 45.1, 53.3]
- [ ] Less: delay damages deducted on this claim, with the days and reason
      shown (§7), and cumulative damages deducted to date so damages are
      never deducted twice. [User's day; SPD GCC 51]
- [ ] Less: any other deduction or withholding, each as its own line with
      amount, cause, and release condition — never folded into another line.
      This covers, where the contract has them, uncorrected-defect costs,
      withholding for unperformed obligations, tax adjustments, and price
      adjustment. [SPD GCC 39, 44.6–44.9, 47, 49; Presentation for the
      layout]
- [ ] **Net amount payable on this claim**, in figures and, if the office
      requires it, in words. [User's day; Presentation for the words]
- [ ] Cumulative net certified/paid to date including this claim. [User's
      day; Presentation]
- [ ] Payment due date under the named rule set: certificate date plus the
      contract's payment period (SPD: within 28 days of the certificate, GCC
      45.1; FAR progress payment: 14 days after the proper request is
      received, 52.232-27). Printed as a date, with the rule named next to
      it — the period is a rule-set setting, not a universal number. [SPD
      GCC 45.1; FAR 52.232-27]

## 4. Item-by-item table

One row per BOQ item and per approved variation-order item, grouped so
original items and VO items are distinguishable:

- [ ] Item code and description in the language(s) of the BOQ — Arabic,
      English, or both as imported. [User's day]
- [ ] Unit and rate. An item with no rate entered is not paid under SPD GCC
      45.4, so a blank rate on a claimed row must be visible, never silently
      zero. [User's day; SPD GCC 45.4]
- [ ] BOQ quantity and BOQ amount. [User's day; SPD GCC 40]
- [ ] Previous certified quantity and amount. [User's day; SPD GCC 44.1]
- [ ] Current quantity and amount. [User's day; SPD GCC 44.1]
- [ ] Cumulative quantity and amount, equal to previous + current on every
      row. [User's day]
- [ ] Percentage complete per item where the office uses it. [Presentation]
- [ ] Overrun flag: any item whose cumulative quantity passes its BOQ
      quantity is visibly flagged with the excess quantity and percentage —
      not capped, not hidden. Where the rule set has a re-rating threshold
      (SPD GCC 41: final quantity differing by more than the stated
      threshold, with the stated contract-price condition), the flag says
      the threshold is crossed and the rate actually used; a re-rated item
      shows the adjusted rate and its approval reference, entered by the
      user, never computed silently. [User's day; SPD GCC 41]
- [ ] Negative current quantity — e.g. an item previously certified now
      reduced in light of later information — shown as a negative line with
      its reason, not netted away inside another item. [SPD GCC 44.6; User's
      day]
- [ ] Subtotals per section/group if the BOQ is grouped, and the table total
      tying exactly to the gross figures in §3. [Presentation; User's day
      for the tie-out]
- [ ] Items with no work this month either shown with zero current or
      omitted by a stated rule — the pack says which, so a missing row is
      never ambiguous. [Presentation]

## 5. Measurement sheets

Behind every current quantity, so the consultant can re-measure:

- [ ] One sheet (or sheet section) per item claimed this month, headed with
      the item code and description matching §4 exactly. [User's day;
      Presentation]
- [ ] For each measurement line: location/axis, dimensions, count, the
      arithmetic that produces the quantity, and the resulting quantity with
      its unit. [User's day]
- [ ] Sheet subtotal tying exactly to the current quantity in §4 — or, if
      the sheet records cumulative measurement, tying to the cumulative
      quantity, with the sheet saying which. [User's day; Presentation]
- [ ] Date measured and who measured, and who checked it where the office
      records a checker. [User's day; Presentation]
- [ ] References to sketches, drawings, or photos relied on where they
      exist. [Presentation]
- [ ] Re-measured or rectified work identified as such, with a reference to
      the earlier deduction it answers (§9), so re-claimed work is never
      mistaken for new work. [User's day]
- [ ] Quantities keep the decimals the measurement needs (e.g. tonnes to
      three decimals); rounding applies to money by the §2 rule, and the
      sheet does not round quantities behind the consultant's back. [User's
      day]

## 6. Variation orders

- [ ] Summary of approved variation orders: VO number, approval date and
      reference, description, VO value, value executed to date, and value
      executed this claim. [User's day; SPD GCC 42]
- [ ] Rate basis per VO item: BOQ rate or new rate, with the
      quotation/approval reference for a new rate. [SPD GCC 42]
- [ ] Unapproved instructions, if recorded at all, listed separately and
      kept out of every money total until approval is recorded. [User's day]
- [ ] Compensation events / other contract-price adjustments, where the
      contract has them: cause, amount, and effect on contract value and/or
      completion date. [SPD GCC 46; Presentation for the layout]

## 7. Retention, advance, and delay-damages statements

Each statement reconciles opening balance → this claim → closing balance:

- [ ] Retention statement: cumulative withheld before this claim, withheld
      on this claim, released to date, any retention substituted by a bank
      guarantee, and balance still held with its release condition. Under
      SPD GCC 50.2 half is repaid on the Certificate of Completion and half
      after the Defects Liability Period with all notified defects
      corrected; under FAR 52.232-5(e) release follows satisfactory progress
      / substantial completion — the statement names the rule set it is
      following. [User's day; SPD GCC 50; FAR 52.232-5(e)]
- [ ] Advance statement: advance paid and its date, guarantee reference if
      recorded, cumulative recovered before this claim, recovered on this
      claim by the §2 method, and balance remaining. Total recovered never
      exceeds the advance paid. [User's day; SPD GCC 53]
- [ ] Delay-damages statement: intended completion date, any extension of
      time granted and the revised date, days late charged, rate per day,
      cap, damages for this claim, cumulative deducted, and cap headroom
      remaining. The reason damages apply this month is written, not
      implied. If an extension is granted after damages were deducted, the
      correction appears as its own line in the next claim, not as an edit
      of this one. [User's day; SPD GCC 51]
- [ ] If no delay damages apply, the statement still appears or the summary
      says "none this claim" — silence is not a statement. [Presentation]

## 8. Cross-checks the pack must pass before printing

- [ ] Every row: previous + current = cumulative, for quantity and amount.
      [User's day]
- [ ] Item-table current total = gross amount of this claim in §3;
      cumulative total = gross value executed to date. [User's day]
- [ ] Summary arithmetic: gross − retention − advance recovery − delay
      damages − other deductions = net payable, to the smallest currency
      unit under the §2 rounding rule. [User's day]
- [ ] Cumulative columns reconcile with the previous claim's certified
      figures — the pack names the previous claim number it starts from.
      [User's day; SPD GCC 44.1]
- [ ] No blank money cell where a figure belongs: zero is printed as zero
      (or a stated dash convention), never left empty to be filled in by
      hand after signing. [Presentation]

## 9. Claimed versus certified

The distinction the whole program pivots on:

- [ ] As submitted, the pack is labelled **claimed** with the net amount
      claimed. [User's day]
- [ ] After review, the certified copy shows, per deduction: item, quantity
      deducted and/or amount deducted, and the **written reason** (rejected
      work, missing test, re-measurement, …). [User's day; SPD GCC 44.2–44.6
      — the certifier determines the value of work executed and may reduce
      previously certified items]
- [ ] Certified gross and certified net next to the claimed figures, and the
      total difference. [User's day]
- [ ] A statement on the certified copy that the next claim's "previous"
      starts from these certified figures. [User's day; SPD GCC 44.1]
- [ ] The claimed version is preserved as submitted; certification creates
      the certified record, it does not overwrite the claim. [User's day;
      Presentation]
- [ ] Under a FAR setting: the contractor's signed certification required by
      FAR 52.232-5(c) accompanies every progress-payment request — amounts
      only for conforming performance, subcontractors/suppliers paid from
      previous payments, exclusions stated — or payment shall not be made.
      The itemization substantiating the request (amounts by element of
      work; subcontractor amounts and amounts previously paid to them) is
      included where that rule set applies. [FAR 52.232-5(b)–(c)]

## 10. Signatures and dates

- [ ] Prepared by: technical-office engineer — name, signature, date.
      [User's day; Presentation]
- [ ] Contractor's authorized signatory — name, signature, date, and stamp
      if the office uses one. [Presentation; FAR 52.232-5(c) for the signed
      certification]
- [ ] Consultant / Project Manager / Contracting Officer certification
      block: certified amount in figures, name, signature, date of
      certification — the date the payment period in §3 runs from. [User's
      day; SPD GCC 44.2, 45.1; FAR 52.232-5(b)]
- [ ] Owner/employer approval block where the contract requires it.
      [Presentation — the sources above put certification with the Project
      Manager / Contracting Officer; an extra owner block is office
      practice, not a rule]
- [ ] Each signature block states what the signer is signing: claim as
      submitted, or amount as certified — one block never serves both.
      [Presentation; User's day]

## 11. Final claim (differences from an interim claim)

Everything above, plus:

- [ ] Labelled final on every page, with the completion / initial
      taking-over dates and the Certificate of Completion reference. [User's
      day; SPD GCC 57]
- [ ] Final cumulative quantity per item against BOQ quantity, overruns and
      underruns shown plainly. [User's day; SPD GCC 41]
- [ ] Final contract value actually earned: work done at contract and VO
      rates; total certified to date; total net paid including this claim —
      the three closing numbers. [User's day]
- [ ] Retention settlement: total withheld, released with this claim,
      released earlier, and any balance still held with the condition and
      expected date for its release (e.g. the second half after the Defects
      Liability Period under SPD GCC 50.2) — a remaining balance is shown,
      never forgotten. [User's day; SPD GCC 50.2]
- [ ] Advance settlement: total advance paid, total recovered including this
      claim — equal, with the final recovery exactly the remaining balance,
      never an overshoot. [User's day; SPD GCC 53]
- [ ] Delay-damages settlement: total days late, rate, cap check, total
      deducted including this claim, any balance still to deduct or refund.
      [User's day; SPD GCC 51]
- [ ] Detailed final account of the total amount the contractor considers
      payable, submitted before the end of the Defects Liability Period
      under SPD GCC 59, with the Defects Liability Certificate reference
      when issued. [SPD GCC 59]
- [ ] Under a FAR setting: completion and acceptance of all work stated, the
      properly executed voucher, and the release of all claims with any
      excepted claims listed explicitly. [FAR 52.232-5(h); FAR 52.232-27
      final-payment due date]
- [ ] Outstanding deductions and unresolved consultant deductions listed
      with reasons, so the file closes with nothing unexplained. [User's
      day; Presentation]

## 12. Export and reprint integrity

- [ ] The exported file (PDF/Excel/print) shows the same figures as the
      screen summary it was generated from — no recomputation difference
      between screen, print, and export. [User's day; Presentation]
- [ ] Reprinting an earlier claim after later claims exist reproduces that
      claim **as certified at the time**, not as today's data would
      recompute it. [User's day]
- [ ] Arabic text renders correctly (right-to-left, joined letters) and
      numbers/dates are unambiguous in both languages; a date is printed in
      one stated format throughout the pack. [Presentation; User's day —
      real files arrive in more than one date format, the printed pack must
      not]
- [ ] Totals that continue across pages carry forward labelled so a detached
      page cannot be misread. [Presentation]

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

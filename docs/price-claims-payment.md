# Price adjustment, claims & delay, payment tracking, final account — sources and design

Paraphrases are summaries; the linked text governs. Worked figures
are in `fixtures/price-claims/`. Every number that belongs to a
contract (coefficients, indices, rates, caps, notice periods, interest) is a
**named, user-entered setting** — nothing below is a default. Money is
Decimal end to end; rounding is the contract's chosen written rule.

## 1. Price adjustment / escalation — only if the contract provides it

### Sources

| Rule | Source |
|---|---|
| SPD GCC 49: price adjustment applies **only if the PCC provides for it**; certified amounts (before advance deduction) are adjusted by a per-currency factor `Pc = Ac + Bc·Imc/Ioc` (generalised in the PCC table to several indexed inputs), coefficients and indices from the PCC; index corrections flow into the **next** certificate. | World Bank SPD Small Works Sep 2025, GCC 49: https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt (already verified in `docs/sources.md`) |
| FAR economic price adjustment is clause-specific, never automatic: 52.216-2 (standard supplies, established price, aggregate increases capped at 10% of original unit price, written request timing), 52.216-4 (labor/material in the Schedule; notice within 60 days of change and not later than final payment; negotiated adjustment; no adjustment below 3% net change of total price; aggregate increases ≤10% of original unit price; records examinable 3 years after final payment). Which clause (if any) is in the contract is a contract fact. | https://www.acquisition.gov/far/52.216-2 · https://www.acquisition.gov/far/52.216-4 |
| FAR prescription: EPA clauses inserted only under FAR 16.203 conditions (fixed-price with EPA type chosen deliberately). | https://www.acquisition.gov/far/subpart-16.2?searchTerms=Firm+Fixed+Price+Incurred+Cost |

### Design

- Contract setting `price_adjustment`: **off unless the user turns it on**
  and names the basis: `spd-gcc49-formula`, `far-52.216-2`,
  `far-52.216-4`, or `contract-formula` (user's own written formula text
  stored verbatim). Off = no adjustment line anywhere, and the claim pack
  states "no price adjustment in this contract" rather than silence.
- Formula basis (SPD): user enters, per currency, fixed coefficient `A`
  and one row per indexed input: name (e.g. steel), coefficient
  `B`, base index `Io`, index source name + reference (publisher/series —
  typed by the user; **the program ships no index and invents none**).
  Validation: coefficients sum to exactly 1 (Decimal), every `Io > 0`,
  empty coefficient/index = error naming the row, never filled.
- Per claim period the user enters current indices `Im` with their
  publication reference/date. `Pc = A + Σ B·Im/Io` in Decimal; factor shown
  unrounded on the pack, money rounded by the contract rule.
- What the factor multiplies is a named setting (SPD: certified amount
  before advance deduction); retention/advance bases after adjustment are
  likewise stated settings shown on the pack — never assumed (see fixture,
  where the contract says retention on the adjusted amount).
- Index correction after certification: never edit the certified claim;
  the correction amount is a named line in the **next** certificate
  (GCC 49), old index, corrected index, delta shown (fixture: −10,000.00).
- FAR bases: record notice date vs change date (60-day / 10-day windows as
  the clause states), negotiated adjustment amount + effective date as
  entered facts; caps (10%, 3% floor for 52.216-4) checked and named when
  they bite; no formula is fabricated for a negotiated clause.
- Undo/correct: coefficient/index edits before certification recompute the
  draft with old→new in audit; after certification only via correcting
  line / superseding version, original preserved.

## 2. Claims & delay — notice, EOT, prolongation cost

### Sources

| Rule | Source |
|---|---|
| SPD GCC 46 Compensation Events: listed employer-risk events increase price and/or extend Intended Completion Date as the Project Manager decides on the contractor's forecast cost; no compensation to the extent early warning/cooperation was lacking. GCC 44.5: certified value includes Variations and Compensation Events. GCC 51: delay damages per PCC rate/cap; if completion date later extended, overpaid damages corrected in next certificate with interest (51.2). | SPD Sep 2025 GCC 44/46/51, URL above |
| FAR 52.249-10(b): excusable delay (unforeseeable, beyond control, without fault) protects from termination/damages **only if** contractor notifies the Contracting Officer **in writing within 10 days from the beginning of delay** (unless extended); CO ascertains facts/extent and extends time if warranted. | https://www.acquisition.gov/far/52.249-10 |
| FAR 52.232-5 / 52.232-27 payment and certification framework (already in `docs/sources.md`). Disputes/claim certification thresholds belong to the contract's disputes clause — recorded as entered facts, not computed. | https://www.acquisition.gov/far/52.232-5 · https://www.acquisition.gov/far/52.232-27 |

### Design

- Claim event record: number (DB-unique per contract), title,
  cause category from the **user's own list** (no invented taxonomy),
  event start/end dates, **notice date + notice reference**, contractual
  notice window as a named setting (e.g. FAR 10 days, or PCC days typed
  by user) — program computes notice timeliness and states it plainly
  ("notice day 13 of 10 — late by 3 days"), never decides entitlement.
- EOT: days claimed, days assessed/granted, decision date + reference,
  new intended completion date derived and shown; delay-damages cumulative
  recomputed from the extended date, over-deducted damages become a
  correcting line with reason (existing B9 discipline: decrease needs
  written reason naming days + money).
- Prolongation cost: priced lines (description Arabic+English, quantity,
  rate, amount Decimal) in three columns that never merge: **claimed**,
  **assessed**, **certified**; each line carries evidence reference;
  blank rate/quantity = error with line number; only certified amounts
  enter claim money, as a named line citing the claim event number.
- Status flow: draft → noticed → submitted → assessed → decided
  (granted / partly / rejected with reason) → certified in claim N.
  Rejection is a recorded decision, not a deletion. Undo/correct: withdraw
  with reason, supersede assessment, reopen with new fact; history kept.
- Concurrency/duplicates: same claim number or same notice reference
  twice = rejected naming the existing record; totals unchanged.

## 3. Payment tracking — certified vs paid vs overdue

### Sources

| Rule | Source |
|---|---|
| SPD GCC 45: employer pays certified amounts **within 28 days of each certificate**; late payment interest in the next payment at the prevailing commercial-borrowing rate per currency; interest also on amounts increased by later certificate/award. The 28 days and the rate basis are this rule set's; the rate value is entered. | SPD Sep 2025 GCC 45, URL above |
| FAR 52.232-27: progress payment due **14 days** after proper payment request received; retained amounts due as contract specifies or 30 days after release approval; improper invoice returned within 7 days with reasons; interest penalty automatic under 5 CFR Part 1315 (rate published externally — entered, never shipped); no interest penalty where delay is disagreement/compliance or amounts withheld per contract. | https://www.acquisition.gov/far/52.232-27 |

### Design

- Per certified claim: certificate date, due-days setting (named basis:
  SPD 28 / FAR 14 / contract days typed), due date derived and printed.
- Payments received: date, amount, reference (transfer/cheque number,
  DB-unique per contract — same payment twice rejected, totals unchanged),
  allocated to claim(s); partial payments first-class. Screen ledger per
  contract: certified cumulative, paid cumulative, **outstanding**,
  overdue amount + days overdue as of a chosen date, retention held,
  advance balance — each labelled, none netted silently.
- Interest: computed **only if** the contract setting enables it, with
  user-entered annual rate, day-count basis (actual/365 etc. named),
  start rule (day after due date) shown; interest is a named line in the
  next claim or a standalone record — never auto-added to certified money.
  Disputed/withheld amounts can be marked interest-excluded with reason
  (FAR disagreement carve-out), visible in the ledger.
- Undo/correct: reverse a payment allocation with reason (original kept),
  correct amount/date as superseding record; overdue figures recompute
  from records, never hand-edited. A payment reversal takes the date it
  happened, entered by the user; no date is refused by name and today is
  never filled in. A certified claim that a later certified claim stands
  on cannot be superseded; it is corrected with a negative quantity in
  the next claim, with a written reason, and the closed period stays as
  certified.

## 4. Final account checklist

Source: SPD GCC 59 (detailed final account before end of defects period;
PM certifies or schedules corrections within 56 days) and GCC 50/51/53
settlements, URL above; FAR 52.232-5 final payment after completion,
acceptance and release.

Checklist screen, each item checked with evidence/date or explicitly
marked not-applicable with reason — nothing pre-ticked:

1. Final measured quantities all items; overruns vs BOQ with GCC 41 flags resolved.
2. All VOs: approved in money, unapproved listed at zero with status.
3. Price-adjustment final indices + index corrections settled (or "no price adjustment in this contract").
4. All claim events decided; certified prolongation included once; rejected listed.
5. Delay: completion certificate date, EOTs, damages cumulative = days × rate capped, corrections settled.
6. Advance fully recovered (balance 0.00 shown) or repayment recorded.
7. Retention: half released at completion, second half condition/date, guarantee substitution if any.
8. Deductions (consultant, defects GCC 39, withholding) each with reason and resolution.
9. Payments ledger: certified cumulative = paid + outstanding; overdue interest settled or waived with record.
10. Final account submitted date; PM certificate / schedule of corrections date (56-day clock shown under SPD basis).
11. Release/waiver documents recorded (FAR final release where applicable).
12. Closing numbers printed: final contract value, certified, paid, outstanding, retention still held + release condition.

## 5. Hand-calculated fixture (exact Decimal)

Files in `fixtures/price-claims/`. Contract settings are the fixture's own
entered values, not defaults: EGP; price adjustment on, SPD formula basis;
retention 5% **of adjusted certified** (stated setting); advance recovery
fixed schedule 100,000.00 this claim; interest enabled at entered 12%
per annum actual/365 (fixture value, SPD rate itself is external);
due 28 days (SPD basis); rounding half-up 2dp at line level.

Price adjustment (claim period 2027-03):

- Coefficients: A = 0.15; steel B = 0.50, Io = 100, Im = 112;
  labour B = 0.35, Io = 200, Im = 210. Sum = 1.00.
- Pc = 0.15 + 0.50×112/100 + 0.35×210/200
     = 0.15 + 0.56 + 0.3675 = **1.0775**.
- Certified gross before adjustment 2,000,000.00 → adjusted
  **2,155,000.00**; adjustment amount **+155,000.00**.
- Retention 5% × 2,155,000.00 = **107,750.00**.
- Net certified payable = 2,155,000.00 − 107,750.00 − 100,000.00
  = **1,947,250.00**.
- Index correction next certificate: steel Im 112 → 111,
  Pc = 0.15 + 0.555 + 0.3675 = 1.0725; delta on 2,000,000.00
  = **−10,000.00** correcting line, certified claim untouched.

Payment tracking: certificate 2027-03-31, due 2027-04-28 (+28 days).

- Paid 1,500,000.00 on 2027-05-10 (12 days late):
  interest 1,500,000.00 × 12% × 12/365 = **5,917.81**.
- Paid 447,250.00 on 2027-05-20 (22 days late):
  interest 447,250.00 × 12% × 22/365 = **3,234.90**.
- Total interest **9,152.71**; paid cumulative 1,947,250.00;
  outstanding **0.00**. Duplicate payment reference re-import: rejected,
  paid cumulative unchanged.

Claim event CL-01: late drawings, event 2027-02-01→2027-02-14,
notice 2027-02-08 (day 8 of entered 10-day window — in time),
EOT claimed 14 days, granted 9 days, intended completion moves
2027-03-31 → 2027-04-09. Prolongation lines claimed
18,500.00 + 9,200.50 + 14,750.25 + 6,300.00 = **48,750.75**;
assessed 18,500.00 + 8,000.00 + 14,750.25 + 0.00 = **41,250.25**;
certified in next claim 41,250.25 as named line; difference
7,500.50 stays visible, never merged.

## 6. Screen, undo, module impact

- Screens: contract settings (price-adjustment basis/coefficients,
  notice window, due-days basis, interest on/off+rate+basis — all
  unchosen until answered); claim pack adjustment section (indices,
  Pc, bases named); Claims register + event page; Payments ledger;
  Final-account checklist. English labels (price differences, claim,
  extension of time, prolongation costs, arrears, final account).
- Every create/edit/allocate/decide above has screen undo/correct with
  reason and history; certified figures only corrected by correcting
  line/superseding version; old packs byte-identical.
- Imports (indices, payments, prolongation lines) obey the six-bug rules:
  explicit encoding, duplicate identity rejected, empty cell = line
  error, CSRF/Origin/Host, 0-imported honesty, delimiter shown.
- Arithmetic lives in `domain` (Pc, interest, timeliness) over
  `store`, the web pages and `importing`; every module must be
  reachable from a screen the engineer actually uses.


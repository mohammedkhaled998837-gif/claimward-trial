# Claimward — the technical-office engineer's month, step by step

The user is the contractor's technical-office engineer (مهندس المكتب الفني) who
prepares the monthly payment claim (المستخلص الشهري) that the contractor submits
to the owner. This document walks one full month — and the end of the project —
in the order the engineer actually works. Every step names what goes in, what
the program must show or compute, and what comes out. Rules that come from a
published source are cited in `docs/sources.md`; numbers that come from the
user's own contract (retention %, advance %, delay-damages rate and cap,
currency, rounding rule) are **contract settings the user enters by name** —
the program never invents them and never hides behind a default.

Out of scope, by design: pricing/tendering, the time schedule, the general
ledger, and worker payroll.

## Step 0 — Set up the contract (once per project)

Before the first claim, the engineer creates the contract and types in what
the signed contract says:

- Contract name, owner, consultant, project, currency (chosen explicitly —
  if the user has not chosen, the program asks; it does not assume).
- Retention percentage, and when retention is released.
- Advance payment: percentage or amount, and the recovery method
  (for example a fixed percentage of each interim claim until recovered).
- Delay damages (liquidated damages): rate per day, and the cap.
- The rounding rule for money (for example: each line rounded half-up to two
  decimals, totals are the sum of rounded lines). Money is `Decimal`
  everywhere, never binary floating point.
- Which rule set the contract follows, as a named setting — for example
  "World Bank SPD Small Works" or "FAR construction clauses" — because the
  measurement and payment rules differ by contract form and country. A
  country's rule is a setting named for that country/contract form, never a
  silent assumption.

**Input:** the signed contract itself (typed in; no file import assumed).
**Output:** a named contract whose settings every later claim uses and prints.

## Step 1 — Import the bill of quantities (المقايسة) from Excel

The BOQ arrives as an Excel workbook (`.xlsx`) from the tender/contract
documents, or the same table as CSV. Columns: item code, description
(Arabic and/or English — both appear in real files, sometimes in the same
row), unit, BOQ quantity, rate.

- The import preview shows every row before anything is saved.
- **All** errors are reported at once, each with its row number: duplicate
  item code, missing rate, missing unit, blank or negative quantity,
  non-numeric rate, blank code or description. The engineer fixes the file
  and re-imports; the program never says "imported successfully" when it
  imported nothing, and a file with errors imports nothing until it is clean
  (or the engineer explicitly confirms a partial import that names exactly
  which rows were skipped — the default expectation in the fixtures is
  all-or-nothing).
- After import, the program shows the BOQ total (sum of quantity × rate,
  rounded by the contract's rounding rule) so the engineer can check it
  against the contract price on paper.

**Input files:** `fixtures/boq-clean.xlsx` / `fixtures/boq-clean.csv`
(the same BOQ in both formats), `fixtures/boq-dirty.csv` (every error listed
by row in `fixtures/README.md`).
**Output:** the contract's item list with BOQ quantities and rates, and the
original contract price.

## Step 2 — Enter this month's measured quantities, item by item

At month end the engineer walks the site measurements (الحصر) and enters,
for each item, the quantity executed. Two entry styles must both work,
because engineers use both: "quantity this month" and "cumulative quantity
to date" — the program shows the other one immediately, plus the previous
**certified** cumulative quantity it started from.

- An item whose cumulative quantity passes its BOQ quantity is flagged
  visibly (quantity and percentage over), not blocked: overruns happen and
  are paid or re-rated according to the contract setting the user chose.
  The program never silently caps a quantity at the BOQ quantity.
- Quantities keep the decimals the measurement needs (tonnes of rebar to
  three decimals, for example); money rounding happens on amounts, by the
  contract's rounding rule, and the rule is printed on the claim.
- Measurement sheets (كشوف الحصر) can be attached or entered per item:
  location/axis, dimensions, count, resulting quantity, date, who measured.
  Dates arrive in more than one format in real files (ISO `2027-01-31` and
  `31/01/2027` both appear); an unreadable date is an error with a row
  number, never a guessed date.

**Input files:** `fixtures/measurements-claim1.csv` … `measurements-claim3.csv`
and `measurements-final.csv` (the hand-computed project), plus
`fixtures/measurements-dirty.csv` for import errors.
**Output:** this month's quantities per item, ready to price.

## Step 3 — Add approved variation orders (أوامر التغيير)

When the owner/consultant approves a variation order, the engineer records
it before it is claimed: VO number, approval date and reference, the new
items (code, description, unit, quantity, rate) or quantity/rate changes to
existing items, and the VO value. Only **approved** VOs enter a claim;
an unapproved instruction can be recorded but is kept out of the money
until its approval is recorded.

**Input file:** `fixtures/variation-order-vo01.csv` (one approved VO adding
a waterproofing item, as used in the hand calculation).
**Output:** the revised contract value (original + approved VOs), shown
separately from the original so the engineer can always answer "how much
has the contract grown?".

## Step 4 — The program computes the claim

For every item the claim shows three quantity/amount columns side by side —
**previous** (certified to date before this claim), **current** (this
month), **cumulative** (previous + current) — because that is how the
consultant checks it. Then, in this order, with every line labelled:

1. Gross value of work done this month (sum of current amounts, including
   approved VO items executed this month).
2. Less retention withheld this month (contract %), and the cumulative
   retention held to date.
3. Less advance-payment recovery this month (by the contract's recovery
   method, never more than the advance still outstanding), and the advance
   balance remaining after this claim.
4. Less delay damages if the contract's completion date has passed and
   damages apply this month: days × rate, checked against the cap, with
   the cumulative damages deducted to date so they are never deducted twice.
5. **Net amount payable this month.**

Every percentage and rate on this screen comes from Step 0's contract
settings and is printed next to the line it produced. If a setting is
missing, the program asks for it instead of assuming a value.

**Output:** the claim summary, exactly as it will be printed.

## Step 5 — Produce the claim document with measurement sheets

The engineer prints/exports the claim pack for the consultant:

- Claim summary (Step 4), with contract name, claim number, period,
  currency, and the rounding rule stated.
- Item-by-item table: code, description, unit, rate, BOQ quantity, and
  previous/current/cumulative quantities and amounts.
- Measurement sheets (كشوف الحصر) behind the quantities.
- Variation-order summary: approved VOs, their values, executed to date.
- Retention, advance-recovery and delay-damages statements: withheld/
  recovered/deducted this month and cumulatively, balances remaining.

The pack must be reproducible later byte-for-byte in figures: reprinting
claim 2 after claim 3 exists shows claim 2 as it was certified, not as
today's data would recompute it.

## Step 6 — Record the consultant's deduction (خصم الاستشاري)

The owner's consultant reviews and may certify less than claimed. The
engineer records, against that claim:

- What was deducted: item, quantity deducted and/or amount, and
- **Why**, in writing (rejected work, missing test, re-measurement, …), and
- The certified amount of the claim.

This is the pivot of the whole program: from now on, "previous" means
**certified**, not claimed. The deducted quantity does not silently come
back next month; if the work is rectified and re-measured, it is entered
again as current work with the rectification noted, so the consultant sees
exactly why it is being claimed again.

**Input file:** `fixtures/consultant-deduction-claim2.csv` (the deduction in
the hand-computed project: 100 m² of plaster rejected, with the reason).
**Output:** the claim's certified figures, locked; the difference between
claimed and certified, with its reason, stays on record permanently.

## Step 7 — Next month starts from certified

The next claim opens with previous = certified cumulative quantities and
amounts from Step 6. The engineer repeats Steps 2–6. At any moment the
program can answer, per item and in total: claimed to date, certified to
date, deducted to date and why, retention held, advance still to recover,
damages deducted, net paid to date.

## Step 8 — Final claim (المستخلص الختامي)

At project end, after taking-over, the final claim:

- Measures the last quantities (final cumulative per item, overruns and
  underruns against BOQ shown plainly).
- Releases retention according to the contract setting (in the fixture
  contract, following GCC 50.2 of the World Bank SPD Small Works: half on
  the completion certificate, half after the defects liability period —
  the amount still held is shown as a balance, never forgotten).
- Settles the advance: total recovered must equal the advance paid; the
  final recovery is the exact remaining balance, never an overshoot.
- Settles delay damages: total days, rate, cap check, amount already
  deducted, any balance.
- Shows the final contract value actually earned (work done at contract
  and VO rates), total certified, total net paid including this claim —
  the three numbers the engineer needs to close the project file.

## The worked example that proves the arithmetic

The fixture project in `fixtures/` is one complete project with stated
settings: three consecutive monthly claims and the final claim, an item
whose cumulative quantity exceeds the BOQ, one approved variation
order, a consultant deduction in claim 2 so claim 3 demonstrably starts
from certified, and delay damages in the final claim. The program's
figures for the fixture files must match the hand-computed figures in
`fixtures/README.md` exactly, to the piastre/cent, under the stated
rounding rule.

## Sources

Exact URLs, versions and clause-by-clause notes are in `docs/sources.md`.
In short:

- World Bank Standard Procurement Document (SPD) for Small Works —
  the December 2019 version from thedocs.worldbank.org,
  clauses 38–51 and 57; `docs/sources.md` records whether a newer version
  exists and exactly which version was used.
- FAR 52.232-5 (Payments under Fixed-Price Construction Contracts) and
  FAR 52.232-27 (Prompt Payment for Construction Contracts) from
  acquisition.gov.

Retention, advance and delay-damages **values** are never taken from these
sources: they come from the user's signed contract (Step 0). The sources
govern how measurement, certification and payment work; the contract
governs the numbers.

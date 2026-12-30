# Rules and their sources

[`fixtures/README.md`](../fixtures/README.md).

  <https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>
  (The September 2025 SPD Small Works is used; it is newer than the
  December 2019 version, per its own revisions page.)
  December 2019 text was not re-read clause by clause, and that no
  version newer than September 2025 exists is not proven.
(Paid for quantity accomplished at the BOQ rate.)
(Overrun re-rating thresholds; never automatic.)
  previously certified.)
(Withholding under GCC 44.7–44.9 until the
  obligation is performed or rectified; amount and kind are entered,
  never defaulted.)
  (Retention proportion from the contract; half/half release.)
  damages rate/cap from the contract; never deducted twice.)
  (Cumulative delay days: the previous certified figure is shown on
  the form and the pack; dropping below it refunds deducted damages,
  so it is refused without a written correction reason.)
(Bonus per PCC rate for each early calendar day,
  less paid acceleration days; rate/cap/basis entered, never
  defaulted or copied from liquidated damages.)
(Extension decisions GCC 31 and accepted
  acceleration GCC 32 are recorded by reference/decision date/cause;
  the original date is preserved and delay/early days derive from
  the last standing decision; cancel/restore with a written reason.)
  certificate stops delay damages and starts retention release.)
  (Advance amount(s) and date(s) from the PCC, GCC 53.1; repaid by
  proportionate deduction, GCC 53.3, never recovered before its
  instalment date.)
  (<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
  (Performance security, and ES performance security where the PCC
  specifies one, provided by the Letter of Acceptance date in the
  PCC amount; bank guarantee valid 28 days past the completion
  certificate, performance bond one year, GCC 54.1.)
Source: <https://www.acquisition.gov/far/52.232-5>
  <https://www.acquisition.gov/far/52.232-27>.
Source: <https://www.acquisition.gov/far/52.232-27>
  returned: FAR 52.232-27; under SPD the return is a recorded fact
  with date and reason, no invented contractual consequence.)
  (Currency is the user's named setting; changing it after
  submitted/certified claims or recorded payments needs the
  explicit confirm_currency_change decision naming both
  currencies, audited old -> new; otherwise nothing is saved.)
  (Money-bearing contract settings computed the frozen
  submitted/certified and paid figures or are read over them: the
  fiscal-year start month groups certified claims into report
  years, the rule set names the source of the certified figures,
  the rerate thresholds decide repricing, and the contract amount
  prints as the original value in the portfolio; changing one
  after such history needs the explicit
  confirm_settings_history_change decision naming every changed
  field old -> new, audited; otherwise nothing is saved.)
(Country is the user's required
  named setting per contract, correctable in settings, never assumed
  or inferred from currency or rule set.)
  (Fiscal-year start month is the user's named setting per contract,
  never assumed to be January.)
  named user-chosen rule printed on every claim; money is Decimal end
  to end.)
Every rule stands beside its source. Percentages, rates, limits,
currency, and the rounding rule are **not** taken from the sources:
they come from the user's contract (in World Bank terms, the
Particular Conditions, PCC). The full clause-by-clause detail is in
[`sources.md`](sources.md), the user's day in
[`user-day.md`](user-day.md), and a hand-calculated trial project in
[`fixtures/README.md`](../fixtures/README.md).

- **World Bank version used.** A newer version than December 2019
  was found (the revision chain runs December 2019, March 2021,
  July 2023, March 2025, September 2025), so the version used is
  **SPD Small Works September 2025**. **Explicitly unverified:** the
  December 2019 text itself was not read clause by clause, so no
  claim is made that its wording matches the 2025 version; and the
  absence of any version newer than September 2025 is not proven —
  none was found when checked.
- **Measurement and payment** for the quantity accomplished at the
  BOQ rate — GCC 40.1, same source.
- **Quantity overrun and re-rating** — GCC 41.1: the rate is
  adjusted only if the final quantity differs from the BOQ by more
  than 25% **and** the change exceeds 1% of the initial contract
  value. The program flags it and never re-rates automatically; the
  adjusted rate is entered by the user with its approval. Same
  source.
- **Variation orders and their valuation** — GCC 42: the BOQ rate
  where the work matches an item, otherwise new rates from the
  contractor's approved quotation. Same source.
- **Monthly claim and certification** — GCC 44.1: a monthly
  statement of the value of work done less the cumulative certified
  before; and GCC 44.6 allows an item certified earlier to be
  reduced on later information, which is why "previous" figures are
  certified figures that can be corrected with a written reason.
  Same source.
- **Withholding for an unperformed obligation** — GCC 44.7, an
  assessed amount withheld until ES obligations are performed or
  rectified; GCC 44.8, until substantial compliance with the local
  labor methodology statement; GCC 44.9, until the cyber security
  obligations are performed as the PCC specifies. That is why every
  withholding line carries its amount, obligation kind, reason, and
  release condition, and the assessed amount is entered by the user
  from the certificate: the program neither guesses it nor chooses
  the kind. Same source.
- **Payment and deductions** — GCC 45.1: payments are adjusted by
  deducting the advance and retention, and are paid within 28 days
  of the certificate in this system; GCC 45.4: an item with no rate
  is not paid, which is why a missing rate is an import error that
  stops the file. Same source.
- **Retention** — GCC 50.1: the proportion stated in the PCC is
  retained from every payment until completion; GCC 50.2: half the
  retention at the completion certificate and half after the
  defects liability period once all notified defects are repaired;
  GCC 38: notification, the repair deadline, and extension of the
  period while a defect stands; GCC 39.1: the assessed cost of an
  unrepaired defect is a named deduction line. The PCC guidance in
  parentheses (usually near 5%, at most 10%) is guidance, not a
  default value. Same source.
- **Delay damages** — GCC 51.1: the daily rate and the cap come
  from the PCC and are deducted from amounts due; GCC 51.2: a later
  extension of the completion date is corrected in the next
  certificate, not by amending history. Same source. Delay days are
  cumulative and the previous certified figure shows on the new
  claim form and on the claim itself; any drop below the previous
  certified figure is a correction refunding damages already
  deducted, so it is not accepted without a written reason, such as
  an approved extension of time, shown on the claim and in the CSV,
  and the certified original stays as it was.
- **Early completion bonus** — GCC 52.1: paid at the rate stated in
  the PCC for each calendar day by which completion precedes the
  contractual completion date, less paid acceleration days, and the
  Project Manager certifies completion even if it is early; PCC
  52.1: the rate is a percent of the final contract price per day
  with a cap as a percent of it, the clause is deleted if early
  completion is of no benefit to the employer, and "usually equal
  to the damages" is guidance, not a default. Same source.
- **Extension of the completion date** — GCC 31.1/31.2: the Project
  Manager extends the contractual completion date if a compensation
  event or a variation order made completion on time impossible
  without acceleration at extra cost, and decides the extension
  within 21 days of the contractor's documented request; accepted
  acceleration, GCC 32.1, brings the date forward by agreement of
  both parties. Every decision is recorded from the completion-date
  extension screen with its reference, decision date, explicitly
  chosen cause, and written reason, and the original date never
  changes; delay and early days on the final claim are calculated
  against the last standing decision, and a decision can be
  cancelled and restored with a written reason, its history kept. A
  repeated reference differing only in case, spacing, or invisible
  characters is refused by name, and an extension not after the
  current date, or an acceleration not before it, is refused by
  name with nothing recorded. A decision may be linked to a
  recorded delay-event number and carry the claimed, assessed, and
  granted days exactly as the user wrote them — no days are
  assumed, the granted days must match the difference between the
  two dates or the entry is refused by name, and an unrecorded
  delay event is refused by name. The screen totals the standing
  decisions' days and exports a CSV. Same source.
- **Completion certificate** — GCC 57: the contractor requests the
  completion certificate and the Project Manager issues it when the
  works are complete; its recorded date is what stops delay damages
  and starts release of half the retention. Same source.
- **Advance payment and its recovery** — GCC 53.1: the PCC states
  the advance amount or amounts and payment date or dates, so staged
  instalments are recorded one by one with reference, amount, and
  date; GCC 53.3: it is recovered by proportionate deductions from
  payments, and recovery never runs against an instalment whose
  date has not yet arrived by the end of the claim period. Same
  source.
- **Performance security** — GCC 54.1: provided to the employer no
  later than the date stated in the Letter of Acceptance, in the
  amount stated in the PCC, from a bank or guarantor acceptable to
  the employer and in the currencies of the contract price; where
  the PCC calls for an environmental and social performance
  security, it is recorded as an explicit kind. A bank guarantee
  stays valid until 28 days after the completion certificate and a
  performance bond until one year after it; the page calculates the
  required validity from the certificate date recorded on the
  certified final claim, names any expiry before it in days, and
  names a submission after the Letter of Acceptance date as late by
  that many days. Same source.
- **Final account** — GCC 59 (also outside the original scope): a
  detailed account before the end of the defects liability period,
  certified and approved within 56 days. Same source.
- **The US FAR system** is a separate contract system by name and is
  never mixed with the World Bank system, because their retention
  rules conflict: 52.232-5 (May 2014), monthly progress payments on
  approved estimates, retention of at most 10% only where progress
  is inadequate and full payment where it is adequate —
  <https://www.acquisition.gov/far/52.232-5>; and 52.232-27
  (January 2017), payment timing (14 days for a progress payment,
  and the final later at 30/30 days) —
  <https://www.acquisition.gov/far/52.232-27>.
- **Returning a defective claim** — under FAR, 52.232-27 allows a
  defective invoice to be returned within 7 days —
  <https://www.acquisition.gov/far/52.232-27>; under the World Bank
  system the return is a recorded fact with a date and a reason,
  and the program invents no contractual consequence the source
  does not state.
- **Currency** is a user-named setting for each contract. Changing
  it after a claim has been submitted or certified or a payment
  recorded does not pass silently: the frozen figures were recorded
  in the old currency, and the certified CSV keeps it, so the change
  needs an explicit confirmation naming both currencies and the
  numbers of claims and payments, on the settings screen, and is
  recorded in the audit with the old and new currencies; without
  the confirmation nothing is saved. Before any such history, the
  correction is ordinary.
- **Money-bearing contract settings** — contract value, completion
  date, retention, advance and its recovery, delay damages and
  their cap, defects period, payment due period, rounding,
  fiscal-year start month, contract system, and the re-rating rule
  with both thresholds — are what the submitted and certified claim
  figures and recorded payments were calculated with, or are read
  over them. Changing any of them after such history exists does
  not pass silently: it needs an explicit confirmation naming every
  changed field with its old and new values and the numbers of
  claims and payments, and is recorded in the audit as old to new;
  without the confirmation nothing is saved. The certified figures
  themselves stay frozen either way, and before any history the
  correction is ordinary.
- **Country** has no contractual source: it is a user-named setting
  for each contract, required explicitly at creation and correctable
  in settings, never assumed and never inferred from the currency
  or the contract system.
- **Fiscal quarter and year boundaries** have no contractual
  source: the fiscal-year start month is a user-named setting for
  each contract and is never assumed to be January.
- **Rounding**: no source above fixes a rounding rule, so it is a
  written setting the user chooses for each contract from named
  options (for example, each item rounded half-up to two places and
  the total the sum of the rounded items), printed on every claim.
  Money is `Decimal` end to end, never `float`.

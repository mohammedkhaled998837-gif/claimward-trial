# Claimward — several contracts together (design)

The technical-office engineer rarely runs one contract. This design adds
the portfolio view an engineer with several live contracts needs:
several contracts
in one database, each with its own named settings, currency, rule set,
people and final account — and a dashboard that answers, per contract
and per currency: certified, paid, overdue, retention held, advance
still to recover. Nothing is summed across currencies, ever.

Ground rules: every rule beside its
source link in the README, what has no source the user decides (nothing
preselected), Decimal money end to end, six import/form bugs absent,
everything done from the screen undoable/correctable from the screen,
no module the user's day does not reach. Payment
due-day rules are the already-sourced ones: SPD GCC 45 (28 days in the
fixture contract's setting) and FAR 52.232-27 (14 days) — see
`docs/sources.md`; the number itself always comes from the contract.

## 1. Portfolio dashboard

One screen, Arabic+English, as-of date chosen by the engineer (starts
empty; the screen asks, it does not assume today). One row per
contract, grouped by currency with a subtotal block per currency and
**no grand total across currencies**:

- contract code + name, owner, rule set, stage (active / final
  certified / defects period / closed), engineer, consultant;
- original amount, revised value (approved VOs only), certified gross
  cumulative, % certified of revised (denominator printed);
- retention withheld / released / **held**, advance paid / recovered /
  **outstanding**, delay damages deducted cumulative;
- net payable cumulative, paid cumulative, outstanding, and of the
  outstanding: **overdue** (due date before as-of) and not yet due,
  each tranche listed with claim number, certificate date, due date
  (certificate + this contract's payment-due setting), amount, days
  overdue. A tranche due on the as-of date is not overdue.
- next action per contract: draft claim open, awaiting consultant,
  certificate expected, retention release due (defects end date),
  final account incomplete — with the date it falls due.

Identities are those in `fixtures/multi-contract/README.md`, computed
from certified snapshots and recorded payments only — never from draft
or claimed figures. Claimed-but-uncertified is shown in its own column,
labelled claimed, and never enters payable/overdue. CSV export carries
the as-of date, per-currency blocks, and the tranche list; a spreadsheet
formula-injection escape applies as elsewhere.

Tranches are derived, never entered: per claim, net payable period
(gross − Δretention held − advance recovered − damages, all from the
certified snapshot) minus the payment allocations recorded against
that contract+claim. Allocation is explicit, entered by the engineer;
the program never auto-allocates. A payment whose allocations do not
sum to its amount, an allocation above a claim's net payable, or an
allocation to another contract's claim or to an uncertified claim is
refused with nothing saved. A partial allocation leaves a partial
tranche with the claim's original due date (certificate date + this
contract's payment-due setting); correcting an allocation needs a
reason and re-derives both claims' tranches, old dashboard exports
unchanged.

Currency conversion is not built in and not invented: if the engineer
wants a converted view, they enter rate + date + source by name, and
the converted figures appear in a separate, labelled block that never
feeds the per-currency totals. (The owner's named decision; no source governs a
rate.)

## 2. Engineer workload

Counts, not money, so they may cross contracts: per engineer and per
consultant — contracts carried, draft claims open, claims awaiting
certification with oldest waiting days, measurement sheets due this
month, overdue tranches they own, finals/defects deadlines in the next
90 days. A person leaving is recorded with date+reason; their name
stays frozen on claims they prepared/certified, open work is
reassigned explicitly or left named unassigned — never silently moved.

## 3. Cross-contract isolation

The failure this section exists to prevent: money or identity leaking
between contracts.

- Every record (BOQ item, VO, claim, deduction, sheet, payment,
  import batch) belongs to exactly one contract; every query, export
  and screen is scoped by it. Claim/VO/item numbers are unique
  **per contract**, so claim 4 and VO-01 may exist on A and C at once.
- Settings never inherit: currency, rounding, retention, advance,
  damages, fiscal-year start, payment-due days are answered per
  contract with nothing preselected from a sibling contract. Copying
  settings from another contract is an explicit action that shows
  every copied value for confirmation.
- Import identity (content hash) is per contract+file kind: the same
  BOQ file applied to A is still rejected on A twice, and applying it
  to C is a separate, named decision the screen surfaces ("this file
  was applied to contract A on …") before importing.
- Search and lists always show the contract code; a form opened from
  contract A cannot post into B (contract id in the form, checked
  server-side like the CSRF token; mismatch refused, nothing saved).
- Deleting/archiving a contract is refused while it has certified
  claims; archiving hides it from the dashboard by explicit filter,
  totals state whether archived contracts are included, and unarchive
  restores it. Backup is the whole database; per-contract export is a
  labelled extract, and restore is verified whole (queue item 14).

## 4. Final account per contract

Each contract closes on its own clock: final claim, completion
certificate, retention halves, defects end, advance fully recovered,
damages settled, outstanding tranches zero or named with reasons.
The dashboard stage moves active → final certified → defects → closed
only by recorded events with dates; a closed contract refuses new
claims/imports (corrections by supersede only, original preserved),
and reopening needs a reason and is audited. Portfolio totals keep
closed contracts in their currency block until the engineer filters
them out — the filter state is printed on the report.

## 5. Screen paths

- **Contracts** list → **Portfolio** dashboard (as-of form, currency
  blocks, tranche drill-down to the claim) → contract page (existing).
- **Workload** page per engineer/consultant.
- Every dashboard number drills to the claims/payments behind it;
  no number is a dead end.

## 6. Undo / correct

Dashboard is read-only; corrections happen on the owning contract's
screens (supersede claim, correct payment allocation with reason,
reassign engineer, archive/unarchive, correct as-of by re-running).
A corrected certified claim changes the dashboard through a named
delta line in the next report run — old exported dashboard CSVs are
frozen files and never rewritten.

## 7. Module impact

The dashboard and workload screens live in the web pages over
`store.py` (scoped queries, tranches), `domain.py` (identities,
overdue rule) and `importing.py` (payments import). Every module
must be reachable from a screen the engineer actually uses.

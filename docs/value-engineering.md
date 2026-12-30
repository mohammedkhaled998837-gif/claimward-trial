# Value engineering

(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor may prepare, at its own cost, a value
engineering proposal at any time, including at a minimum
the proposed change and difference, a full cost/benefit
analysis including life cycle cost, any effect on
performance or functionality, and the proposed work, its
program and sufficient ES information, GCC 42.7. Benefit,
decision and price outcome are chosen explicitly; an
approved reduction pays the PCC percentage of the
reduction, typed from the PCC, and an approved increase
with reduced life cycle costs pays the full increase.
Totals are kept per currency, never mixed.)

- Each proposal is recorded at `/contracts/{id}/value-engineering` with
  its reference and date, and all four contents are required; the
  absence of any one is refused and nothing is recorded.
- The benefit is chosen explicitly with no default: accelerating the
  completion period, reducing the Contract Price or life-cycle costs,
  improving quality, efficiency, safety, or sustainability, or another
  named benefit without impairing functionality. Another benefit left
  unnamed, or a name on a listed benefit, is refused.
- The Employer's decision is chosen explicitly (awaiting, accepted, or
  rejected); the decision reference and date are required with
  acceptance or rejection, refused while awaiting, and a decision date
  before the proposal date is refused by name.
- The Contract Price outcome is recorded for an accepted proposal only
  and chosen explicitly: a reduction by an amount in a named currency
  with the PCC percentage typed from the PCC (the Contractor is paid
  that percentage of the reduction, and no percentage is invented); an
  increase by an amount and currency with a positive reduction in life-
  cycle costs (the Contractor is paid the full increase); or no change,
  with no amount and no percentage.
- The money is Decimal, and totals are kept per currency separately —
  reduction, increase, life-cycle reduction, and amount payable — never
  mixing currencies.
- Correcting the PCC percentage, cancelling, and restoring each need a
  written reason and preserve the history; a duplicate reference
  (differing only in letter case, spacing, or an invisible character) is
  refused by name.
- Source: SPD Small Works Sep 2025 GCC 42.7.

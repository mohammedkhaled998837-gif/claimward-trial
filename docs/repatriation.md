# Repatriation

(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall at its own expense provide the means of
repatriation to its Personnel at the Site to their home
countries, and suitable temporary maintenance from cessation of
employment to the programmed departure; on default the Employer
may provide the same and recover the cost from the Contractor,
GCC 9.4.4. Provider, maintenance and departure are explicit
choices with no defaults; employer-provided cost is required
and recoverable totals are kept per currency, never mixed.)

- Each person is recorded at `/contracts/{id}/repatriation` with
  reference, name, home country exactly as typed, employment cessation
  date, and programmed departure (not before cessation).
- Who provided the transport is an explicit choice with no default: the
  Contractor at its own expense, the Employer on the Contractor's
  default, or not yet provided; the means of transport is named when
  provided. Temporary maintenance is an explicit choice, its description
  required when provided and its absence named against the clause.
  Departure state is departed, with an actual date not before cessation,
  or awaiting, with no date.
- The cost is Decimal in a named currency. Correcting provision,
  cancelling, and restoring each need a written reason and preserve the
  history; a duplicate reference (differing only in letter case,
  spacing, or an invisible character) is refused by name.
- Source: SPD Small Works Sep 2025 GCC 9.4.4.

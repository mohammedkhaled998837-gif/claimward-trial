# Supply of water

(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(The Contractor shall, having regard to local conditions,
provide on the Site an adequate supply of drinking and other
water for the use of the Contractor's Personnel, GCC 9.4.9.
Kind and supply state are explicit choices with no defaults;
not yet provided is named and no adequate quantity is
invented.)

- Each supply point is recorded at `/contracts/{id}/water-supply` with
  its reference, source, place, and the local conditions regarded, typed
  exactly as they are with nothing invented; the kind is an explicit
  choice from the clause's two words, drinking or other, with no
  default.
- The supply state is an explicit choice: provided, with the provision
  date, a positive quantity, and a named unit; or not yet provided,
  named as such with no fields, and no quantity is invented for
  "adequate".
- Totals cover standing points, provided and not yet provided, drinking
  and other, and the quantity provided per unit separately, never mixed.
  Correcting the supply state, cancelling, and restoring each need a
  written reason and preserve the history; a duplicate reference
  (differing only in letter case, spacing, or an invisible character) is
  refused by name.
- Source: SPD Small Works Sep 2025 GCC 9.4.9.

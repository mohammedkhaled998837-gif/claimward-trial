# Disorderly conduct prevention

**Disorderly conduct prevention** — GCC 9.4.5, SPD Small Works,
September 2025:
<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>.
The Contractor shall at all times during the progress of the
Contract use its best endeavors to prevent any unlawful,
riotous or disorderly conduct or behavior by or amongst the
Contractor's Personnel. Conduct type, review state
and incident state are explicit choices with no defaults; not
yet reviewed is named and no review interval is invented.

- Each prevention measure is recorded at `/contracts/{id}/disorderly-
  conduct` with its reference, the measure, the personnel group, the
  place, the person responsible, and the date the measure started; the
  conduct type is an explicit choice from the clause's three words with
  no default.
- The review state is an explicit choice: reviewed, with date and
  outcome; or not yet reviewed, named as such with no fields, and no
  review period is invented for "at all times".
- The incident state is an explicit choice: no incident recorded, or one
  occurred, with its date and description; a review or incident date
  before the measure started is refused.
- Totals cover standing measures, breakdown by conduct type, reviewed
  and not yet reviewed, and those with no incident and with an incident.
  Correcting the review or incident, cancelling, and restoring each need
  a written reason and preserve the history; a duplicate reference
  (differing only in letter case, spacing, or an invisible character) is
  refused by name.
- Source: SPD Small Works Sep 2025 GCC 9.4.5.

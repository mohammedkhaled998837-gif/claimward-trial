# Release from performance

(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(If the Contract is frustrated by the outbreak of war or any
other event entirely outside the control of either the
Employer or the Contractor, the Project Manager shall
certify that the Contract has been frustrated. The
Contractor shall make the Site safe and stop work as
quickly as possible after receiving this certificate and
shall be paid for all work carried out before receiving it
and for any work carried out afterwards to which a
commitment was made, GCC 64.1. Kind is chosen explicitly,
the certificate reference and date are recorded together,
safe/stopped dates before the certificate are refused, and
payable totals are kept per currency, never mixed.)

- Each event is recorded at `/contracts/{id}/frustration-events` with
  its reference, date, and description; if the certificate reference and
  date are both absent the event is named awaiting the certificate, and
  the waiting time is judged only at a chosen as-of date.
- A site-made-safe or work-stopped date with no certificate, or before
  the certificate date, is refused naming GCC 64.1. "As quickly as
  possible" has no number in the source, so the days after the
  certificate are shown and no limit is invented.
- The money is Decimal in a named currency: work before receipt of the
  certificate and committed work after it. A positive amount with no
  certificate is refused, and a description of the commitment is
  required if its amount is positive and refused if it is zero. The
  payable amount is the sum of the two.
- Correcting the description, cancelling, and restoring each need a
  written reason and preserve the history; a duplicate reference
  (differing only in letter case, spacing, or an invisible character) is
  refused by name and nothing is recorded.
- Source: SPD Small Works Sep 2025 GCC 64.1.

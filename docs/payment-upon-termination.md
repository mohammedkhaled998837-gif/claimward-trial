# Payment upon termination

On Contractor fundamental breach, payment is for work done and
Materials ordered, less advance payments received and less the
PCC percentage of the work not completed; additional Liquidated
Damages do not apply, and any excess due to the Employer is a
debt payable to the Employer (GCC 62.1). On Employer convenience
or fundamental breach, payment covers work, Materials, removal
of Equipment, repatriation of personnel employed solely on the
Works, and protecting and securing the Works, less advance
payments (GCC 62.2), with no debt invented for a negative
result.

- Each certificate is recorded at `/contracts/{id}/termination-payments`
  with its basis chosen explicitly with no default and its money as
  Decimal in a named currency; the PCC percentage is typed from the PCC
  itself.
- Fields belonging to the other basis are refused on the wrong basis,
  and a certificate dated before the termination date is refused.
- Correcting the description, cancelling, and restoring each need a
  written reason and preserve the history; totals are kept per currency
  separately, never mixed.
- Source: SPD Small Works Sep 2025 GCC 62.1–62.2
  (<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

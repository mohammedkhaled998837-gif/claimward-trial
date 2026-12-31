# Advance payment use

The Contractor is to use the advance payment only to pay for
Equipment, Plant, Materials, and mobilization expenses
required specifically for execution of the Contract, and shall
demonstrate that use by supplying copies of invoices or other
documents to the Project Manager, GCC 53.2. Purpose, specific
requirement and evidence are explicit choices with no
defaults; a use outside the list or not specifically required
is named not permitted, and a permitted use with no evidence
yet is named not yet demonstrated. Totals are kept per
currency, never mixed. Source: SPD GCC 53.2
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

- Each use is recorded at `/contracts/{id}/advance-use` with its
  reference, date, description, and a positive Decimal amount in a named
  currency.
- Another use must be named and is named not permitted under GCC 53.2; a
  name on a listed purpose is refused. Whether the expense was required
  specifically for execution of the Contract is chosen explicitly, and a
  listed purpose that was not specifically required is named not
  permitted.
- The evidence is chosen explicitly: a copy of an invoice or another
  named document, with the evidence reference and its delivery date to
  the Project Manager required with it and refused without it; or no
  evidence yet, and the use is named not yet demonstrated.
- Totals are kept per currency separately — total, demonstrated, not yet
  demonstrated, and not permitted — never mixing currencies. Correcting
  the amount, cancelling, and restoring each need a written reason and
  preserve the history; a duplicate reference (differing only in letter
  case, spacing, or an invisible character) is refused by name.
- Source: SPD Small Works Sep 2025 GCC 53.2.

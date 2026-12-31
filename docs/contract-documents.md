# Contract documents

The documents forming the Contract are interpreted in the
order of priority (a) Agreement, (b) Letter of Acceptance,
(c) Contractor's Bid, (d) Particular Conditions of Contract,
(e) General Conditions of Contract including Appendices,
(f) Specification, (g) Drawings, (h) Bill of Quantities
(Activity Schedule in lump-sum contracts), (i) any other
document listed in the PCC as forming part of the Contract.
Kind is chosen explicitly, priority is derived from the
kind, an "other" document names its PCC listing, missing
kinds are named, and a conflict check names the document
that prevails -- same kind is same rank, with no order
invented within a kind. Source: SPD Small Works Sep 2025 GCC 2.3
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).

- Each document is recorded at `/contracts/{id}/contract-documents` with
  its reference, title, date, and description; priority is derived from
  the kind and is never typed in.
- An "other" document (i) must name where it is listed in the PCC, and a
  listing reference on any other kind is refused. Kinds with no standing
  document yet are named missing on the page, and a conflict check
  between two standing documents names the one that prevails by
  priority.
- Correcting the title or description, cancelling, and restoring each
  need a written reason and preserve the history; a duplicate reference
  (differing only in letter case, spacing, or an invisible character) is
  refused by name and nothing is recorded.
- Source: SPD Small Works Sep 2025 GCC 2.3.

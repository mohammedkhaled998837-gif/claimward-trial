# Changelog

All notable changes to Claimward are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.1] - 2027-01-01

### Fixed

- A date typed without dashes, such as 20260302, is refused on every
  form and by the payment register, and read as 2026-03-02 in an
  address. Newer Python versions accepted it and kept the text as typed, so a payment dated that way
  was missing from receivables aging and from every report up to a day.

## [0.3.0] - 2026-12-31

### Changed

- Cleanup only, no new feature. Register groups K-V merged onto the
  shared register helpers: store list/get for 15 registers and the
  repeated page opening and entry-card tail for 85 register pages,
  each group compared against 0.2.0 with no differing register.
  Create, correct, standing row, status change and money files were
  not moved.
- `claimward/web.py` imports the names it uses explicitly instead of
  a star import, and `claimward/pages/backup.py` keeps its imports at
  the top of the file. The global lock in `web.py` is unchanged.
- The archived-contract protection in the store is now an explicit
  decorator above each of the 677 protected functions instead of
  being installed by `setattr` at import time; the protected list is
  identical by name and type and each function still refuses an
  archived contract.
- Ten named `except Exception` clauses (price adjustment, claim
  events, claim submission, measurement import, prolongation lines,
  certified amount and the settings comparison) now name the decimal
  arithmetic and calculation errors that actually arrive there. The
  refusal and reply text is unchanged; the clauses in `web.py`,
  `web_security.py`, `store.py` and the migrations stay as they were.

## [0.2.0] - 2026-12-31

### Added

- Withholding lines on a claim (GCC 44.7–44.9 or a named other
  obligation): assessed amount, written reason and release condition,
  held from that certificate, tracked as held on the claim, in the
  CSV and in the contract position, and released once by a named act
  in a later claim. A withholding can be withdrawn before its claim
  certifies and a release undone before the releasing claim certifies.
- Operations endpoints for the local server: `/healthz`, and
  `/metrics` in Prometheus text format (request count and duration,
  uptime, database and schema state, error count by exception type).
  Unexpected errors answer with a named message instead of a stack
  trace, and local error tracking keeps the last 50 errors on this
  machine only — time, method, route shape and exception type, never
  a name, a form value or an exception message. Nothing is sent to
  an external service.
- Setup alternatives beside the plain virtual-environment install:
  `docker-compose.yml` (builds the Dockerfile, port 8762, database
  on a named volume so it survives a rebuild) and a devcontainer
  that installs the locked requirements. The README setup section
  names the three environment variables.

### Changed

- The README and the program text are now English only; the README
  is no longer bilingual. Arabic names, notes and files entered by
  the user, Arabic-Indic numerals and Windows-1256 CSV files still
  work as data.
- The documentation pages under `docs/` carry their lead sentence
  in English again, with its heading, clause number and source
  link beside it, instead of the parenthetical fragment that was
  left when the Arabic text was removed. A sentence with no source
  and no code behind it was not written.
- Oversized modules split by job, with no behaviour change proven
  per split: the store, the web routes, the schema tables, the
  migration steps, the claim calculation helpers, the contract and
  claim pages, payments and portfolio storage, and the claim-events
  and final-checklist modules. No source module is over 500 lines.

### Fixed

- A correction made today to an old claim is calculated under the
  terms of its own day, not today's settings, and lands in the
  quarter of its certificate, so a closed quarter or month does
  not change. Debt age and late-payment interest run from the
  first certificate in the chain, and a returned payment keeps
  the date it was returned, which the reversal form now asks for.
- Materials on site, purchase orders and cost to complete now round
  by the contract's rounding rule (line or total, half-up or
  half-even, cent or whole unit), on screen and in CSV alike,
  instead of a built-in default.
- A converted cost-to-complete table names the recorded exchange
  rate and the contract currency it converted into, on screen and
  in the CSV conversion line; without a recorded rate the figures
  stay unconverted and say so.
- Materials import asks for the file encoding explicitly — UTF-8 or
  Windows-1256, nothing preselected and nothing filled in by the
  server — and the RFI register reads a semicolon-separated file
  like the other registers.
- Contract-page links name the RFI register and cost to complete,
  so both are findable by name from the contract page.

## [0.1.0]

### Added

- Monthly payment claims for the contractor's technical
  office, running locally with a SQLite database.
- Contract setup recorded from the signed contract: currency, contract
  amount, retention and how it is released, defects liability period,
  payment due days, advance payment and its recovery, delay damages and
  their cap, completion date, re-rating rule, and rounding rule.
- BOQ import from `.xlsx` and `.csv` with Arabic or English columns,
  a preview, and every error reported at once with its row number;
  a file with errors imports nothing.
- Item-by-item measured quantities, current or cumulative, with
  measurement sheets, from the screen or from a measurement file.
- Approved variation orders in the money; unapproved orders stay out
  of the calculation until their approval is recorded.
- Previous certified / current / cumulative per item, with retention,
  advance-payment recovery, delay damages, and net payable.
- Printable claim pack and labelled CSV export (claimed or certified)
  with the settings used, retention/advance/damages statements,
  variation-order summary, consultant deductions, and measurement
  sheets. Certified figures are frozen, and the claimed version stays
  retrievable after certification.
- Consultant deductions recorded with amount and written reason; the
  next claim starts from the certified figures, not the claimed ones.
- Returned claims: return date and written reason recorded, the
  submitted version preserved, and a reworked version resubmitted and
  certified under the same number.
- Quarterly and annual reports per contract, by each contract's
  recorded fiscal-year start month, with different currencies shown
  side by side and never added together.
- Final claim with completion certificate date, retention release,
  advance settlement, and delay damages.
- Subcontractor claims and payments, portfolio and workload views,
  price adjustment and late-payment interest, claims and prolongation,
  and a final account checklist.
- Undo or correction from the screen for actions taken on the screen,
  and backup and restore of the database with integrity checks.

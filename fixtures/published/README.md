# Published files — sources and expected results

Real files from other programs, checked through the import screen.
No published file is copied into this repo: neither publisher states
terms allowing redistribution here, so each file is described and
linked, with the hash of the copy retrieved.  Re-retrieve, verify the
hash, then run `check_published.py <file>` or import it on screen.

## 1. Etheridge Shire Council tender BOQ (Australia)

- Published by: Etheridge Shire Council, tender ESC2026-029,
  replacement of security fencing at Georgetown / Forsayth airstrips.
- URL: https://www.etheridge.qld.gov.au/files/assets/public/v/1/development/documents/tenders/esc2026-029/esc-2026-029-bill-of-quantities_1.xlsx
- Retrieved: 2026-12-29.  Size: 38,473 bytes.
- SHA-256: `763739279c36951335a2d4b0d6350b23ed1af7e29263d49c7d628ed009e8b31d`
- Terms: no redistribution licence found on the council site — not
  copied here.
- Shape: 4 sheets (Georgetown, Forsayth, and a quantity build-up
  sheet each); import reads the first sheet.  Title rows 1–4, header
  row 5 (`Item | Description of Work | Est Qty | Unit |
  Rate ($) (GST Ex) | Amount ($) (GST Ex)`), a summary/total block
  (rows 6–7), a disclaimer row (8), the header repeated (row 9),
  section rows between 15 items (rows 14–40), a blank row (41) and
  `TOTAL LUMP SUM AMOUNT for ITEM A` (row 42).  Rates are blank for
  the tenderer to fill; amounts are formulas cached as 0.
- Expected on import: **0 imported**.  15 hard errors, one per item:
  `rate (الفئة): missing (empty cell)` on rows 14, 15, 16, 18, 20, 22,
  24, 26, 28, 30, 32, 34, 36, 38, 40 — a blank rate is never filled.
  22 decisions for the user to confirm: header line 5, summary row 6,
  total rows 7 and 42, repeated header row 9, and 17 text/section
  rows.  Nothing is silently skipped.
- Derived priced copy (ours, labelled derived, not in repo): rates
  filled deterministically and amounts/totals set as Excel would
  cache them; SHA-256
  `9fbc9a189012665a004f80d2480cb1084f5dab2c1fd50761c2816f57533b753f`.
  Expected: 15 items after confirming the 22 decisions, items total
  **355,627** = the file's stated totals (rows 6, 7, 42); importing
  the same file again is rejected and totals do not change.
- Derived erroneous copy (ours): stated total on row 42 lowered by 1
  to 355,626; SHA-256
  `e6e592702bb3b6bfed746022f24e3c96ddb61cca4d73a605604c68c996ef3302`.
  Expected: exactly one hard error naming line 42 and both totals,
  0 imported.

The header/section/total shape is locked by
`tests/test_published_boq_shape.py` with our own rows.

## 2. LA County Public Works payment report (USA)

- Published by: Los Angeles County Department of Public Works,
  contractor payment report (a real monthly claim: bid quantity,
  total / previous / current quantity, unit price, current amount).
- URL: https://dpw.lacounty.gov/general/projects/ContractorPayment_report.aspx?project_id=RMD2504001&payment_id=7575
- Retrieved: 2026-12-29.  Size: 66,301 bytes (HTML).
- SHA-256: `7f49dc9e1ab04cd6e87f6b42ad6f7f997e25b5287f8446e673933582b0a281bc`
- Terms: no redistribution licence stated — not copied here.
- Expected check: 45 payment lines; on every line
  previous + current = total quantity and
  current × unit price = current amount, 0 mismatches;
  current amounts sum to **751,558.70**.

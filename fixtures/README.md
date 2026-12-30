# Claimward fixtures — what each file is and what import must do with it

These files are a hand-computed project,
in the shapes real files arrive in: Arabic and English descriptions side by
side, two date formats, a duplicate row, missing fields. Money values were
chosen so `Decimal` arithmetic is exact and every rounding step is visible
(rebar lines land on fractions of a piastre on purpose).

Row numbers below count the header as row 1, as a spreadsheet shows them.

## Files

| File | What it is |
|---|---|
| `contract-settings.csv` | The fixture contract's named settings: currency, retention %, advance %, recovery method, liquidated-damages rate/cap, rounding rule, dates. These are **this contract's** values, never program defaults. |
| `boq-clean.csv` / `boq-clean.xlsx` | The same clean BOQ (8 items) in both formats. Import must accept both and produce identical items. |
| `boq-dirty.csv` / `boq-dirty.xlsx` | The same dirty BOQ in both formats: 1 valid row, 12 error rows (listed below). |
| `variation-order-vo01.csv` | One **approved** variation order adding item 05.01 (waterproofing, 800 m2 × 210.75 = 168,600.00 EGP). |
| `measurements-claim1.csv` | Claim 1 (January 2027) quantities; dates ISO `YYYY-MM-DD`. |
| `measurements-claim2.csv` | Claim 2 (February 2027) **claimed** quantities, including 1,500 m2 plaster before certification; dates `DD/MM/YYYY`. |
| `consultant-deduction-claim2.csv` | The consultant's deduction in claim 2: 100 m2 plaster rejected, 18,535.00 EGP, with the reason in Arabic and English. Certified plaster cumulative becomes 1,400 m2. |
| `measurements-claim3.csv` | Claim 3 (March 2027) quantities; plaster current 950 m2 = 850 new + 100 rectified and re-claimed, because claim 3 starts from **certified** 1,400 m2, cumulative measured 2,350 m2. |
| `measurements-final.csv` | Final claim (April 2027) last quantities, executed before the 2027-04-09 completion certificate. |
| `measurements-dirty.csv` | Measurement import errors, listed below. |
| `make_xlsx.py` | Standard-library-only script that regenerates both `.xlsx` files from their `.csv` twins: `python3 fixtures/make_xlsx.py`. |

## Formats the importer accepts — and nothing it guesses

- BOQ columns, in order: `item_code, description_ar, description_en, unit,
  boq_quantity, rate`. Item codes are text (`01.01` keeps its leading
  zero). Units in the fixtures: `m3`, `m2`, `t`.
- Measurement columns: `claim_no, item_code, quantity_current,
  cumulative_measured_quantity, measured_date, location, notes`.
- Dates: exactly two formats are accepted — ISO `YYYY-MM-DD` and
  `DD/MM/YYYY` (day first, as written in Egypt). `02/13/2027` is an error,
  never reinterpreted as month-first. Any other format is an error with a
  row number, never a guessed date.
- Numbers: plain ASCII decimals (`4620.40`). Arabic-Indic digits (`١٠٠`),
  thousands separators, text such as `TBD`, and blanks where a number is
  required are errors — reported, never silently read as zero.
- Encoding: UTF-8, Arabic text included.

## Expected import behaviour

- **All errors at once**, each with its row number and what is wrong.
  The engineer fixes the file once, not twelve times.
- A file with errors imports **nothing** until it is clean. The program
  never says "imported successfully" when it imported nothing; if a
  partial import is ever offered, it must name exactly which rows were
  skipped and require explicit confirmation.
- The clean BOQ imports 8 items and shows the BOQ total for checking
  against the contract price: **5,965,638.25 EGP**, the sum of
  85,500.00 + 27,150.00 + 342,090.00 + 2,079,180.00 + 2,388,766.25 +
  368,192.00 + 444,840.00 + 229,920.00 (each line quantity × rate,
  rounded half-up to 2 decimals).

## `boq-dirty` — every error, by row

Row 2 is valid. Every other data row has exactly one error:

| Row | Error the importer must report |
|---|---|
| 3 | Duplicate `item_code` `01.01` (first occurrence row 2) |
| 4 | Missing `rate` for item `01.02` |
| 5 | Missing `unit` for item `02.01` |
| 6 | Negative `boq_quantity` (-450) for item `02.02` |
| 7 | Non-numeric `rate` (`TBD`) for item `02.03` |
| 8 | Missing `item_code` |
| 9 | Missing description (both `description_ar` and `description_en` blank) for item `03.01` |
| 10 | Missing `boq_quantity` for item `03.02` |
| 11 | Negative `rate` (-95.80) for item `04.01` |
| 12 | Non-ASCII digits in `boq_quantity` (`١٠٠`) for item `04.02` — report it, never read as 0 or 100 silently |
| 13 | Zero `boq_quantity` for item `04.03` — a BOQ item must have a positive quantity |
| 14 | Wrong number of fields (7 fields, expected 6) for item `04.04` |

Expected result: **12 errors reported together, 0 items imported.**

Note on row 4: under GCC 45.4 of the World Bank SPD Small Works an item
with no rate entered is not paid and is deemed covered by other rates —
which is exactly why a missing rate must stop the import and be decided
by the engineer, not slip through as zero. See `docs/sources.md`.

## `measurements-dirty` — every error, by row

Row 2 is valid. Every other data row has exactly one error:

| Row | Error the importer must report |
|---|---|
| 3 | Duplicate measurement for item `03.02` in claim 2 (first occurrence row 2) |
| 4 | Unknown `item_code` `99.99` (not in the BOQ or any approved variation order) |
| 5 | Missing `quantity_current` for item `03.01` |
| 6 | Negative `quantity_current` (-5) for item `02.02` |
| 7 | Invalid date `2027-13-40` for item `02.03` |
| 8 | Invalid date `02/13/2027` for item `01.01` (slash dates are `DD/MM/YYYY`; month 13 does not exist) |
| 9 | Non-numeric `quantity_current` (`كثير`) for item `01.02` |
| 10 | `cumulative_measured_quantity` (100) less than `quantity_current` (1800) for item `04.01` |

Expected result: **8 errors reported together, 0 measurements imported.**

## The story the clean files tell

January: foundations. February: structure and masonry, the approved
waterproofing variation, and plaster claimed at 1,500 m2 but certified at
1,400 m2 after the consultant's rejection. March: reinforced concrete
cumulative reaches 468.5 m3 against a BOQ quantity of 450 m3 (overrun,
paid at the BOQ rate — see the GCC 41.1 check in the hand calculation),
the rejected plaster is rectified and re-claimed, painting starts.
April: last plaster and painting, completion certificate 9 days after
the intended completion date, liquidated damages and the first half of
retention in the final claim. Every figure below is computed by hand;
the program must match it exactly.

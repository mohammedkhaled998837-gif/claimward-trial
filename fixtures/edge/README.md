# Claimward edge fixtures — ordinary-but-tricky files and what import must do

These files extend `../README.md` (the clean hand-computed project and the
dirty BOQ/measurement sets); they do not repeat them. They are the shapes a
technical office really produces from Excel: formatted numbers, title rows
above the header, blank rows, Arabic-Indic digits, a zero-priced item, a
variation order reusing a BOQ code, final quantities far over the BOQ, and a
negative current quantity for rectified work — plus the Windows-1256,
semicolon, all-invalid and empty-cell cases.

## Ground rules for every file below

- Line numbers are physical file lines, as a spreadsheet shows them. A title
  row or a blank row still counts, so an error after one keeps its real line
  number.
- All errors are reported at once, each with its line number. A file with
  errors imports **nothing** until it is clean, and the result says plainly
  how many rows were imported — `0` when it is zero, never "success" or
  "applied" for an import that brought in nothing.
- No value is ever filled in by the program: an empty required cell is an
  error with its line number, never a default, a copied value from the row
  above, today's date, or zero.
- Where a contract rule governs, the expected outcome cites it from
  `../../docs/sources.md` (World Bank SPD Small Works, September 2025:
  https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt).
  Where no source governs — file encoding, delimiter, header position,
  number format — the program must ask the user or reject clearly; it never
  guesses silently.
- BOQ edge files are standalone import attempts into a fresh contract with
  no BOQ yet, unless a precondition says otherwise. Totals are in the
  contract's chosen currency; no file here carries a currency, and the
  program must not assume one.

Outcome labels: **ACCEPT** (rows imported as stated), **REJECT** (0 rows
imported, errors listed), **DECISION REQUIRED** (0 rows imported or added
until the user decides; the outcome after each choice is stated).

## Summary

| File | Outcome |
|---|---|
| `boq-excel-export.csv` | REJECT — 2 errors (lines 3, 4), 0 imported |
| `boq-arabic-indic-rate.csv` | REJECT — 2 errors (lines 3, 4), 0 imported |
| `boq-merged-title-header.csv` | DECISION REQUIRED — confirm header is line 3, then accept 2 items |
| `boq-blank-rows.csv` | ACCEPT — 3 items, blank lines 3 and 5 skipped and reported |
| `boq-zero-rate.csv` | DECISION REQUIRED — confirm the 0.00 rate is intentional, then accept 2 items |
| `variation-order-reused-code.csv` | DECISION REQUIRED — 0 VO items added until the reused code is resolved |
| `measurements-overrun-over-25pct.csv` | ACCEPT with flags — 3 rows; line 2 is GCC 41 territory, never auto-repriced |
| `measurements-negative-current.csv` | DECISION REQUIRED on line 2 + error on line 3 — 0 imported as-is |
| `boq-windows-1256.csv` | DECISION REQUIRED — exact Arabic under Windows-1256 choice, clear rejection under UTF-8 |
| `boq-semicolon.csv` | Either read correctly after showing the delimiter, or reject naming the delimiter; 0 imported on rejection |
| `boq-all-invalid.csv` | REJECT — 7 errors on lines 2–5, plainly 0 imported |
| `measurements-empty-required-cells.csv` | REJECT — 12 errors on lines 3–9, 0 imported, nothing filled in |

## `boq-excel-export.csv` — thousands separators and trailing spaces

What Excel exports when quantity/rate cells carry number formatting: the
values arrive quoted with thousands separators (`"1,000"`, `"36,750.25"`),
and line 2 carries trailing spaces after several fields, as typed cells do.

- Line 2 is **not** an error: spaces around a field are not data. The
  preview shows the trimmed values (`06.01`, `m3`, `120`, `2850.75`), with
  spaces inside the descriptions preserved.
- Line 3: error — thousands separator in `boq_quantity` (`1,000`) for item
  `06.02`.
- Line 4: error — thousands separator in `rate` (`36,750.25`) for item
  `06.03`.
- Result: **2 errors reported together, 0 items imported.** A separator is
  never read silently as either `1000` or `1.000`: no source governs the
  number format of an incoming file, and the accepted format is plain ASCII
  decimals (`../README.md`). If a conversion is ever offered, the converted
  values must be shown for the user's explicit confirmation first.
- Check figure after the user re-exports plain numbers (`1000`, `36750.25`):
  120 × 2850.75 + 1000 × 85.50 + 65 × 36750.25 = **2,816,356.25**.

## `boq-arabic-indic-rate.csv` — Arabic-Indic digits in a rate

The dirty BOQ already probes Arabic-Indic digits in a quantity; here they
are in the money column, with the Arabic decimal separator `٫`:
`١٨٥٫٣٥` on line 3 and `٩٥٫٨٠` on line 4. Line 2 is valid.

- Line 3: error — non-ASCII digits in `rate` for item `06.12`.
- Line 4: error — non-ASCII digits in `rate` for item `06.13`.
- Result: **2 errors reported together, 0 items imported.** The rates are
  never read as 0, and never converted to 185.35 / 95.80 silently; the
  engineer fixes the file to ASCII digits (or confirms shown conversions
  explicitly, if that is ever offered).
- Check figure after fixing: 100 × 50.00 + 2400 × 185.35 + 500 × 95.80 =
  **497,740.00**.

## `boq-merged-title-header.csv` — title rows above the header

A merged title row and a project row sit above the real header, exactly as
an Excel BOQ sheet exports them: title on line 1, project/contractor on
line 2, the `item_code,...` header on line 3, data on lines 4–5.

- **DECISION REQUIRED.** No source governs where a header sits in a file,
  so the program must not guess: it shows that line 1 is not the expected
  header and asks the user to confirm "header is line 3; lines 1–2 are
  titles and will be ignored" — or the user fixes the file. Until then,
  **0 items imported**; the title rows are never treated as data rows and
  never reported as a successful import.
- After confirmation: **accept 2 items** (`06.21`, `06.22`), BOQ total
  10 × 1000.00 + 2.5 × 400.00 = **11,000.00**. Any later error in such a
  file keeps its physical line number (data starts at line 4, not line 2).

## `boq-blank-rows.csv` — blank rows inside the table

Truly empty lines at lines 3 and 5, between three valid items.

- **ACCEPT 3 items** (`06.31`, `06.32`, `06.33`), BOQ total
  10 × 100.00 + 20 × 50.00 + 5 × 200.00 = **3,000.00**.
- The preview reports the skipped blank lines by number ("blank lines 3
  and 5 skipped") — skipping is shown, not silent, and the blank lines are
  not imported as items and do not shift later line numbers.
- A row of empty cells (`,,,,,`) is **not** a blank line: it is a record
  with every required field empty and is an error — see
  `measurements-empty-required-cells.csv` line 9.

## `boq-zero-rate.csv` — an item explicitly priced 0.00

Item `06.41` (site cleaning and handover) has quantity 100 and rate
`0.00`, described as included in other rates; `06.42` is a normal item.

- **DECISION REQUIRED.** An explicitly entered `0.00` is not a missing
  rate (the missing-rate error is `boq-dirty.csv` line 4). Under GCC 45.4
  an item with no rate entered is not paid and is deemed covered by other
  rates (`../../docs/sources.md`), so a zero rate has a real contractual
  consequence and could also be a placeholder the engineer meant to price
  later. The program flags the item and asks the user to confirm it is
  intentionally priced zero / covered by other rates. Until then,
  **0 items imported**; the program never fills in a rate and never
  rejects `0.00` as if the cell were empty.
- After confirmation: **accept 2 items**, BOQ total
  100 × 0.00 + 10 × 250.00 = **2,500.00**, with `06.41` shown at amount
  0.00. Later measurements of `06.41` are paid 0.00 at that rate until a
  variation order changes it.

## `variation-order-reused-code.csv` — VO item reusing a BOQ code

Precondition: `../boq-clean.csv` is imported, so `03.02` is internal and
external plaster at 185.35 EGP/m2. VO-02 is approved and referenced, but
its item reuses code `03.02` for different work (moisture-resistant cement
plaster in bathrooms) at a new rate of 210.00, quantity 300 m2.

- **DECISION REQUIRED — 0 VO items added** until the user resolves the
  code. The program presents the real choices and their money:
  additional quantity of the existing `03.02` at the BOQ rate
  (300 × 185.35 = **55,605.00 EGP**), or a new item that needs its own
  code at the approved new rate (300 × 210.00 = **63,000.00 EGP**), or an
  approved rate change to the existing item, recorded as such.
- Grounding: GCC 42 values a variation at the BOQ rate if the work
  corresponds to a BOQ item and the unit cost is unchanged, otherwise at
  new rates (`../../docs/sources.md`). Whether this work "corresponds" is
  the user's/consultant's call, not the program's.
- Never: a second item coded `03.02`, a silent overwrite of the BOQ rate
  185.35, or a silent merge into the existing item. The approval reference
  in the file does not by itself resolve which item the money belongs to.

## `measurements-overrun-over-25pct.csv` — final quantity over BOQ by more than 25%

Precondition: the fixture contract (`../contract-settings.csv`, initial
contract price 5,965,638.25 EGP, so 1% of it is 59,656.3825 EGP) with
`../boq-clean.csv` imported and previous **certified** cumulative
quantities equal to the BOQ quantities for these three items. The file
carries final measured quantities for claim 4.

| Line | Item | BOQ qty | Final cumulative | Difference | Value of the difference | GCC 41? |
|---|---|---|---|---|---|---|
| 2 | `02.01` plain concrete, 2850.75/m3 | 120 | 160 | +40 = **+33.3%** | 40 × 2850.75 = **114,030.00** | **Yes — both thresholds crossed** |
| 3 | `01.01` excavation, 85.50/m3 | 1000 | 1300 | +300 = **+30.0%** | 300 × 85.50 = **25,650.00** | No — over 25%, but the change does not exceed 1% of the initial contract price |
| 4 | `01.02` backfilling, 45.25/m3 | 600 | 750 | +150 = **+25.0% exactly** | 150 × 45.25 = **6,787.50** | No — the rule is *more than* 25% |

- **ACCEPT 3 rows with flags.** Every overrun is shown with its quantity
  and percentage over BOQ; no quantity is capped at the BOQ quantity.
  Current amounts at BOQ rates: 114,030.00 + 25,650.00 + 6,787.50 =
  **146,467.50 EGP** gross for these lines.
- Line 2 is GCC 41 territory: if the **final** quantity differs from the
  BOQ quantity by more than 25% **and** the change exceeds 1% of the
  initial contract price, the Project Manager adjusts the rate
  (`../../docs/sources.md`, GCC 41). The program **flags it and asks the
  user** for the adjusted rate with its approval (or a recorded decision
  that the BOQ rate stands) before the final account is certified. It
  **never reprices automatically** and never invents the adjusted rate;
  until the user enters one, the line is priced at the BOQ rate and marked
  as awaiting the GCC 41 decision. A rate adjustment that would take the
  contract price more than 15% over the initial contract price needs the
  employer's prior approval (GCC 41) — the program shows that check, it
  does not decide it.
- Lines 3 and 4 prove the thresholds are an AND and a strict "more than":
  flagging them for repricing would be as wrong as missing line 2. (The
  same GCC 41 difference test applies to a final quantity more than 25%
  *under* the BOQ; that direction is not in this file.)

## `measurements-negative-current.csv` — negative current quantity, rectified work

Precondition: previous certified cumulative quantities are 1,400 m2 for
`03.02` plaster (after the claim-2 consultant deduction) and 600 m3 for
`01.02` backfilling. Line 2 claims **-50 m2** of plaster (cumulative
1,350) because previously certified defective plaster was hacked off for
redoing, with the reason written in Arabic and English. Line 3 claims
-700 m3 of backfilling, taking the cumulative to **-100**.

- Line 2: **DECISION REQUIRED**, not a blanket error and not silent
  acceptance. Reducing previously certified work is a real contractual
  act — the Project Manager may exclude or reduce an item previously
  certified in light of later information (GCC 44.6), and defect
  correction sits under GCC 38–39 (`../../docs/sources.md`). The program
  shows the effect (-50 × 185.35 = **-9,267.50 EGP** this claim,
  cumulative certified quantity becomes 1,350 m2, so the next claim starts
  from 1,350) and asks the user to confirm this is a correction of
  previously certified work — and that it is not *also* recorded as a
  consultant deduction, which would reduce the same work twice. The
  written reason is mandatory: the same row with an empty reason is an
  error (see `measurements-empty-required-cells.csv` line 8). The sign is
  never dropped, absolutised, or clamped to zero.
- Line 3: **error** — cumulative quantity -100 is below zero; a reversal
  cannot exceed what was previously certified (600 m3 here).
- Result as-is: **0 measurements imported** — line 3 must be fixed or
  removed and line 2 explicitly confirmed before anything is saved.

## `boq-windows-1256.csv` — Arabic BOQ as Excel on Windows saves it

This file is **Windows-1256 bytes, not UTF-8** (207 bytes,
SHA-256 `d6e64fe1b09144f52673dde25b33ae2245a5740c86d6972c76f7aec1a7908126`).
Do not open and re-save it in an editor; that silently changes the fixture.
The header and numbers are ASCII; the Arabic descriptions are the test.

- **DECISION REQUIRED — encoding is the user's explicit choice**
  (UTF-8 / Windows-1256), asked before import, with strict decoding and a
  preview of the Arabic text before anything is saved.
- With **Windows-1256** chosen: **accept 2 items** with the Arabic read
  exactly — `07.01` «توريد وتركيب أبواب خشبية» (100 m2 × 125.50) and
  `07.02` «دهانات بلاستيك للأسقف» (40 m2 × 300.00) — BOQ total
  **24,550.00**. No character lost, none replaced.
- With **UTF-8** chosen (the wrong choice for this file): strict decoding
  fails on line 2 and the file is **rejected with a clear message naming
  the encoding problem, 0 items imported** — never mojibake, never Arabic
  names silently deleted, never "success". Decoding is never done with
  errors ignored or replaced.

## `boq-semicolon.csv` — semicolon-delimited BOQ

The same BOQ shape separated by `;` instead of `,`, as Excel produces
under locales where the comma is the decimal separator. Numbers here keep
decimal points so the delimiter is the only variable.

- Either acceptable outcome, never a third: the program **detects and
  shows the semicolon delimiter** and, on the user's confirmation, reads
  the file correctly — **accept 2 items**, BOQ total
  500 × 185.35 + 200 × 95.80 = **111,835.00** — or it **rejects the file
  saying the delimiter appears to be `;` where `,` was expected, with
  0 items imported**.
- Never: an incomprehensible parse error, one giant column imported as an
  item, or a success message over 0 items. Whichever outcome the program
  implements, its test pins that outcome for this file.

## `boq-all-invalid.csv` — every row wrong

Four data rows, every one invalid, several with two errors on the line:

| Line | Errors |
|---|---|
| 2 | Missing `item_code`; missing `rate` |
| 3 | Negative `boq_quantity` (-450) for `08.02`; negative `rate` (-95.80) for `08.02` |
| 4 | Non-numeric `boq_quantity` (`كثير`) for `08.03` |
| 5 | Missing `unit` for `08.04`; zero `boq_quantity` for `08.04` |

- Result: **all 7 errors reported together by line, and the result states
  plainly that 0 items were imported.** It never says "success",
  "applied", or "imported" without the zero, and the contract's existing
  BOQ (if any) is unchanged.

## `measurements-empty-required-cells.csv` — empty cells are errors, never filled

Precondition: `../boq-clean.csv` is imported. Line 2 is a valid
measurement; lines 3–9 each probe an empty required cell. These rows are
error probes, not a coherent claim.

| Line | Empty cell | Error the importer must report |
|---|---|---|
| 3 | `claim_no` | Missing `claim_no` — never inferred as the next claim number |
| 4 | `item_code` | Missing `item_code` — never copied from the row above |
| 5 | `quantity_current` | Missing `quantity_current` for `02.01` — never read as 0 |
| 6 | `cumulative_measured_quantity` | Missing cumulative quantity for `02.02` — never copied from current or previous |
| 7 | `measured_date` | Missing `measured_date` for `02.03` — never filled with today's date |
| 8 | `notes` on a negative quantity (-20 m2 plaster) | Missing reason — a negative current quantity requires a written reason (see `measurements-negative-current.csv`); `notes` is otherwise optional |
| 9 | Every cell (`,,,,,,`) | 5 errors on one line: missing `claim_no`, `item_code`, `quantity_current`, `cumulative_measured_quantity`, and `measured_date` — a row of empty cells is a broken record, not a blank line |

- Result: **12 errors reported together by line (the duplicate
  item on row 3 is reported too, not dropped behind the missing
  claim number), 0 measurements
  imported** — including the valid line 2, which is not partially imported
  behind the errors. No empty cell is filled with a program value.

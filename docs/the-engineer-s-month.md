# The engineer's month

This page walks a technical-office engineer through one month of a
contract, from setting the contract up once to the final claim. The
numbered month comes first. The sections after it state the detailed
rules each step follows, so a refusal on screen can be traced to the
rule behind it. Every number comes from the signed contract: the
program proposes no value, hides no default, and asks for anything
not chosen.

## The month, step by step

1. **Contract setup, once.** Record the name, owner, consultant,
   currency, contract system, contract value, retention percentage
   and how it is released, the **defects liability period**, the
   **payment due period in days after the certificate**, the advance
   payment and how it is recovered, delay damages and their cap, the
   completion date, the **re-rating rule with both thresholds** (the
   quantity-difference threshold in percent and the change-value
   threshold as a percent of the initial contract value, or no
   re-rating in the contract), the rounding rule, the **fiscal-year
   start month**, and the current technical-office engineer's name.
   All of it comes from the signed contract: the program proposes no
   value and hides no default, anything not chosen is asked for, and
   the contract page shows every setting exactly as entered.
   Practically impossible values are refused naming the field and its
   bound, with nothing saved, and are corrected on the same screen:
   payment due over 3650 days, a defects period over 18250 days or
   600 months, a percentage over 100%, or non-zero delay damages too
   small to have any effect. Advance instalments, the advance
   guarantee, and their records can each be corrected, cancelled, and
   restored with a written reason; a later instalment is shown as
   scheduled for later and is never deducted early, and instalments
   are never added together with the single-advance setting. The
   guarantee page names any cover shortfall or reducible amount, an
   expired guarantee is shown expired at a date you choose with the
   uncovered amount, and once the advance is fully repaid the page
   says the guarantee can be released.
2. **BOQ import** from `.xlsx` or `.csv` with Arabic or English
   columns. A real tender file may carry titles above the header,
   section rows between items, a total row, a repeated header, and
   headings such as `Description of Work`, `Est Qty`, and
   `Rate ($) (GST Ex)`; the stated total in the file must match the
   sum of quantity x rate or the file is refused by line number, as
   `fixtures/published/README.md` describes.
3. **Monthly measurement.** Enter a current or cumulative quantity
   for each item (the program works out the other), on screen or
   from a measurement file, with measurement sheets recording
   location/axis, dimensions, count, quantity, date, measurer, and
   notes.
4. **Variation orders** are recorded with their number and approval;
   only an approved order enters the money, and an unapproved one
   stays outside the calculation until its approval is recorded.
5. **Calculation.** Previous certified, current, and cumulative for
   each item, then retention, advance recovery, delay damages, and
   the net payable, with every percentage printed beside its line.
6. **Claim and measurement sheets.** The print page and the CSV
   export carry the same figures and are labelled **CLAIMED** or
   **CERTIFIED**, with the settings used, the retention, advance,
   damages, and withholding statements (opening, then this claim,
   then closing), the variation-order summary, the consultant
   deductions, and the measurement sheets with their notes. The
   submitted and certified figures are frozen, and reprinting a
   certified claim after later claims still produces its figures
   exactly as certified.
7. **Consultant deduction**: a quantity and/or an amount with a
   written reason, entered on screen or from a file. From
   certification on, "previous" means the certified figure; a
   rejected quantity never returns silently, but is re-entered after
   its fix as current work, with the fix mentioned. A withholding
   line for an unperformed obligation is released only by a named
   act with an evidence reference and a recorded date in a later
   claim, returning to that claim's net exactly once; a release date
   before the certificate date of the claim it was withheld from is
   refused naming both dates, with nothing changed. A withholding
   can be cancelled before its claim is certified, and a release can
   be cancelled before the releasing claim is certified; after
   certification there is no silent deletion.
8. **Returned claim.** A return recorded by mistake can be cancelled
   from the screen while no reworked version stands on it. The
   technical-office engineer's and the consultant's names appear on
   the claim form, can be edited, and are stored on the claim when
   it is submitted; changing the contract names afterwards does not
   change yesterday's claims.
9. **Quarterly / annual report** from the home page: choose the
   fiscal year and the period, and each contract shows claimed,
   certified, deducted, and net paid, together with retention held,
   the advance balance, and delay damages to date. An original claim
   counts in the quarter containing its period-end date under that
   contract's recorded fiscal-year start month; a correction counts
   only its difference, in the quarter its certificate was issued,
   so a closed quarter never changes.
10. **Final claim**: the last quantities with the **completion
    certificate date**, required on the final claim and shown on it
    against the contractual completion date. Delay days are derived
    from the certificate when the days field is left blank, and
    correcting them to a different number needs a written reason,
    such as an approved extension. Retention is released under the
    contract setting, the advance is settled at exactly the
    remaining balance, and delay damages carry their days and cap.
    Extension decisions (GCC 31) and accepted acceleration (GCC 32)
    are recorded by reference from the extension screen, so delay
    and early days are calculated against the last standing amended
    date while the original date is preserved. For early completion
    the bonus (GCC 52.1) comes from an explicit contract setting:
    the rate (an amount per day, or a percent of the final contract
    price for each early calendar day), the cap, and the percentage
    basis, or an explicit choice that there is no bonus; a blank
    field means not recorded, an early final claim is refused by
    name until it is recorded, and it is never copied from delay
    damages. Correcting a date or setting in a way that reduces the
    bonus needs a written reason. Its statement in the claim and
    the CSV reads: early days minus acceleration days equals the
    days due, times the rate, with its cap and its cumulative.

## Contract setup in detail

Contract setup happens once. It includes the defects liability period
in exact PCC days for GCC 38.1, because the PCC template states it as
a number of days and the period end is the completion certificate date
plus those days. A contract recorded earlier in whole months keeps
that recorded value, never converted by the program, and it can be
corrected to the PCC day count on the settings screen. Exactly one of
days or months must stand: both or neither is refused by name. Payment
due days and the re-rating rule with both thresholds are recorded the
same way, every number from the signed contract, nothing assumed, and
all of it shown back on the contract page.

Staged advance instalments are recorded by reference, amount and date.
Recovery comes only from instalments due by the claim period end.
Later instalments are shown as scheduled, and instalments are never
double-counted with the single advance setting.

The advance guarantee under GCC 53.1 is recorded by reference, bank,
amount, issue date and expiry date. The cover still required equals
the advance total minus the certified recovered cumulative. Any
shortfall, reducible excess, or expiry at a chosen as-of date is
named. Once the advance is fully repaid, the guarantee can be
released.

Names and references have stated length limits, and crossing one is
refused naming the field and the actual length, with nothing saved.
The 300-character limit covers contract names, the contract's owner,
consultant, engineer, project, contractor and contact fields, a
claim's prepared-by and consultant names, subcontractor codes and
names, payment references, variation-order numbers, approval
references, and item codes and units. The 50,000-character limit
covers descriptions, variation-order titles, sheet notes, deduction
and price-adjustment reasons, delay-days and quantity-correction
reasons, return reasons, final-checklist evidence references, and
variation-order withdrawal reasons. In a file, the refusal also names
the row number, and all such errors are reported at once.

A name that differs from an existing one only in letter case, space
spelling, or invisible format characters is the same visible name.
Creating or renaming a contract onto it is refused naming the existing
contract. The same identity rule covers variation-order numbers, item
codes, consultant deduction reasons, and subcontractor payment and
deduction references, so the same document is never recorded twice
and nothing is deducted or paid twice. A payment allocating to
another contract's claim names that other contract, and a payment
allocation field naming a claim that does not exist is refused by
name.

## BOQ import in detail

The BOQ file's columns are `item_code`, `description_ar`,
`description_en`, `unit`, `boq_quantity` and the rate. An item code or
unit over 300 characters, or a description over 50,000, is refused
naming the row and the actual length, and nothing from that row is
imported.

The contract page names the difference between the BOQ total and the
original contract amount, with its percentage denominator, or states
the exact match. Before import the difference is not computed, and
neither figure is changed for you.

Import shows a preview first and reports all errors at once with row
numbers. A dirty file imports 0. A real tender file's title rows,
section rows, total row and repeated header are named decisions you
confirm, and its stated total must equal the sum of quantity times
rate. A column the importer does not know is likewise a named decision
in the preview, never dropped silently with its values. Two columns
claiming the same field, such as `code` twice or `qty` beside
`quantity`, are refused naming both, because either value could be the
one that counts.

The same rule covers the screen forms themselves. Every field is
single-valued, so a form field sent more than once with different
values — a quantity, a payment amount, a final flag — is refused
naming the field and its conflicting values, and nothing is saved. A
repeat with the identical value is unambiguous. A page address is
treated the same way: a query parameter sent more than once with
different values, such as `as_of` naming two dates or `fy` two years,
is refused naming the parameter and both values, never quietly read
as the first. A record id in a page address beyond the range a record
id can carry is a named not-found, 404, on every page and action,
never a server error, and nothing is saved.

Once a claim stands submitted or certified, a further BOQ file is
refused by name with 0 imported. New items are new scope, and scope
enters the money only through an approved variation order with its
number, approval date and reference, never through a re-import with
none of those.

The contract page shows its BOQ items one named page at a time, 200
items with "showing items X–Y of Z" and previous and next links, so a
BOQ of tens of thousands of lines stays a usable page and every item,
with its delete form, remains reachable from the screen. Totals always
cover every item, not just the page shown.

A typed number means what it says. Proper thousands grouping such as
`1,250` and `1,250,000.75`, a decimal comma such as `1,25`, and
Arabic-Indic digits with their thousands separator all read as
written, on file and screen alike. Malformed grouping such as
`1,2,3`, exponent form such as `3e5`, and underscores such as `3_000`
are refused naming the field and the typed text, because silently
reinterpreting them would store a value different from the one on
screen.

## Measurement in detail

Each item takes a current or a cumulative quantity, and the program
works out the other. A measurement file can be checked from the
contract page before any claim exists: all errors are reported at
once, 0 is imported, and nothing is recorded. A quantity over the BOQ
is flagged, never capped.

Importing applies quantities, sheets and the file record in one
transaction. A failure or a kill mid-import leaves none of it, so the
same file can be imported again without doubling sheets. A corrected
measurement file replaces the quantity and the imported or carried
sheets of every item it names, so the sheet evidence totals the
corrected quantity instead of adding the wrong file's sheets to it.
Sheets entered by hand on the draft stay.

A measurement sheet count must be a whole number of pieces up to
1,000,000. A sheet with empty location and empty dimensions is refused
by name as no evidence. A claim quantity field naming an item that is
not on the contract or subcontract is refused by name instead of
vanishing.

A noncanonical spelling of a numbered field is refused naming the
field and value, because only the canonical field is read and the
typed figure would otherwise vanish unnamed. This covers spellings
such as `current_01`, `cum_01`, `alloc_01`, `qty_01`, `sheet_01`,
`line_qty_01` and `line_rate_01`, Arabic-Indic digits in the id,
a numeric character that is not a digit, and a field with no id at
all. A blank such field entered nothing and stays harmless.

## Variation orders in detail

Only approved variation orders enter the money. The imported BOQ total
is the total as imported and never changes when a variation order
changes an item's quantity or rate. That change lives in the revised
contract value, where a forward rate change keeps the quantity
certified before it at the old rate and prices only the rest at the
new rate. Upgrading an older file repairs that value from the
certified record, using all quantity certified before the change and
never claimed figures. When the certified record is not enough to know
it, the stored value stays and the contract page warns naming the
variation order instead of guessing.

A variation order whose value, or the revised contract sum it
produces, exceeds 10 times the original contract amount needs the
explicit `confirm_sanity` decision before it enters the money.
Recording it approved, approving a draft, amending an approved order
and importing an approved order file all refuse by name without it,
so one unchecked order cannot inflate the revised value past the claim
gross sanity guard. A draft order needs no confirmation until
approval.

A variation-order line naming an existing item at a different rate
reprices the item's whole quantity, not only the delta. Recording it
approved or approving a draft therefore needs the named
`vo_resolution` decision: additional quantity at the BOQ rate, or an
approved rate change for the whole item. Without that decision the
action refuses by name, and the variation-order file import asks the
same decision.

Once a submitted or certified claim stands on a variation order's
lines — cumulative quantity on an item the order introduced, on an
item it repriced, or beyond the quantity before the order — amending
that order's quantity or rate is refused by name, like withdrawing it,
because the claim's cumulative gross is frozen and the difference
would never be clawed back. The correction is a new variation order.
Title and approval corrections with unchanged figures, and amends
while only draft claims exist, stay possible. A variation order that
was never applied never entered the money, so it stays withdrawable
even after other claims certify. Superseding a certified claim that
already has a corrected version refuses by name, pointing at that
version instead of failing.

## The claim, its print and its files

The calculation shows previous certified, current and cumulative for
each item, then retention, advance recovery, delay damages and the net
payable. The printable claim and the labelled CSV export carry the
settings, the statements, the variation-order summary, the deductions
and the sheet notes. The claimed version stays retrievable after
certification, and certified figures are frozen.

Printing any screen outputs records and totals only. Entry, import,
correction and cancel or restore forms never print and stay on
screen, and navigation and export links do not print either. A record
card or table row never splits across two printed pages, so a record
found in a long register stays whole. A table's header row repeats on
every printed page, so a long table never becomes figures with no
named column. Every header cell names its scope, column headers for
their column and row labels for their row, so a screen reader reads
the table correctly. Total cells are marked bold on a shaded ground.
The print carries its print date, and that line never shows on screen.

The print line and the title that becomes the PDF file name name the
screen in English and the contract as entered, so two contracts'
sheets never mix. The PDF file name carries the print date and no
character forbidden in file names, so a reprint after a correction on
another day never overwrites the earlier sheet. A CSV exported from
the five screens names the screen, the contract number and the export
day, so another contract's export, or a re-export after a correction
on another day, never lands on the earlier file.

All five CSV files start with the UTF-8 byte order mark, so Excel on
Windows reads the Arabic as entered instead of mangling it. A UTF-8
file Excel saved with that same mark imports back when you choose
UTF-8. When the browser sends a file's full path, only the file name
is kept, so refusals and the import record never carry the user's
folder path. Choosing Windows-1256 for a file that starts with the
UTF-8 mark is refused by name, telling you to choose UTF-8 with 0
imported, instead of the mark gluing itself to the first column. A
UTF-16 file Excel saved as Unicode Text is refused by name whichever
encoding was chosen, telling you to save it as CSV UTF-8 or
Windows-1256 with 0 imported, and a genuine Windows-1256 file still
imports its Arabic intact. A UTF-16 file without the mark is refused
the same way. An Excel workbook itself, `.xlsx` or `.xls`, picked in a
CSV import is refused by name whichever encoding was chosen, telling
you to save the sheet as CSV. A PDF document picked in a CSV import is
refused by name, telling you to export the sheet as CSV with 0
imported. An image, JPEG or PNG, picked in a CSV import is refused by
name, telling you to type or export the rows as CSV with 0 imported,
instead of being called UTF-16.

An Excel file starting with a `sep=;` directive line and a semicolon
delimiter imports as Excel wrote it. A directive naming a separator
its header does not use is refused by name with 0 imported, and
CR-only line endings read correctly. Excel-on-Windows DD/MM/YYYY
dates read in the site-diary import as in materials and the register,
are stored as ISO, and an impossible date is refused by name. A row
with more fields than the header in any of the five imports is refused
by line with 0 imported, instead of the extra field being silently
dropped. Trailing empty fields in an Excel file, from formatted cells
beyond the data, are padding and import normally in the five imports,
while a value sitting in a column with no header is refused by name
with 0 imported instead of being dropped silently. An error names the
physical line in the file, so a description cell spanning two lines, a
blank line, or a `sep=` directive line never shifts the bad row's
number. Formatted empty rows below the data in an Excel file,
delimiters only, are padding and import normally in the five imports,
and a row with one value and the rest empty is refused by its true
line with 0 imported.

A CSV exported from materials, the site diary or the register imports
back unchanged into a fresh contract. Cancelled stays cancelled and
out of the totals, the register decision and its date survive, and an
unknown extra column or a bad status is refused by line with 0
imported.

## Screens in detail

On a narrow phone screen, pages lay out at device width. Wide tables
scroll sideways instead of squeezing, inputs take the full width, and
forms and totals stay as they are. At large browser text, entry
fields match the page text size and long references wrap inside their
cell instead of widening the page. At 200% zoom, wide tables scroll
sideways instead of squeezing, figures never split mid-number, the
header row stays visible while scrolling, and the first column, the
reference or name, stays pinned while scrolling sideways so a figure
is never read against the wrong row. Print lays the table out on the
page with nothing clipped.

Screens work by keyboard. Focus is visibly outlined and every field is
associated with its label. The first Tab after a submit offers a skip
to the main content, whose target is named by the screen title and
visibly outlined when focused, and errors are announced as an alert.
Numeric fields on the five screens open a numeric keyboard on a phone,
and their reference and code fields are never auto-capitalised or
auto-corrected, so a reference stays exactly as on paper. Their CSV
import file pickers offer CSV files only. Their numeric, date and
reference or code fields read left to right, so a reference or date
stays as on paper, while free text keeps the page direction.

Each of the agreed five screens has a navigation landmark named for
that screen. It holds the back-to-contract link and links to the other
four screens in their agreed order, with the CSV export link last on
materials, site diary, RFI and cost to complete, before search and
before any cancel form, so Tab order is one order on all five. The
purchase match statement is per order and stays in its order block.
The screen you are on is named in place, marked `aria-current` and
bold, and is not a link, so Tab never stops on a link that reloads the
same screen and drops an as-of date or search you entered. A screen
reader can jump to the landmark just as it jumps to the main content,
say where you are, and move between the five without returning to the
contract page each time.

Closing the tab or leaving the page with entry not yet submitted warns
first. An untouched or submitted form closes without a warning, and
the search form never warns. A refused entry returns what you typed to
the same screen, so you fix the named field and send again without
retyping. An uploaded file is chosen again, by name, and resending an
import confirmation that already applied is named as such with no
send-again form. A form left open while the program was closed and
reopened is refused by name and hands your entry back to send again
from the same screen. A field sent more than once with different
values is refused by name with your entry handed back and the
conflicting values as a choice with none preselected, while a send
from another site is refused with nothing handed back.

## Deductions, withholding and returns

A consultant deduction carries a written reason, and from
certification on, previous means the certified figure.

A withholding line records the assessed amount entered, the obligation
kind chosen — GCC 44.7, 44.8 or 44.9, or a named other — a written
reason and a release condition. It is held from that certificate,
tracked as held, and released once by a named act in a later claim.

A returned claim keeps its submitted version preserved, with the
written return reason recorded. A return reason over 50,000 characters
is refused naming the actual length and nothing changes. The reworked
version is resubmitted and certified. Submission and certificate
dates are recorded by you, payment due counts from the certificate
date, and the engineer and consultant names are shown on the claim
form and frozen on that claim at submission.

## Reports and the final claim

The quarterly and annual report lists its certified claims, and every
total is the sum of the certified claims listed under it, grouped by
each contract's recorded fiscal-year start month. Currencies stand
side by side and are never added. A garbage `as_of` date on the
portfolio or workload page is refused naming the field.

The final claim records the completion certificate date and derives
delay days from it. Correcting the derived days needs a written
reason. The final claim settles retention, the advance and damages.
Delay days over 36,500, which is 100 years, are refused naming the
bound.

The early completion bonus under GCC 52.1 is an explicit contract
setting, never copied from damages. Blank means not recorded and
blocks an early final claim by name. Paid acceleration days are
entered explicitly, 0 if none, and deducted from early calendar days.
The bonus is a cumulative target separate from gross and is never paid
twice. A delay-days reason or a quantity-correction reason over 50,000
characters is refused naming the actual length, on creating or editing
a draft alike, and nothing is saved. An edit that leaves a stored
reason alone does not re-judge it.

## Sources

- World Bank Standard Procurement Document, Small Works:
  <https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>

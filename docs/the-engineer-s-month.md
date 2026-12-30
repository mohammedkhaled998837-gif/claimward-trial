# The engineer's month

   <https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>
   (Contract setup once, including the defects liability period in
   exact PCC days for GCC 38.1 — the PCC template states it as a
   number of days, and the period end is the completion certificate
   date plus those days; a contract recorded earlier in whole months
   keeps that recorded value, never converted by the program, and can
   be corrected to the PCC day count on the settings screen. Exactly
   one of days/months: both or neither is refused by name. Payment
   due days and the re-rating rule with both thresholds likewise;
   every number from the signed contract, nothing assumed, all shown
   back.)
   (Staged advance instalments recorded by reference/amount/date;
   recovery only from instalments due by the claim period end, later
   ones shown scheduled, never double-counted with the single
   advance setting.)
   (The advance guarantee GCC 53.1 is recorded by
   reference/bank/amount/issue/expiry; required still to cover =
   advance total − certified recovered cumulative, with any
   shortfall, reducible excess or expiry at a chosen as-of date
   named; fully repaid means the guarantee can be released.)
   (`item_code, description_ar, description_en, unit, boq_quantity,
(An item code or unit over 300
   characters, or a description over 50,000, is refused naming the
   row and the actual length, and nothing from that row is
(The contract page names the BOQ-total vs
   original-contract-amount difference with its percentage denominator,
   or the exact match; before import the difference is not computed,
   and neither figure is changed for you.) (BOQ import with preview; all
   errors at once with row numbers; a dirty file imports 0.  A real
   tender file's title rows, section rows, total row and repeated
   header are named decisions you confirm, and its stated total must
   equal the sum of quantity × rate.  A column the importer does not
   know is likewise a named decision in the preview, never dropped
   silently with its values; two columns claiming the same field
   (`code` twice, or `qty` beside `quantity`) are refused naming
   both, because either value could be the one that counts.  The
   same rule covers the screen forms themselves: every field is
   single-valued, so a form field sent more than once with
   different values — a quantity, a payment amount, a final flag —
   is refused naming the field and its conflicting values, and
   nothing is saved, because either value could be the one that
   counts; a repeat with the identical value is unambiguous.  The
   same holds for a page address: a query parameter sent more than
   once with different values (`as_of` naming two dates, `fy` two
   years) is refused naming the parameter and both values, never
   quietly read as the first, because the numbers shown would be
   for a date or year the address itself also contradicts.  A
   record id in a page address beyond the range a record id can
   carry is likewise a named not-found (404) on every page and
   action, never a server error, and nothing is saved.  Once a claim
   stands submitted or certified, a further BOQ file is refused by
   name with 0 imported: new items are new scope, and scope enters
   the money only through an approved variation order with its
   number, approval date and reference — never through a re-import
   with none of those.  The contract page shows its BOQ items one
   named page at a time (200 items, "showing items X–Y of Z"),
   with previous/next links, so a BOQ of tens of thousands of
   lines stays a usable page and every item — and its delete
   form — remains reachable from the screen; totals always cover
   every item, not just the page shown.  A typed number likewise means what it says:
   proper thousands grouping (`1,250`, `1,250,000.75`), a decimal
   comma (`1,25`) and Arabic-Indic digits with their thousands and
   screen alike, while malformed grouping
   (`1,2,3`), exponent form (`3e5`) and underscores (`3_000`) are
   refused naming the field and the typed text, because silently
   reinterpreting them would store a value different from the one
   on screen.)
   current or cumulative; a measurement file can be checked from the
   contract page before any claim exists — all errors at once, 0
   imported, nothing recorded; over-BOQ flagged, never capped.
   Importing applies quantities, sheets and the file record in one
   transaction — a failure or kill mid-import leaves none of it, so the
   same file can be imported again without doubling sheets. A corrected
   measurement file replaces the quantity and the imported or carried
   sheets of every item it names, so the sheet evidence totals the
   corrected quantity instead of adding the wrong file's sheets to it;
   sheets entered by hand on the draft stay.)
   (Only approved variation orders enter the money. The imported BOQ
   total is the total as imported and never changes when a variation
   order changes an item's quantity or rate — that change lives in
   the revised contract value, where a forward rate change keeps the
   quantity certified before it at the old rate and prices only the
   rest at the new rate; upgrading an older file repairs that value
   from the certified record (all quantity certified before the
   change, claimed figures never), and when the certified record is
   not enough to know it, the stored value stays and the contract
   page warns naming the VO instead of guessing. A VO whose value,
   or the revised contract sum it produces, exceeds 10x the original
   contract amount needs explicit confirm_sanity before it enters
   the money — recording it approved, approving a draft, amending an
   approved VO and importing an approved VO file all refuse by name
   without it, so one unchecked VO cannot inflate the revised value
   past the claim gross sanity guard; a draft VO needs no confirm
   until approval. A VO line naming an existing item at a different
   rate reprices the item's whole quantity, not only the delta, so
   recording it approved or approving a draft needs the named
   vo_resolution decision — additional quantity at the BOQ rate, or
   an approved rate change for the whole item — and refuses by name
   without it; the VO file import asks the same decision. A
   measurement sheet count must be a whole number
   of pieces up to 1,000,000, and a sheet with empty location and
   empty dimensions is refused by name as no evidence. A VO number or
   item code differing only in letter case, space spelling or
   invisible format characters is the same VO/item — recording
   it again is refused by name, and a VO line lands on the existing item instead of
   splitting it. Once a submitted or certified claim stands on a VO's
   lines — cumulative quantity on an item the VO introduced, on an
   item it repriced, or beyond the quantity before the VO — amending
   that VO's quantity or rate is refused by name, like withdrawing
   it, because the claim's cumulative gross is frozen and the
   difference would never be clawed back; the correction is a new
   variation order. Title/approval corrections with unchanged
   figures, and amends while only draft claims exist, stay possible. Contract names over 300 characters and VO titles /
   sheet notes over 50,000 are refused naming the actual length,
   recording or amending alike; a VO number, approval reference or
   line item code/unit over 300 characters, or a line description
   over 50,000, is likewise refused naming the field and actual
   length, all at once — in a VO file with its row number — on
   recording, approving or amending, and nothing is recorded or
   changed; a VO withdrawal reason over 50,000
   characters is likewise refused naming the actual length, and
   nothing is withdrawn. The
   same 300-character name limit covers the contract's owner,
   consultant, engineer, project, contractor and contact fields, a
   claim's prepared_by/consultant_name, subcontractor code/names and
   payment references — over it, refused naming the field and the
   actual length, nothing saved; a payment allocating to another
   contract's claim names that other contract. A
   contract name differing from an existing one only in case,
   space spelling or invisible format characters is the same
   visible name — creating or renaming onto it is refused naming the existing contract. A claim
   quantity field naming an item that is not on the contract (or
   subcontract) is refused by name instead of vanishing, deduction
   and price-adjustment reasons over 50,000 characters are refused
   naming the actual length, and delay days over 36,500
   (100 years) are refused naming the bound. The same identity rule
   covers a consultant deduction's written reason and a
   subcontractor payment/deduction reference: differing only in
   case, space spelling or invisible format characters is the
   same document and recording it again is refused instead of
   deducting or paying twice. A final-checklist evidence reference over 50,000
   characters is refused naming the actual length, a payment
   allocation field naming a claim that does not exist is refused
   by name, and a garbage as_of date on portfolio/workload is
   refused naming the field. A noncanonical spelling of a numbered
   quantity, allocation, subcontractor or variation-line field
   (current_01, cum_01, alloc_01, qty_01, sheet_01, line_qty_01,
   line_rate_01, Arabic-Indic digits as in current_١, or a numeric
   character that is not a digit, as in current_一, cum_Ⅻ or
   alloc_½, or no id at all, as in current_) is refused naming
   the field and value, because only
   the canonical field is read and the typed figure would otherwise
   vanish unnamed; a blank such field entered nothing and stays
   harmless. Superseding
   a certified claim that already has a corrected version refuses
   by name pointing at that version instead of failing. A variation
   order that was never applied never entered the money, so it
   stays withdrawable even after other claims certify.)
(Previous certified / current / cumulative, retention,
   advance recovery, damages, net payable.)
   (Printable claim + labelled CSV export with settings, statements,
   VO summary, deductions and sheet notes; the claimed version stays
   retrievable after certification; certified figures frozen.)
   (Printing any screen outputs records and totals only: entry,
   import, correction and cancel/restore forms never print, and
   stay on screen. Navigation and export links do not print
   either, and a record card or table row never splits across
   two printed pages, so a record found in a long register
(A table's header row repeats on every printed
   page, so a long table never becomes figures with no named column
   سطره. (Every header cell names its scope, column headers for
   their column and row labels for their row, so a screen reader
   (Total cells are marked bold on a shaded ground, so a total
   carries its print date; that line never shows on screen.)
(The print line and the title that becomes the
   PDF file name name the screen in Arabic and English and the
   contract as entered, so two contracts' sheets never mix.)
(The PDF file name carries the print date and
   no character forbidden in file names, so a reprint after a
   correction on another day never overwrites the earlier sheet.)
   exported from the five screens names the screen, the contract
   number and the export day, so another contract's export, or a
   re-export after a correction on another day, never lands on
(All five CSV files start with the
   UTF-8 byte order mark, so Excel on Windows reads the Arabic
   as entered instead of mangling it, and a UTF-8 file Excel
   saved with that same mark imports back when you choose
   browser sends its full path keeps only the file name, so
   refusals and the import record never carry the user's
   Windows-1256 for a file that starts with the UTF-8 mark is
   refused by name, telling you to choose UTF-8 with 0 imported,
   instead of the mark gluing itself to the first column and
   حاجة. (A UTF-16 file Excel saved as Unicode Text is refused
   by name whichever encoding was chosen, telling you to save
   the mark chosen as Windows-1256 by mistake is refused by
   name, telling you to choose UTF-8 with 0 imported, instead
   of the Arabic names landing garbled in silence, and a
   genuine Windows-1256 file still imports its Arabic intact.)
(A UTF-16 file without the mark
   is refused by name whichever encoding was chosen, telling
   you to save it as CSV UTF-8 or Windows-1256 with 0 imported,
(An Excel workbook itself (.xlsx or
   .xls) picked in a CSV import is refused by name whichever
   encoding was chosen, telling you to save the sheet as CSV
   UTF-16. (A PDF document picked in a CSV import is refused
   by name whichever encoding was chosen, telling you to
   export the sheet as CSV with 0 imported, instead of being
   image (JPEG or PNG) picked in a CSV import is refused by
   name whichever encoding was chosen, telling you to type or
   export the rows as CSV with 0 imported, instead of being
   called UTF-16.)
(An Excel file starting with a sep=;
   directive line and semicolon delimiter imports as Excel wrote
   it; a directive naming a separator its header does not use is
   refused by name with 0 imported, and CR-only line endings read
(Excel-on-Windows DD/MM/YYYY dates read
   in the site-diary import as in materials and the register and
   are stored as ISO, so the same day in either writing is one
   date twice and refused, and an impossible date is refused by
   than the header in any import of the five is refused by line
   with 0 imported, instead of the extra field being silently
   in an Excel file, from formatted cells beyond the data, is
   padding and imports normally in the five imports, and a value
   sitting in a column with no header is refused by name with
   0 imported instead of being dropped silently.)
   names the physical line in the file, so a description cell
   spanning two lines (Alt+Enter), a blank line or a sep=
   directive line never shifts the bad row's number.)
   (Formatted empty rows below the data in an Excel file,
   delimiters only, are padding and import normally in the five
   imports, and a row with one value and the rest empty is
   refused by its true line with 0 imported.)
   (A CSV exported from materials, the site diary or the register
   imports back unchanged into a fresh contract: cancelled stays
   cancelled and out of the totals, the register decision and its
   date survive, and an unknown extra column or a bad status is
   refused by line with 0 imported.)
   (On a narrow phone screen pages lay out at device width: wide
   tables scroll sideways instead of squeezing, inputs take the
   full width, and forms and totals stay as they are.)
   (Screens work by keyboard: focus is visibly outlined and every
   field is associated with its label. The first Tab after a submit
   offers a skip to the main content, whose target is named by the
   screen title and visibly outlined when focused, and errors are
   announced as an alert. Numeric fields on the five open a
   numeric keyboard on a phone, and their reference and code
   fields are never auto-capitalised or auto-corrected on a
   phone, so a reference stays exactly as on paper.
   Their CSV import file pickers offer CSV files only. Their
   numeric, date and reference/code fields read left to right on
   the Arabic page, so a reference or date stays as on paper,
   while free text keeps the page direction. Each of
   the agreed five screens also has
   a navigation landmark named for that screen, holding the
   back-to-contract link and links to the other four screens in
   their agreed order (and the CSV export link last on materials,
   site diary, RFI and cost to complete, before search and before
   any cancel form, so Tab order is one order on all five; the
   purchase match statement is per order and stays in its order
   block), with the screen you are on named in place,
   marked aria-current and bold, and not a link, so Tab never
   stops on a link that reloads the same screen and drops an
   as-of date or search you entered; a screen reader can jump to
   the landmark just as it jumps to the main content, say where
   you are, and move between the five without returning to the
   contract page each time. Closing the tab or leaving the page
   with entry not yet submitted warns first; an untouched or
   submitted form closes without a warning, and the search form
   (A refused entry returns what you typed in a
   form to the same screen, so you fix the named field and send
   again without retyping; an uploaded file is chosen again, by
   name, and resending an import confirmation that already applied
   is named as such with no send-again form. A form left open
   while the program was closed and reopened is refused by name
   and hands your entry back to send again from the same screen,
   and a field sent more than once with different values is
   refused by name with your entry handed back and the
   conflicting values as a choice with none preselected, while a
   send from another site is refused with nothing handed back.)
   (At large browser text, entry fields match the page text size
   and long references wrap inside their cell instead of widening
   (At 200% zoom wide tables scroll sideways instead of
   squeezing, figures never split mid-number, the header row
   stays visible while scrolling, the first column
   (reference/name) stays pinned while scrolling sideways so a
   figure is never read against the wrong row, and print lays
   the table out on the page with nothing clipped.)
   (Consultant deduction with written reason; previous = certified.)
   (Withholding line: assessed amount entered, obligation kind
   chosen — GCC 44.7/44.8/44.9 or a named other — written reason and
   release condition; held from that certificate, tracked as held,
   released once by a named act in a later claim.)
   written reason recorded — a return reason over 50,000 characters
   is refused naming the actual length, nothing changed — submitted
   version preserved, reworked version resubmitted and certified;
   submission and certificate
   dates are recorded by you and payment due counts from the
   certificate date; engineer and consultant names are shown on the
   claim form and frozen on that claim at submission.)
(Quarterly/annual report: every total is the
   sum of the certified claims listed under it, by each contract's
   recorded fiscal-year start month; currencies side by side, never
   added.)
   (Final claim records the completion certificate date, derives
   delay days from it — correction needs a written reason — and
   settles retention, advance, damages. Early completion bonus
   GCC 52.1 is an explicit contract setting, never copied from
   damages; blank means not recorded and blocks an early final
   claim by name. Paid acceleration days are entered explicitly
   (0 if none) and deducted from early calendar days; the bonus is
   a cumulative target separate from gross, never paid twice. A delay-days reason or a
   quantity-correction reason over 50,000 characters is refused
   naming the actual length, on creating or editing a draft alike,
   and nothing is saved; an edit that leaves a stored reason alone
   does not re-judge it.)

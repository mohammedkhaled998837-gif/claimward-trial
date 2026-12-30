# Claimward — Screen copy (UI copy)

These texts are the words the technical office engineer sees on screen, in
plain English, with the engineering term alongside where engineers actually
use it (BOQ, Retention, Variation Order…). Every message states:
**when it appears**, the **exact text**, and the **next step** for the user.
Text in braces `{like this}` is a value the program fills in from the
contract and claim data itself — not a fixed value in the text.

## Fixed rules for every message

- No message says "succeeded", "applied", or "imported" if nothing actually
  went in. If what went in is zero, the message says "zero" in so many words.
- Every import result always states three numbers: **how many rows were
  read, how many went in, how many were rejected** — and the error count on
  its own if it differs from the number of rejected rows.
- All errors appear at once, and every error carries its row number in the
  file as it appears in Excel (the header row is row 1).
- No value is pre-selected by the program: currency, percentages, rounding
  rule, and encoding are all blank until the user chooses them.
- A required blank field is an error with its row number, and the program
  never fills it with a value of its own — not zero, not today's date, and
  not the value from the row above it.
- Every cancellation or correction confirmation states: **old ← new**, the
  **money difference** as an amount with its currency, and **which claims
  will be affected**, before the user confirms. And cancelling the
  correction itself changes nothing.
- The claim's state is written on every screen and printed on every
  document: **Claimed**, **Certified**, or **Draft** — no figures without
  a state.

## Fixed field names and headings

| Screen label |
|---|
| BOQ — Bill of Quantities |
| Item code |
| Description |
| Unit |
| BOQ quantity |
| Rate |
| Measurement sheet(s) |
| Previous (certified) quantity |
| Current quantity |
| Cumulative quantity |
| Variation Order (VO) |
| Retention |
| Advance payment |
| Advance recovery |
| Delay damages (Liquidated damages) |
| Claimed |
| Certified |
| Consultant's deduction |
| Net amount payable |
| Final claim |
| Audit trail |

---

## 1. Contract setup — nothing is pre-selected by the program

### 1.1 First contract setup screen

**When it appears:** as soon as the user opens "New contract", before typing
anything. Every field is blank, and no option is marked.

> **New contract — Contract settings**
>
> Enter the contract settings exactly as they are written in the signed
> contract. The program will not choose any value for you: the currency,
> the percentages, and the rounding rule all come from your contract.
>
> Contract name: [ ]
> Project: [ ]
> Employer: [ ]
> Consultant: [ ]
> Contractor: [ ]
>
> Rule set: ( ) World Bank SPD Small Works
> ( ) FAR construction clauses ( ) Other: [write its name]
>
> Currency: [write the currency name and code, for example: Egyptian pound EGP]
>
> Retention: [ ] % — and when is it released? [ ]
>
> Advance payment: [ ] % of the original contract price,
> or an amount of [ ] — and how is it recovered? [ ]
>
> Delay damages: [ ] for each day of delay,
> capped at [ ] — and the contractual completion date: [ ]
>
> Rounding rule: choose one:
> ( ) Every line is rounded to the nearest piastre/cent, half up,
>     and the claim total is the sum of the rounded lines.
> ( ) Only the totals are rounded, and the lines keep their full figures.
> ( ) Another rule written in the contract: [write it in its own words]
>
> [Save contract] [Cancel]

**Next step:** the user fills in every field from the signed contract and
presses "Save contract". If a field is left blank, message 1.2 appears and
no contract is saved.

### 1.2 Incomplete settings — everything missing at once

**When it appears:** when "Save contract" is pressed and some settings have
not been chosen yet, or when a claim is attempted on a contract with a
missing setting.

> **Some settings have not been chosen yet, and the contract was not saved.**
>
> - Currency: not entered.
> - Retention percentage: not entered.
> - Advance recovery method: not entered.
> - Rounding rule: none chosen.
>
> The program will not put values of its own in place of what is missing.
> Enter every setting as it is in the signed contract, then save.
>
> [Back to complete the settings]

**Next step:** back to the setup screen, with the missing fields marked.
No claim is built on a contract with a missing setting.

### 1.3 Contract saved confirmation — the settings as entered

**When it appears:** after a contract with complete settings is saved.

> **Contract "{contract_name}" was saved with these settings:**
>
> - Rule set: {rule_set}
> - Currency: {currency}
> - Retention: {retention_percent}%, release: {retention_release_terms}
> - Advance payment: {advance_terms}, recovery: {advance_recovery_terms}
> - Delay damages: {damages_rate} {currency} per day,
>   capped at {damages_cap}, contractual completion date {completion_date}
> - Rounding rule: {rounding_rule_in_words}
>
> These settings will be printed on every claim, and they are what will
> calculate the money. If you got any of them wrong, you can correct it
> from this screen at any time.
>
> [Import the BOQ] [Edit settings]

**Next step:** import the BOQ (section 2) or review the settings.

---

## 2. Importing the BOQ and measurements — the result is always in numbers

### 2.1 Choosing the file and the encoding

**When it appears:** as soon as "Import BOQ" or "Import measurements" is
chosen. The encoding choice is blank; no option is marked by the program
beforehand.

> **Import {document_kind} from a file**
>
> File: [choose an Excel (.xlsx) or CSV file]
>
> In what encoding is this file saved?
> ( ) UTF-8 — files from modern programs, or CSV UTF-8 from Excel.
> ( ) Windows-1256 — an Arabic CSV file saved from Excel on Windows
>     with the ordinary save (CSV, not CSV UTF-8).
>
> Choose the right encoding before importing. If you choose wrong, the
> program will reject the file and tell you why, and will not bring in
> incomplete names or lost characters.
>
> [Preview file] [Cancel]

**Next step:** "Preview file" shows the rows as they were read before
anything is saved. If no encoding was chosen, the message is: "Choose the
file encoding first: UTF-8 or Windows-1256? The program will not guess."

### 2.2 Preview before saving — delimiter and encoding shown

**When it appears:** after the file is read and before any row is saved.

> **Preview of "{file_name}" — nothing has been saved yet**
>
> The encoding you chose: {encoding}. The column delimiter we found in
> the file: {delimiter_name} "{delimiter}". {rows_read} data rows were read.
>
> [Table of the rows exactly as they will go in: code, description in
> Arabic and English, unit, quantity, rate]
>
> Check the Arabic text and the numbers with your own eyes. If a character
> is missing or a name has changed, go back and change the encoding
> before saving.
>
> [Save import] [Back — save nothing]

**Next step:** saving happens only after "Save import" is pressed. Going
back changes no existing data.

### 2.3 Clean import — everything went in

**When it appears:** a sound file was actually saved.

> **{items_imported} items went in from "{file_name}".**
>
> {rows_read} rows read, {items_imported} went in, {rows_rejected} rejected.
> BOQ total (original contract price): {boq_total} {currency}.
>
> Compare this total with the contract price written on paper before you
> continue. If the two figures are not the same, review the file — or
> cancel this import from this screen and go back to how you were.
>
> [Show BOQ items] [Cancel this import]

**Next step:** compare the total with the contract, then start the first
claim. "Cancel this import" removes this whole batch at once (message 11.2).

### 2.4 File with errors — all errors at once, and zero went in

**When it appears:** any file with at least one error. The import is all or
nothing: a sound row among the errors does not go in on its own.

> **Nothing went in from "{file_name}": zero items were imported.**
>
> {rows_read} rows read, 0 went in, {rows_rejected} rejected,
> and there are {error_count} errors:
>
> - Row {line}: {error_in_plain_words}
> - Row {line}: {error_in_plain_words}
> - …
>
> Fix all of these errors in the file at once and upload it again.
> The BOQ that was there before has not changed.
>
> [Upload the fixed file] [Back]

**Next step:** fix the file outside the program and upload it again. There
is no silent partial import, and the word "succeeded" does not appear in
this message.

### 2.5 File entirely wrong — zero in so many words

**When it appears:** every row of the file has errors; there is not one
sound row.

> **Every row of "{file_name}" has errors, so nothing went in from it:
> zero items were imported, and the file was not applied.**
>
> {rows_read} rows read, 0 went in, {rows_read} rejected,
> and there are {error_count} errors:
>
> - Row {line}: {error_in_plain_words}
> - …
>
> This is not a successful import in any sense. Fix the file and upload
> it again, or go back without changing anything.
>
> [Upload the fixed file] [Back]

**Next step:** the same as 2.4. The message does not say "applied" or
"done" about a file that brought nothing in.

### 2.6 The same file again — duplicate rejected, figures not doubled

**When it appears:** uploading a file already imported with the same
content (even if the file name differs), or a file/claim with a number
already used.

> **This file was imported before, so it will not be imported again.**
>
> "{file_name}" is the same content as the file that went in on
> {first_import_date} under the name "{first_file_name}"
> ({items_imported} items, total {boq_total} {currency}). If it went in
> again, the items and amounts would double and the client would be
> charged twice — so the import was rejected, and no figure has changed.
>
> If you mean to replace the BOQ with a fixed file, choose "Replace the
> BOQ" and you will see the difference row by row before confirming. And
> if you mean to cancel the first import altogether, cancel it first and
> then upload the file.
>
> [Replace the BOQ with a fixed file] [Cancel the first import] [Back]

**Next step:** choose replacement (seeing what was added, removed, and
changed before confirming), or cancel the first import, or go back. The
same wording with a claim number: "Claim number {claim_no} already exists
for period {period}, so another claim will not be made with the same
number or for the same period. No amount was calculated twice."

### 2.7 Wrong encoding — a clear rejection, and no character lost

**When it appears:** UTF-8 was chosen and the file is Windows-1256, or the
reverse, and the strict read stopped.

> **We could not read "{file_name}" in {chosen_encoding} encoding,
> so the file was rejected and zero items went in.**
>
> Reading stopped at row {line}. This usually happens when an Arabic CSV
> file saved from Excel on Windows with the ordinary save (Windows-1256)
> is opened as UTF-8. The program did not delete the Arabic names or
> replace their characters with symbols — it rejected the whole file
> rather than bring it in incomplete.
>
> Go back and choose the other encoding, and check the Arabic text in
> the preview before saving.
>
> [Back and choose another encoding]

**Next step:** change the encoding choice and preview again. There is no
way to bring in a wrongly read file.

### 2.8 Column delimiter — read correctly or said to be wrong

**When it appears (a):** the file is separated by semicolons `;` and the
program found them.

> **We found the column delimiter in "{file_name}" is a semicolon ";",
> not a comma ",".**
>
> This happens in Excel when the comma is used as the decimal mark. If
> you confirm, we will read the file with the semicolon as it is, and you
> will see the rows in the preview before any saving. Nothing has gone
> in yet.
>
> [Yes, read with the semicolon ";"] [No, back]

**When it appears (b):** the delimiter is unknown or does not match what
was expected.

> **The column delimiter in "{file_name}" is wrong or unknown, so the
> file was rejected and zero items went in.**
>
> We expected columns separated by a comma "," or a semicolon ";", and
> the first row comes out as one long column. Save the file from Excel
> as CSV and upload it again, or choose the delimiter yourself:
> [Comma ","] [Semicolon ";"]

**Next step:** in (a) confirm and see the preview; in (b) choose the
delimiter yourself or fix the file. There is no incomprehensible error
message, and no giant single column goes in as an item.

### 2.9 Required blank field — an error with its row number

**When it appears:** any required field is blank in any row. This is the
wording of the error line itself inside the error list of 2.4/2.5, and
each field has its own wording:

> - Row {line}: the "Rate" field is blank for item {item_code}. A blank
>   rate is not zero, and the program will not put in a figure of its
>   own. Write the rate in the file, or write 0.00 explicitly if the item
>   truly has no rate (and we will ask you to confirm it).
> - Row {line}: the "Unit" field is blank for item {item_code}. Write the
>   unit in the file (m3, m2, t…) — the program will not guess it.
> - Row {line}: the "Item code" field is blank. Every item must have a
>   code, and the program will not copy the code from the row above it.
> - Row {line}: the "BOQ quantity" field is blank for item {item_code}.
>   A blank quantity is not zero.
> - Row {line}: the "Description" field is blank for item {item_code}
>   in both Arabic and English. Write the description in the file.
> - Row {line}: the "Claim number" field is blank in the measurement
>   file. The program will not guess the next number.
> - Row {line}: the "Current quantity" field is blank for item
>   {item_code}. A blank quantity is not zero — write 0 explicitly if
>   there was no work this month.
> - Row {line}: the "Measurement date" field is blank for item
>   {item_code}. The program will not put today's date in its place.
> - Row {line}: every field in the row is blank. This is a broken record,
>   not a blank row, so all the required-field errors were counted on
>   this row.

**Next step:** fill in the fields in the file and upload it again. A
completely blank row (with no delimiters at all) is something else: it is
skipped, and the preview says "We skipped blank rows numbered
{blank_lines}" — the skipping is announced, not silent, and the row
numbers after it do not shift.

### 2.10 Explicit 0.00 rate — confirmation before acceptance

**When it appears:** an item whose rate is written 0.00 in the file (not a
blank field).

> **Item {item_code} "{description}" has its rate written as 0.00 in the file.**
>
> This is not a blank field; it is a zero rate written explicitly. It
> means the item will not be paid an amount on its own — as if it were
> carried on other rates — and that may be intended, or it may be a
> temporary figure you forgot to price.
>
> If you confirm, the item will go in with a rate of 0.00 and its amount
> will be 0.00 {currency} in every claim until a Variation Order changes
> its rate. Nothing from this file has gone in yet.
>
> [Yes, the zero rate is intended — continue the import] [No, I will review the file]

**Next step:** confirming continues the import with the item shown at an
amount of 0.00; refusing sends the user back to fix the file. The program
does not put in a rate of its own and does not reject 0.00 as a blank field.

### 2.11 Common number and date errors — the wording of each error

**When it appears:** inside the import error list, each error with its row
and its reason:

> - Row {line}: item code {item_code} is duplicated (it first appeared
>   in row {first_line}). Every item has one code.
> - Row {line}: the BOQ quantity is negative ({value}) for item
>   {item_code}. The quantity must be positive.
> - Row {line}: the BOQ quantity is zero for item {item_code}. An item
>   in the BOQ must have a quantity greater than zero.
> - Row {line}: the rate is negative ({value}) for item {item_code}.
> - Row {line}: the rate is written as text "{value}", not a number,
>   for item {item_code}.
> - Row {line}: the number "{value}" contains a thousands separator.
>   Write the number without thousands separators (for example: 36750.25,
>   not 36,750.25) — the program will not guess whether this comma is a
>   thousands separator or a decimal mark.
> - Row {line}: the number "{value}" is written in Eastern Arabic
>   numerals (١٢٣). Write it in Western numerals (123) in the file — the
>   program will not read it as zero and will not convert it behind your back.
> - Row {line}: the date "{value}" is not understood. Accepted dates:
>   2027-01-31 or 31/01/2027 (day first). The program will not guess a
>   date and will not swap the day and the month.
> - Row {line}: the field count is {found} and {expected} was expected.
>   Check the delimiters of this row in the file.
> - Row {line}: item code {item_code} is not in the BOQ or in an approved
>   Variation Order, so this measurement will not be calculated against
>   an unknown item.
> - Row {line}: the cumulative quantity ({cumulative}) is less than the
>   current quantity ({current}) for item {item_code}. The cumulative
>   must be equal to the current or greater than it.

**Next step:** fix all the errors at once and upload the file again.

### 2.12 Title rows above the header row

**When it appears:** the first row of the file is a project title, not the
expected header row.

> **The first row of "{file_name}" is not the header row we expected.**
>
> We found the header row (item_code, description_ar, …) in row
> {header_line}, and the rows before it look like titles. The program
> will not guess: if you confirm that the header row is row
> {header_line} and that the rows before it are titles to be ignored, we
> will continue the preview from there. Nothing has gone in yet, and the
> error row numbers will keep their real numbers in the file.
>
> [Yes, the header row is row {header_line}] [No, I will review the file]

**Next step:** confirming continues to the preview; refusing sends the
user back to fix the file. Title rows never go in as items.

---

## 3. Monthly measurement — entering quantities

### 3.1 The month's measurement screen

**When it appears:** opening a new claim or editing a draft claim.

> **Claim number {claim_no} — {period} — Draft**
>
> The "previous" this claim starts from is the **certified** figure up to
> claim number {previous_claim_no}, not the claimed figure. Enter the
> current quantity or the cumulative quantity for each item, and the
> program will show you the other one straight away.
>
> [Table: Item code | Description | Unit | BOQ quantity | Rate |
> Previous certified | Current | Cumulative | Current amount]
>
> [Save draft] [Import measurements from a file] [Preview claim summary]

**Next step:** enter the quantities or import them, then preview the
summary (section 6). An item with no work this month has its current
quantity written explicitly as 0, not a blank field.

### 3.2 Negative current quantity — correcting previously certified work

**When it appears:** a negative current quantity for an item whose
certified previous quantity covers it.

> **The current quantity for item {item_code} is negative: {current_qty} {unit}.**
>
> This means you are reducing work that was certified before (certified
> previous {previous_qty} {unit}, and the cumulative will become
> {cumulative_qty} {unit}), and its value of {amount} {currency} will be
> deducted from this month's claim, and the next claim will start from
> {cumulative_qty} {unit}.
>
> Write the reason for the reduction: [ ] — the reason is mandatory, and
> without it this will not be saved. And make sure this reduction is not
> also recorded as a consultant's deduction, so the same work is not
> deducted twice.
>
> [Yes, this corrects previously certified work — save] [Back]

**Next step:** confirming with a written reason saves the reduction shown
with its sign; the sign is not removed and the quantity is not adjusted
to zero. And if the cumulative would go below zero, the message is: "The
cumulative would become {cumulative_qty} {unit}, that is, below zero. The
reduction cannot be larger than what was certified before ({previous_qty}
{unit}). Fix the quantity — nothing was saved."

### 3.3 Measurement sheet not tied to the claim quantity

**When it appears:** the sum of an item's measurement sheet lines is not
equal to the item's quantity in the claim.

> **The measurement sheet for item {item_code} is not tied to the claim quantity.**
>
> The sheet lines total {sheet_total} {unit}, and the current quantity
> in the claim is {current_qty} {unit}, and the difference is
> {difference} {unit}. The claim will not be submitted to the consultant
> while this difference exists.
>
> [Open the measurement sheet to fix it] [Edit the item quantity in the claim]

**Next step:** fix the sheet or the quantity until they match, and the
warning disappears only when the difference becomes zero.

---

## 4. Exceeding the BOQ quantity and the repricing warning (GCC 41)

### 4.1 Ordinary overrun — a visible flag, and the price unchanged

**When it appears:** the cumulative quantity has passed the BOQ quantity,
without both repricing conditions being met together.

> **Item {item_code} "{description}" has passed the BOQ quantity.**
>
> Cumulative {cumulative_qty} {unit} and BOQ {boq_qty} {unit}: an excess
> of {over_qty} {unit} ({over_percent}%) worth {over_amount} {currency}.
> The quantity was not cut off at the BOQ quantity, and the item is
> calculated at the BOQ rate of {rate} {currency}/{unit} as it is.
>
> [Understood — continue] [Review the item quantities]

**Next step:** continue as normal; the flag also appears on the item in
the printed claim, with the excess quantity and percentage.

### 4.2 GCC 41 territory — both conditions met, and no automatic repricing

**When it appears:** the final quantity differs from the BOQ by more than
25% **and** the value of the change is greater than 1% of the original
contract price.

> **Item {item_code} "{description}" has entered repricing territory
> (GCC 41), and the program will not reprice it on its own.**
>
> Final quantity {final_qty} {unit} and BOQ {boq_qty} {unit}: the
> difference is {difference_qty} {unit} ({difference_percent}%, that is,
> more than 25%), and the value of the difference is
> {difference_amount} {currency} (more than 1% of the original contract
> price of {initial_price} {currency}). Both conditions are met
> together, so the rate may be adjusted by the Project Manager's decision.
>
> Until you enter a decision, the item is calculated at the BOQ rate of
> {rate} {currency}/{unit} and marked "awaiting GCC 41 decision", and
> the final account will not be certified while this decision is pending.
>
> Approved adjusted rate: [ ] {currency}/{unit}
> Approval reference: [ ]
> ( ) Or: a written decision that the BOQ rate stays as it is, and its reference: [ ]
>
> [Save decision] [Leave it pending and go back]

**Next step:** enter the adjusted rate with its approval reference, or a
decision to keep the BOQ rate with its reference. The program does not
invent an adjusted rate, and if the adjustment would raise the contract
price more than 15% above the original, a warning appears: "This
adjustment would take the contract price 15% above the original price,
and that needs the Employer's prior approval (GCC 41) — record its
reference before certification." An overrun where only one condition is
met (more than 25% but the value is less than 1%, or exactly 25%) gets
message 4.1 only, with no repricing warning.

---

## 5. Variation Orders

### 5.1 Recording an approved Variation Order

**When it appears:** saving a Variation Order with an approval reference.

> **Variation Order {vo_no} was recorded as approved on {approval_date},
> approval reference: {approval_reference}.**
>
> Its value is {vo_value} {currency}. Original contract price
> {original_price} {currency}, approved Variation Orders
> {approved_vos_total} {currency}, and revised contract price
> {revised_price} {currency} — the three are always shown separately.
>
> [Show the Variation Order] [Back to the claim]

**Next step:** the order's items enter measurement from the next claim, or
the current one if it is still a draft. A Variation Order not yet approved
has this message: "Variation Order {vo_no} is recorded as **not
approved**, so its value of {vo_value} {currency} is outside the claim
calculations altogether until you record its approval with its date and
reference."

### 5.2 Variation Order using an existing item code

**When it appears:** a Variation Order item whose code is the code of a
BOQ item, with different work or a different rate.

> **The item in Variation Order {vo_no} uses code {item_code}, which is
> already the code of an item in the BOQ: "{boq_description}" at a rate
> of {boq_rate} {currency}/{unit}.**
>
> The program will not create another item with the same code, will not
> change the BOQ rate, and will not merge the two items behind your
> back. Choose what actually happened:
>
> ( ) This is an additional quantity of the same BOQ item, at the BOQ rate:
>     {vo_qty} {unit} × {boq_rate} = {amount_at_boq_rate} {currency}.
> ( ) This is a new item at a new approved rate, and it must have a new code:
>     the new code [ ], and {vo_qty} {unit} × {new_rate} =
>     {amount_at_new_rate} {currency}.
> ( ) This is an approved change to the item's own rate, and the approval reference: [ ].
>
> No item from this Variation Order has gone into the calculation yet.
>
> [Confirm choice] [Back]

**Next step:** the choice determines the item, the rate, and the amount,
and the choice and its reference are recorded in the audit trail.

---

## 6. Calculating and submitting the claim — claimed under its own name

### 6.1 Claim summary before submission

**When it appears:** previewing the summary of a draft claim.

> **Claim number {claim_no} — {period} — draft, not yet submitted**
>
> - Gross value of this month's work before deductions: {gross} {currency}
> - Less retention {retention_percent}%: −{retention} {currency}
>   (total retention held to date: {retention_held} {currency})
> - Less advance recovery: −{advance_recovery} {currency}
>   (advance remaining after this claim: {advance_balance} {currency})
> - This month's delay damages: {damages_line}
> - **Net amount payable: {net_payable} {currency}**
>
> Every percentage and rate in this summary comes from the settings of
> contract "{contract_name}" and is written beside the line it
> calculated. Rounding rule: {rounding_rule_in_words}.
>
> [Submit the claim to the consultant] [Back to measurement]

**Next step:** submitting turns the draft into "Claimed" (6.3). If there
are no damages this month, their line says "There are no delay damages
this month" — silence is not a statement.

### 6.2 Advance recovery reached the balance limit

**When it appears:** the calculated recovery percentage is greater than
the remaining advance balance.

> **This month's advance recovery has reached the remaining balance limit.**
>
> The calculated percentage is {computed_recovery} {currency}, but only
> {advance_balance_before} {currency} of the advance remains, so what
> will be recovered this month is {advance_balance_before} {currency}
> and the advance will be fully recovered, and the balance after the
> claim will be zero. Recovery never exceeds what was actually paid.
>
> [Understood — continue]

**Next step:** continue the summary with the figure limited to the
balance, and the advance statement shows the total recovered equal to
exactly what was paid.

### 6.3 Submitting the claim — it becomes "Claimed"

**When it appears:** confirming submission of a draft to the consultant.

> **Claim number {claim_no} ({period}) was submitted to the consultant,
> and its state now is: Claimed.**
>
> Claimed gross {claimed_gross} {currency}, and claimed net
> {claimed_net} {currency}. This version will stay saved exactly as it
> was submitted; certification afterwards will be recorded separately and
> will not write over it. Any correction after submission will be a
> revised issue with a written reason, and the original issue will stay
> present and marked "superseded".
>
> [Print/export the claimed claim pack] [Back]

**Next step:** wait for the consultant's review, then record the
certification and any deductions (section 7).

---

## 7. Consultant's deduction and certification — certified is not claimed

### 7.1 Recording a consultant's deduction

**When it appears:** the "Record deduction/certification" screen on a
claimed claim.

> **Consultant's deduction on claim number {claim_no}**
>
> Item: {item_code} "{description}"
> Claimed cumulative quantity: {claimed_cumulative_qty} {unit}
> Deducted quantity: [ ] {unit} — and/or deduction value: [ ] {currency}
> Reason for the deduction (mandatory, write it as the consultant wrote it): [ ]
> Deduction date: [ ]
>
> Without a written reason the deduction will not be recorded. This
> deduction will reduce the certified figure, and the next claim will
> start from the certified figure after the deduction, not from the
> claimed figure. The deducted quantity will not come back on its own
> next month; if the work is rectified and measured again, it will be
> entered as current work tied to this deduction.
>
> [Preview the certified figure after the deduction] [Cancel]

**Next step:** the preview (7.2) before any saving. A blank reason =
rejection with the message: "The deduction reason is blank. Write why
the consultant deducted — rejected work, a missing test, remeasurement —
before the deduction is recorded. Nothing was saved."

### 7.2 Preview of claimed against certified before certification

**When it appears:** after the deduction is entered and before confirming
certification.

> **Claim number {claim_no}: claimed against certified**
>
> | | Claimed | Certified |
> |---|---|---|
> | Cumulative quantity of item {item_code} | {claimed_qty} {unit} | {certified_qty} {unit} |
> | Claim gross | {claimed_gross} {currency} | {certified_gross} {currency} |
> | Retention {retention_percent}% | {retention_on_claimed} {currency} | {retention_on_certified} {currency} |
> | Net payable | {claimed_net} {currency} | {certified_net} {currency} |
>
> The difference is {difference} {currency}, and its reason:
> "{deduction_reason}". Retention and advance recovery are calculated on
> the **certified** figure, not on the claimed figure. If you confirm,
> this certified figure is what the next claim will start from.
>
> [Confirm certification with these figures] [Back to edit the deduction]

**Next step:** confirming records the certification (7.3), and going back
changes no figure.

### 7.3 Certification recorded — the next claim starts from the certified figure

**When it appears:** after confirming certification of a claim, with or
without a deduction.

> **Claim number {claim_no} was certified: certified gross
> {certified_gross} {currency}, and certified net {certified_net}
> {currency}.**
>
> The claimed figure was {claimed_gross} {currency}, and the difference
> is {difference} {currency} — {difference_explanation}. The claimed
> version is saved as it was submitted, and the certified version is
> saved separately.
>
> **The next claim will start from this certified figure, not from the
> claimed figure.** Balances after certification: retention held to date
> {retention_held} {currency}, advance remaining {advance_balance}
> {currency}, total net certified to date {net_certified_total}
> {currency}. Payment due date: {payment_due_date} ({payment_rule_name}).
>
> [Print/export the certified version] [Start the next claim]

**Next step:** start next month from the certified figures, or print the
certified version. Certification without a deduction says in
{difference_explanation}: "There is no deduction this month, so the
certified figure is exactly the claimed figure" — not silence.

### 7.4 Rectified work claimed again

**When it appears:** entering a current quantity tied to an earlier
consultant's deduction.

> **A quantity of {rectified_qty} {unit} of item {item_code} is tied to
> the deduction on claim number {deduction_claim_no}**
> ("{deduction_reason}").
>
> This is a quantity that was rejected before, rectified, and measured
> again, so it enters this month's claim as current work on top of the
> certified previous {previous_certified_qty} {unit}, and the consultant
> will see this tie in the measurement sheet. The original deduction is
> still recorded in its claim as it was.
>
> [Save the quantity tied to the deduction] [Cancel the tie]

**Next step:** saving keeps the tie visible in the measurement and the
document; cancelling this entry returns the deduction to "still open",
visibly as it was.

---

## 8. Delay damages

### 8.1 This month's damages — the days and the cap shown

**When it appears:** the completion date has passed and damages are being
deducted in a claim.

> **Delay damages in claim number {claim_no}: {damages} {currency}.**
>
> Contractual completion date {intended_completion_date}, and actual
> completion date/completion certificate {completion_date}: delay of
> {days_late} days × {damages_rate} {currency} per day =
> {damages} {currency}. The damages cap in the contract is
> {damages_cap} {currency}, total damages deducted to date
> {damages_total} {currency}, and the remaining headroom to the cap is
> {cap_headroom} {currency}. Damages are deducted only once.
>
> [Understood — continue] [Record an approved extension of time (EOT)]

**Next step:** continue the summary, or record an approved extension so
the calculated days are adjusted before the deduction. If the damages
have reached the cap, the message adds: "The damages have reached the
contractual cap, so no further damages will be deducted after this
however many more days of delay there are."

### 8.2 Approved extension after damages were deducted — correction in the next claim

**When it appears:** recording an EOT or correcting a completion date
after damages have already been deducted and certified.

> **This approved extension reduces the damages deducted before, and the
> certified claim will not be changed.**
>
> Damages deducted and certified {damages_deducted} {currency}, and
> damages after the extension {damages_after_eot} {currency}, so the
> difference of {refund} {currency} will appear as a correction line in
> your favour in the first claim not yet certified, with its reason and
> the extension reference. The claim in which the damages were deducted
> stays exactly as it was certified.
>
> [Confirm recording the extension and the correction line] [Back]

**Next step:** confirming records the extension and the correction line,
visible in the audit trail and in the next claim.

---

## 9. Final claim

### 9.1 Opening the final claim and its settlements

**When it appears:** creating the final claim after taking-over.

> **Final claim — {period} — draft**
>
> Completion/taking-over date: {completion_date}
> (contractual: {intended_completion_date}).
>
> The settlements that will appear in the final claim:
> - Retention: total retention held {retention_held} {currency},
>   {retention_release_now} {currency} of it will be released with the
>   final claim, and {retention_still_held} {currency} stays held until
>   {retention_release_condition}. The remaining balance is shown with
>   its condition, not forgotten.
> - Advance payment: {advance_paid} {currency} was paid and
>   {advance_recovered_total} {currency} was recovered, and the
>   remainder is {advance_balance} {currency}. The final recovery will
>   be exactly the remainder, never more than it.
> - Delay damages: {days_late} days × {damages_rate} {currency}
>   = {damages_total} {currency}, cap {damages_cap} {currency}, and
>   deducted before {damages_deducted_before} {currency}.
> - No new retention will be deducted from the final claim.
>
> [Enter the final quantities] [Preview the final claim summary]

**Next step:** enter the last quantities, with the final quantities
against the BOQ (increase and decrease) shown item by item, and any item
in GCC 41 territory gets message 4.2 before final certification.

### 9.2 Final claim summary — the three project-closing figures

**When it appears:** previewing/certifying the final claim.

> **Final claim summary**
>
> - Gross value of the final claim work: {final_gross} {currency}
> - Add retention released: +{retention_release_now} {currency}
> - Less delay damages: −{damages} {currency}
> - Less advance recovery: −{advance_recovery} {currency}
> - **Net amount payable in the final claim: {final_net} {currency}**
>
> Project-closing figures:
> - Final earned value of the contract (work executed at contract rates
>   and Variation Orders): {final_earned} {currency}
> - Total certified to date: {total_certified} {currency}
> - Total net paid including the final claim: {total_net_paid} {currency}
> - Retention still held: {retention_still_held} {currency}, and its
>   release condition: {retention_release_condition}. This is a future
>   balance, not payable now.
>
> Outstanding deductions: {outstanding_deductions}. No outstanding
> deduction without a written reason.
>
> [Submit the final claim] [Back]

**Next step:** submission then certification like any claim, with its
"final" state written on every page. The second half of the retention,
when its time comes, is a separate action from the screen, cancellable
with a written reason before it is certified/paid.

---

## 10. Printing, export, and the audit trail

### 10.1 Exporting the claim pack

**When it appears:** after generating a claim pack file/printout.

> **The pack for claim number {claim_no} ({claim_state}) was generated,
> issue {export_version}, on {export_date}.**
>
> The file's figures are exactly the screen's figures: gross {gross}
> {currency}, net {net} {currency}. Reprinting an old claim produces it
> as it was certified at the time, with the settings and figures of the
> time, not recalculated from today's data.
>
> [Download the pack] [Mark it as sent] [Back]

**Next step:** send the pack or mark it sent. Generating a new issue after
a correction marks the old one "superseded", and if the old one was
marked sent a warning appears: "Issue {old_version} was marked as sent to
the consultant, and issue {new_version} supersedes it. Make sure the
consultant received the new issue." Unmarking "sent" and cancelling an
export are both done from the screen, and neither of them changes any
amount.

### 10.2 Audit trail

**When it appears:** opening the audit trail of a contract, claim,
Variation Order, or deduction.

> **Audit trail for {record_name}**
>
> Every action taken from the screen is written here: who, when, and what
> changed from what to what, and the correction reason if the correction
> needs a reason. Cancelling a correction is itself recorded, and no
> change is deleted from the trail.
>
> [Table: Date | Who | Action | Old ← New | Reason]

**Next step:** review only; any new correction starts from the record's
own screen (section 11), not from editing the trail.

---

## 11. Cancellation and correction from the screen — every confirmation states the money difference and the affected claims

The rule every message in this section follows: **everything the user can
do from the screen, they can also cancel or correct from the screen.**
Every correction confirmation shows old ← new, the money difference, and
which claims and balances will be affected, **before** confirming. And
"Back" in any confirmation means nothing at all changed, and the message
says so if the user had reached a correction preview: "You went back
without confirming, so no figure changed."

### 11.1 The general wording for confirming any correction

**When it appears:** before saving any correction that touches money or
balances.

> **Confirm the correction — review the difference before you save**
>
> {what_is_being_corrected}: from {old_value} to {new_value}.
> Money difference: {money_delta} {currency} ({delta_direction}).
> Affected claims: {affected_claims}.
> Balances that will change: {affected_balances_old_to_new}.
> Certified claims will not be changed; any difference concerning them
> will appear as a correction line in the first claim not yet certified.
>
> Reason for the correction (mandatory): [ ]
>
> [Confirm correction] [Back — change nothing]

**Next step:** confirming saves the correction and records it in the audit
trail with the old value, the new value, and the reason. A blank reason =
rejection: "The correction reason is blank. Write why you are correcting
before saving — nothing changed."

### 11.2 Cancelling a BOQ or measurement import

**When it appears:** pressing "Cancel import" on a saved import batch.

> **Cancel the import of "{file_name}"?**
>
> The {items_imported} items that went in from this file will be
> removed, and the BOQ total will go back from {boq_total} {currency} to
> {boq_total_after} {currency} (difference {money_delta} {currency}).
> Affected claims: {affected_claims}. If there are measurements tied to
> items from this import, direct cancellation will not go ahead and we
> will show you the replacement route.
>
> After cancelling you can upload the same file again and it will go in
> with exactly the same items and total.
>
> [Yes, cancel the import] [Back — change nothing]

**Next step:** confirming removes the whole batch at once and records the
cancellation. The same wording for a measurement import: the quantities
go back to how they were before the import, and the affected claim is
written with its number.

### 11.3 Correcting contract settings after claims exist

**When it appears:** changing a percentage, currency, rounding rule, or
rule set on a contract that has claims.

> **Change "{setting_name}" from {old_value} to {new_value}**
>
> This will be a new settings issue effective from claim number
> {effective_from_claim}. Only draft claims will be recalculated:
> {draft_deltas}. Certified claims will stay with the settings they were
> certified under, and every claim pack prints the settings actually
> used in it.
>
> Money difference on the drafts: {money_delta} {currency}.
> Reason for the change (mandatory): [ ]
>
> [Save the new settings issue] [Back — change nothing]

**Next step:** saving records both issues in the audit trail, and
cancelling the change returns the previous issue for the drafts.
Correcting the employer/consultant/project name updates future packs and
is recorded, and packs exported before stay with the name they were
exported with.

### 11.4 Correcting a measured quantity — draft, submitted, or certified

**When it appears:** changing an item quantity in a claim, and the wording
changes with the claim's state, and the screen states the state before
showing the route.

Draft:

> **Change the quantity of item {item_code} in claim number {claim_no} (draft)**
>
> The cumulative goes from {old_cumulative_qty} to {new_cumulative_qty}
> {unit}, so the current will become {new_current_qty} {unit} and its
> amount {new_amount} {currency} instead of {old_amount} {currency}.
> Money difference: {money_delta} {currency}, and the claim gross will
> become {new_gross} {currency} instead of {old_gross} {currency}.
> Affected claims: claim number {claim_no} only.
>
> [Save change] [Back — change nothing]

Submitted (Claimed) — no in-place change:

> **Claim number {claim_no} has already been submitted (Claimed), so it
> will not be changed in place.**
>
> The correction will be a revised issue of the claimed claim with a
> written reason, and the submitted issue stays present and marked
> "superseded". Money difference between the two issues: {money_delta}
> {currency}. Affected claims: {affected_claims}.
>
> Reason for the change (mandatory): [ ]
>
> [Create a revised issue] [Back]

Certified — direct change refused and the working route shown:

> **Claim number {claim_no} is certified, so its quantities will not be
> changed directly.**
>
> The working route: a correction line in claim number {next_claim_no}
> with a difference of {money_delta} {currency} and a written reason, so
> the original certified figure, the correction, and the next claim's
> starting point all stay visible. No figure has changed so far.
>
> [Record a correction line in the next claim] [Back]

**Next step:** depending on the state: direct save, a revised issue, or a
correction line. Deleting a draft measurement line is done from the
screen and undone with "Restore the deleted line", and the quantities and
total return to exactly the same figures.

### 11.5 Withdrawing or correcting a Variation Order approval

**When it appears:** withdrawing a Variation Order's approval before it
has been calculated in a certified claim, or attempting to change it
after it has been calculated and certified.

> **Withdraw the approval of Variation Order {vo_no}?**
>
> Its value of {vo_value} {currency} will leave the draft calculations,
> and the revised contract price will go back from {revised_price} to
> {original_price} {currency} (difference {money_delta} {currency}).
> Affected claims: {affected_claims}. The Variation Order itself stays
> recorded as not approved, and re-approving it returns the figures to
> exactly how they were.
>
> Reason for withdrawal (mandatory): [ ]
>
> [Yes, withdraw the approval] [Back — change nothing]

**Next step:** confirming withdraws the approval and records it. And if
the Variation Order's work has already been certified, the message is:
"The work of Variation Order {vo_no} has entered certified claims, so it
will not be cancelled or changed directly. The working route: a
correcting Variation Order (negative or superseding) in the next claim,
with a difference of {money_delta} {currency} and a written reason. No
figure changed."

### 11.6 Cancelling a draft claim

**When it appears:** cancelling/deleting a draft claim from the screen.

> **Cancel draft claim number {claim_no} ({period})?**
>
> The draft will stay written in the list as "cancelled" and its number
> will not be reused for a different period behind your back. The draft
> gross of {gross} {currency} will leave any draft calculations, and the
> money difference on certified balances is zero — no certified claim
> will be affected. The next real claim's number is {next_claim_no} as
> it is.
>
> [Yes, cancel the draft] [Back — change nothing]

**Next step:** confirming cancels the draft and records the cancellation,
and the numbering and balances stay fixed.

### 11.7 Correcting a consultant's deduction after certification

**When it appears:** changing a deduction's quantity/reason, or the
consultant withdrew the deduction, after the claim was certified.

> **Correct the deduction on claim number {claim_no} — the original
> deduction will not be changed.**
>
> The recorded deduction: item {item_code}, {old_deducted_qty} {unit},
> {old_deduction_amount} {currency}, and the reason: "{old_reason}".
> The correction: {new_deducted_qty} {unit}, {new_deduction_amount}
> {currency}. The certified figure will become {new_certified_gross}
> {currency} instead of {old_certified_gross} {currency}, and the money
> difference is {money_delta} {currency}.
>
> Affected claims: {affected_claims}. If a later claim started from the
> certified figure before the correction, its starting point will be
> recalculated in front of you, and the difference will be taken as a
> correction line in the first claim not yet certified — the later
> certified claim will not be rewritten. The claimed figures never change.
>
> Reason for the correction (mandatory): [ ]
>
> [Confirm the corrected deduction record] [Back — change nothing]

**Next step:** confirming records a new correction record on top of the
original deduction, and both are visible. Before certification, the
deduction is corrected or removed directly from the screen and the
certified preview figures are recalculated with every change.

### 11.8 Reopening or superseding a certification

**When it appears:** a certification was recorded wrongly (wrong amount,
date, or claim).

> **Correct the certification of claim number {claim_no}**
>
> Recorded certified figure {certified_net} {currency} on
> {certification_date}. {dependency_statement}
>
> The next claim's starting point after the correction will be: certified
> previous {next_previous_summary}, retention held {retention_held}
> {currency}, advance remaining {advance_balance} {currency}, damages
> deducted {damages_total} {currency}. Money difference:
> {money_delta} {currency}. Affected claims: {affected_claims}. The
> claimed figures do not change.
>
> Reason for the correction (mandatory): [ ]
>
> [{reopen_or_supersede_button}] [Back — change nothing]

**Next step:** if no later claim and no payment depends on this
certification, {dependency_statement} says "No later claim depends on
it, so you can reopen it and it returns to Claimed state" and the button
is "Reopen the claim". If a later claim depends on it, it says "Claim
number {later_claim_no} started from this certification, so the
correction will be a superseding certification and the difference a
correction line in the first claim not yet certified" and the button is
"Record a corrected certification". Marking a claim "paid" is undone
from the screen with a written reason, and the payment state does not
change the certified money.

### 11.9 Reversing a retention release or substituting it with a guarantee

**When it appears:** a retention release was recorded wrongly, or
substituting retention with a guarantee letter and reversing that.

> **Reverse the retention release ({amount} {currency})?**
>
> The amount will go back to being held: the retention balance will
> become {held_after} {currency} instead of {held_before} {currency},
> and the money difference on the next claim is {money_delta}
> {currency}. Affected claims: {affected_claims}. Next release
> condition: {retention_release_condition}.
>
> Reason for the reversal (mandatory): [ ]
>
> [Yes, reverse the release] [Back — change nothing]

**Next step:** confirming reverses and records it, and releasing again
returns the balance to exactly the same figure. Substituting retention
with a guarantee letter has this message: "Retention of {amount}
{currency} will move from held in cash to held by guarantee letter
number {guarantee_reference}, and the total retention commitment stays
{retention_total} {currency} — money difference zero." And reversing the
substitution returns it to cash with the same wording.

### 11.10 Cancelling the draft final claim and correcting it after certification

**When it appears:** cancelling a draft final claim, or a correction
after the final claim is certified.

> **Cancel the draft final claim?**
>
> It will go back to being a running claim/ordinary draft and you can
> make the final claim again, and the figures will come out exactly the
> same if the inputs have not changed: total certified
> {total_certified} {currency}, net paid {total_net_paid} {currency},
> retention still held {retention_still_held} {currency}. Money
> difference on the certified figure: zero.
>
> [Yes, cancel the draft final claim] [Back — change nothing]

**Next step:** confirming cancels the draft and records it. After the
final claim is certified, the message is: "The final claim is certified,
so it will not be changed directly. The correction will be a superseding
final account record with a written reason and a money difference of
{money_delta} {currency}, and the certified final claim as issued stays
present. Affected claims/balances: {affected_claims}."

---

## Appendix: forbidden words and replacement wordings

| Never say | Say instead |
|---|---|
| "Imported successfully" about a file from which zero went in | "Zero items were imported, and the file was not applied" with the error count and their rows |
| "Applied" about a file that is entirely wrong | "Every row of the file has errors, so nothing went in from it" |
| "Saved" about a correction cancelled in the preview | "You went back without confirming, so no figure changed" |
| "An error occurred" on its own | The error itself in plain English: what is wrong, in which row, and what to do |
| "Invalid value" on its own | The field name, the value in it, and why it is not accepted, with the row number |
| Figures without a state | Every amount written with its state beside it: draft / claimed / certified / final |

Any new message added to the screen must follow the same rules: say what
happened in numbers, what did not happen, and the user's next step — and
no message claims a success that did not happen.

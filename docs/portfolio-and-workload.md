# Portfolio and workload

From the home screen: **All contracts** and **Workload**, as of a
date you choose — the field is blank and no "today" is assumed.
Each currency sits in its own block with its own subtotal, and
there is never a total across currencies. Each contract shows the
original and revised values, the certified amount and its
percentage of the revised value with the denominator printed, the
claimed-but-uncertified amount on its own (it enters neither the
amount due nor the overdue), retention, the remaining advance,
damages, net, paid, remaining, overdue, not yet due, and employer
credit (paid more than a corrected net, owed back, never a
negative not-yet-due); under each
contract its tranches: the claim, its certificate date, its due
date (the first certificate in its chain plus that contract's own
payment days), its
net, the amount allocated, the remaining, and the days late — the
due date itself is not late. Text cells in the all-contracts CSV
are protected from spreadsheet formulas as in the claim CSV: any
cell beginning with `-`, `=`, `+`, or `@` is written with a quote
before it so it is never calculated as a formula.

Owner payments are recorded from the contract page with a unique
reference and an explicit allocation to certified claims summing to
exactly the payment amount, with no automatic FIFO; the same
reference twice is refused and the totals do not change, and a
reversal takes a written reason and the date it happened (never
in the future, never before the payment) and an allocation
correction takes a written reason, with the history kept. A
payment dated after the first certificate in a claim's chain
records even when a correction certificate came later. Archiving a contract and unarchiving it take a
reason, and the filter state is printed on the screen and in the
CSV. An archived contract accepts no new work and no change to
existing work — no claim, payment, variation order, BOQ import,
subcontractor, claim event, settings change, quantity edit,
submission, or certification — a refusal named as archiving, with
nothing recorded, until it is unarchived from the contract page, so
work never lands hidden outside all contracts. Reading, reports,
backup, and unarchiving itself keep working.

Workload shows, for each engineer and consultant, their contracts,
drafts, claims awaiting certification, the oldest wait, the overdue
tranches, and the deadlines falling within 90 days. The
hand-calculated figures are in `fixtures/multi-contract/` (EGP
overdue 223,750.00 as of 2027-05-15, and USD on its own) and the
design in `docs/multi-contract-design.md`. Source of the payment
rule: the payment-days setting from your contract (SPD GCC 45:
28 days in the template, and FAR 52.232-27: 14 days — the program
uses the number you entered, not the template number).

**Receivables aging**: certified but unpaid amounts are aged into
bucket edges you declare each time. The due date comes from the
first certificate in the claim's chain plus the contract's recorded
payment days, so a correction never resets the age. A tranche with
no due date recorded is named in its own bucket, fully paid
tranches are excluded and counted, and the CSV export carries the
declared edges.

**Payment certificate register**: each claim's net as frozen at
submission is set against its net as frozen in the certificate,
with the variance in money and as a percent of claimed — the
consultant's cut that needs a reason (GCC 44: payment on the
certified amount). Drafts carry no claimed figure, pending claims
stay out of the certified totals and are named with their claimed
amount, and superseded versions are excluded so nothing counts
twice. The CSV has one row per claim. A returned version is named
returned and kept out of the pending total.

**Variation instruction aging**: each variation order carries the
instruction date the engineer records, with a blank named undated.
At a declared as-of date, the unapproved orders age from that date
with the value at risk from their lines; an unpriced new-item line
is named and kept out of the sum, approved orders show their
approval lag, withdrawn orders are excluded and counted, and the
CSV requires the as-of date. Variations are GCC 42 in the World
Bank SPD Small Works
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>);
no approval deadline is invented.

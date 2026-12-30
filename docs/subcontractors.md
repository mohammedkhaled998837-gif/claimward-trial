# Subcontractors

(Subcontractor written text carries the same
limits: scope, item descriptions, remedial action, duplicate note
and the withdraw/reverse/correction reasons over 50,000 characters
are refused naming the field and its actual length with nothing
saved or changed, and item code/unit, sheet reference and deduction
reference over 300 likewise; at the limit the entry records.)

(<https://www.acquisition.gov/far/52.232-27>), and FAR 52.232-5(b)-(c)
Source: <https://www.acquisition.gov/far/52.232-5>
From the contract page: **Subcontractors**. Each subcontract carries
its named settings from the signed subcontract: currency, retention,
advance payment and its recovery, a due-date rule, rounding,
interest, damages, and withholding stated explicitly even if the
answer is "none", and the negative-net rule chosen by the employer —
carry the excess forward, a negative net, or refuse certification —
with no default. Items are linked to main BOQ items. The monthly
claim carries measured quantities with measurement sheets, a
certification deduction whose quantity and amount agree, with a
reason, a notice, and a remedial action, and a separate dues
deduction with a unique reference: the same reference twice is
refused and never deducted twice.

**Allocation cap**: if the total certified to subcontractors on a
main item would exceed the cumulative certified on the main claim,
the page warns with both quantities, the subcontractor's and the
owner's, and certification proceeds only with the overrun
confirmation ticked and a written reason that is kept and shown on
the claim page and in the contract record; without them,
certification is refused naming the item and both quantities and
nothing is saved. Program text and refusals are in English; Arabic
entered as data still works.

Payments are partial, each with a unique reference; an amount over
the net is refused, and a reversal takes a written reason. Totals
are shown as of a date the user chooses: certified, net, paid,
remaining, and overdue; where a due date cannot be calculated —
the main payment receipt event is not recorded, or falls after the
as-of date — the page says so. The main item's certified value and
the subcontractor's value are never added together.

**Subcontractor payment statement**: from the certified
subcontractor claim page, the balance due and the due date (the
named due rule plus the days the employer wrote in the subcontract;
if the base date is not recorded, it is stated as not yet
calculable), with a CSV export carrying the same figures: items,
the certification deduction, dues deductions with their references
and reasons (withdrawn ones named and excluded), retention at the
percentage written in the subcontract, advance recovery, net due,
payments, paid, and balance due, with any overpayment named as
recoverable. The statement comes from the frozen certification
snapshot, and exporting a claim that is not certified is refused
naming its status.

Correcting a claim below what was paid names the overpayment, in
the form "Overpaid — recoverable", with its amount, and the
employer's named rule chosen when the subcontract was created —
deduct from the next claim, a standalone recoverable amount, or
refuse certification below what was paid — is what governs; where
no rule was chosen, certification is refused naming the missing
choice, with no default. Overdue is calculated for each
subcontractor separately, so it never exceeds the remaining
balance. A deduction of the same kind, item, and amount on the same
claim is refused naming the existing deduction, and saving takes a
confirmation with a note that it is a different document. Withdrawing
a deduction takes a reason; it stays visible and is excluded from
the totals. Repaying a reversed reference is a new line linked to
the old one, and history is never overwritten.

The rules and their sources: FAR 52.232-27(c)-(h), subcontractor
payment within 7 days of the government payment and a deduction on
written notice, repaid within 7 days of correction
(<https://www.acquisition.gov/far/52.232-27>), and FAR
52.232-5(b)-(c), proof and certification of subcontractor payment
(<https://www.acquisition.gov/far/52.232-5>) — on FAR contracts
only. Subcontractor delay damages are written only in the claim for
the month of delay and start at zero, and every amount entering the
net of an owner or subcontractor claim has a printed line on the
page, in print, and in the CSV, the lines summing to the net. The
World Bank Small Works contract is silent on subcontract terms, so
the terms are settings named by their owner from the signed
subcontract, and no Egyptian law is claimed. Detail and
hand-calculated figures: `docs/subcontractors-design.md` and
`fixtures/subcontractors/` (certified 780,500.00, net 686,410.00,
remaining 334,665.00, overdue 22,500.00 as of 2027-04-15).

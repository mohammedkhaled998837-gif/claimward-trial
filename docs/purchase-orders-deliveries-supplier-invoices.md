# Purchase orders, deliveries, supplier invoices

(A purchase line's identity on an order is its description and unit: reimporting the same lines file, or a corrected file for a recorded line, is refused naming the line with 0 imported, and adding the same line again on the screen is refused naming the recorded line, so the order total never doubles. Purchase orders with user-entered payment terms in days, partial
delivery notes and supplier invoices; payable per invoice is the
smallest of ordered, received and invoiced quantity at the order
price, allocated in recorded order so the total never passes the
order total. Variance and excess are named not payable; due date
is invoice date plus the entered terms. No rule here comes from a
published source: the terms are the user's own agreement, entered
by name, and the match rule is stated above in full. Every accepted
purchase action — line, delivery, invoice, cancel, restore, terms
correction, lines import — writes one audit-trail row on the
contract page; a refused action writes none. The exported
match statement imports back unchanged as lines into a fresh
order (its invoice and totals sections are a report, never
lines, and importing it again into the same order is refused
with 0 imported), and the cost-position export carries the
commitments split — subcontract, purchase, other — beside
its total, so the position can be re-entered from the export
alone.)

## Record rules

From the contract page: **Purchase orders, deliveries and invoices**.
Each purchase order has a reference, supplier, date and payment terms in
days that the user writes from their agreement with the supplier — the
program invents no terms and does not choose them in advance, and an
order with no written terms is refused by name. Lines are added from the
screen or imported as CSV (`description,unit,qty_ordered,unit_price`) in
an encoding the user chooses and a `,` or `;` separator that is named;
any wrong line is named by its number and the whole file is 0 imported.
Delivery notes carry partial quantities for each line, and supplier
invoices a quantity and price for each line; the same order,
delivery-note or invoice reference twice is refused with its reference
and no calculation is doubled. The three-way match is on the screen and
in the CSV statement. A difference between the invoice price and the
order price, and quantity invoiced in excess of what was ordered or
received, are shown as not payable with the figure and are not paid
silently; over-delivery beyond what was ordered, what was received and
not yet invoiced, and what is still to be delivered are shown for each
line. Cancelling a delivery note, invoice or order and restoring it, and
correcting the terms, are all from the screen with a written reason and
the history kept, and the match is recalculated at the payable step, so
cancelling a delivery note lowers the payable at once. Money and
quantities are Decimal from start to finish.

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

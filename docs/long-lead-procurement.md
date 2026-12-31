# Long-lead procurement

**Long-lead procurement**: the engineer writes the
required-on-site date and the lead time in weeks from the
supplier's quotation for every item; latest order is required
minus lead, expected arrival is order plus lead, float is
required minus arrival with a negative float named as a late
arrival, and overdue-to-order is judged only at a
user-entered as-of date.

From the contract page: **Long-lead procurement**. Equipment and
materials whose manufacture or shipping takes weeks must be
ordered before they are needed on site, by the lead time. For each
item the engineer writes its reference, description, supplier,
required-on-site date and lead time in weeks from the supplier's
quotation himself: the program invents no lead time and no
required date, and a blank field, a lead time that is not a whole
number, a duplicate standing reference, and delivery without an
order or before the order date are refused by name with nothing
recorded. A blank delivery means it has not been delivered yet,
and the actual delivery shows its lateness or earliness against
the required-on-site date. The CSV export has one line per item
with the latest order date, the expected arrival and the float.
Correction, cancellation and restore require a written reason with
the history preserved, and the claim money is not changed by this
register. There is no published source for any particular item's
lead time; the lead time and the dates come from the supplier's
quotation and the Contractor's Program.

# Material wastage reconciliation

**Material wastage reconciliation**: theoretical vs actual
material usage per BOQ item and period; allowance percent and
unit price written by the user, allowed is theoretical times
one plus the allowance, actual beyond that is excess wastage
named and valued at the written price, CSV export.

From the contract page: **Material wastage**. The engineer
compares the theoretical material consumption — from the measured
work and the consumption rate or mix — with the actual quantity
issued or installed, for each BOQ item and period. He writes the
allowable wastage percentage and the unit price himself from the
estimate: the program invents neither a percentage nor a price,
and a blank field is refused by name with nothing recorded.
Allowed = theoretical x (1 + the percentage), and actual above
the allowed amount is excess wastage, named by its reference and
valued at the written unit price in Decimal; actual at or below
the allowed amount is within wastage. The difference from
theoretical and its percentage are shown, and the count above the
allowed amount per item is shown. A duplicate reference, an item
not in the BOQ, zero theoretical, negative actual and a reversed
period are refused by name. Correcting the actual quantity,
cancellation and restore require a written reason with the
history preserved, and the CSV export has one line per
reconciliation with its verdict and the value of the excess.
There is no published source for any particular wastage
percentage: the percentage comes from the Contractor's estimate
and the user writes it.

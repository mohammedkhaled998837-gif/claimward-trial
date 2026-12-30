# Rate variance

(Tender rate against the actual unit cost the engineer writes from
his cost records, as of a date he writes; variance and margin
percent per unit, measured quantity from the latest claim,
tender/actual/margin on measured work, losing items named,
unrecorded items never zero, CSV export.)

From the contract page: **Rate variance**. The program invents no
cost: a blank field is refused by name, and an item with no cost
recorded yet is named not recorded and is not treated as zero.
The variance per unit = the BOQ rate minus the actual cost, the
margin percentage is taken from the BOQ rate, and the measured
quantity is the latest cumulative quantity in the claims; the BOQ
value, the actual cost and the margin on the measured work are
calculated from it, and an item whose cost is above its rate is
named as losing, by name. A second standing record for the same
item is refused. Correction, cancellation and restore require a
written reason with the history preserved, and the CSV export has
one line per item. There is no published source for any
particular actual cost: the number comes from the Contractor's
cost records and the user writes it.

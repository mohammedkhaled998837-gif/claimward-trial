# Snagging / punch list

(Snagging punch list by location and responsible party with
user-entered due dates; ready then reinspection pass closes,
fail reopens with reason and count kept; counts by location and
party, overdue named, CSV export. Open snags never block
retention — the GCC 38 gate is defect notices only.)

## Record rules

The engineer walks the work before handover and records each incomplete
or incorrect item with its location, the party responsible for
correcting it, the date it was raised and a due date he writes himself —
the program invents no due date and imposes no correction period, and a
blank field is refused by name. The same reference twice is refused with
its reference — and the register is one, so a snagging item reference
that is itself a recorded defect-notice number is also refused by name,
and vice versa. Reinspection is by the inspector's name and its date,
and a failed reinspection returns the item open with a written reason,
the number of inspections kept in its history. Withdrawing a wrongly
raised item and restoring it, opening a closed item, and correcting
location/responsible party/due date are all from the same screen with a
written reason. The screen counts standing, closed and overdue items,
groups the standing items by location and by responsible party, and the
CSV statement is one line per item. This list is in the same register as
defect notices but its items are not GCC 38 notices: an open snagging
item does not extend the defects-liability period.
The contract-page screen is named **Snagging list**.

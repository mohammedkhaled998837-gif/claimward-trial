# Preliminaries

(Fixed preliminaries are earned in full; time-related ones earn
amount times elapsed over total days, capped at the full amount and
named over-period. Kind, amount and both day counts are written by
the user; CSV export.)

From the contract page: **Preliminaries**. Preliminary items are
of two kinds: fixed (site setup, insurances), earned in full at
once, and time-related (site staff, caravans, the crane), earned
in proportion to the elapsed part of the period its price covers:
earned = amount x elapsed / pricing period, in Decimal. The
engineer writes the kind, the amount and both periods from the
contract pricing: the program invents no kind, amount or period,
a blank field is refused by name with nothing recorded, and a
fixed item has no period, so its period fields are left blank and
writing them is refused. If the elapsed time passes the pricing
period, the earned amount stops at the full amount, is named
over-period, and is never counted twice. A duplicate reference, a
zero or negative amount, a zero pricing period and negative
elapsed time are refused by name. Correcting the elapsed time,
cancellation and restore require a written reason with the
history preserved, and the CSV export has one line per item with
its earned amount and its remainder. No published source divides
preliminaries or sets their periods: the division and the periods
come from the Contractor's contract and pricing, and the user
writes them.

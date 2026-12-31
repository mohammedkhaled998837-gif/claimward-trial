# Retention release forecast

Retention is held now from the latest certified claim; each
expected release date and amount is written by the user, planned
above held is named over-planned, overdue is judged only against
an as-of date the user writes, and the CSV export is by expected
month.

From the contract page: **Retention release forecast**. Retention
is released in two halves under GCC 50: half at completion and
half after the Defects Liability Period (GCC 50.2), but the
engineer writes the date and amount of each expected payment
himself from his forecast: a reference, a description in his own
words, an expected date and a Decimal amount. The program invents
no date and no amount, and a blank field, a wrong date, a zero or
negative amount and a duplicate reference are refused by name with
nothing recorded. The current retention is the retention of the
latest certified claim (the same number as the all-contracts
page), and if there is no certified claim yet that is named and
the recorded retention is zero. Planned is the sum of the standing
payments, unplanned is the retention minus the planned, and
planned above the current retention is named with its excess (it
may cover retention not yet deducted) and is neither refused nor
buried. Lateness is judged only against an as-of date the engineer
writes on the screen, and without it there is no judgment; the CSV
export requires that date and refuses without it by name, one line
per payment with its expected month. Correcting the date/amount,
cancellation and restore require a written reason with the history
preserved, and the claim money is not changed by this register.

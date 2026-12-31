# Monthly claim calendar

Monthly claim calendar: the engineer writes the submission,
certification and payment day counts from the contract for every
month — the GCC 44/45 chain, with no invented period. Due dates
chain from the period end, actual dates are recorded as they
happen, overdue is judged only at a user-entered as-of date, and
the calendar exports to CSV.

From the contract page: **Monthly claim calendar**. The monthly
claim, its certification and its payment are the GCC 44/45 chain
in the World Bank Small Works contract, and the
number of days for each step is written in the contract, so the
engineer writes it for each month himself: submission is due
after the period end by the submission days, certification after
the submission due date by the certification days, and payment
after the certification due date by the payment days. The program
invents no period and nothing is pre-selected, and a blank field
is refused by name with nothing recorded. Actual dates are
recorded as they happened, and a blank means it has not happened
yet; each step shows its lateness or earliness in days, overdue is
judged only at an as-of date the user writes, and the first
standing step in each month is the one named. A duplicate standing
month is refused. Correction, cancellation and restore require a
written reason with the history preserved, and the CSV export has
one line per month with its due dates and actuals.

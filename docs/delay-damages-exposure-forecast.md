# Delay damages exposure forecast

**Delay damages exposure forecast**: the engineer records forecast
completion scenarios with their basis; exposure is delay days past
the revised completion date at the contract's recorded
delay-damages rate, capped at the recorded cap, with cap headroom
and the worst standing scenario named; CSV export.

From the contract page: **Delay damages exposure**. The engineer
records expected-completion scenarios — a reference, an expected
completion date he writes himself, and the basis of the forecast —
and the program calculates the exposure to delay damages before
they are deducted: the delay days after the revised completion
date (from the extension-of-completion register, otherwise the
contractual completion date) at the daily damages rate recorded
in the contract settings, capped at the damages cap recorded
there; delay damages themselves are in GCC 51, as the contract
states. The program invents no forecast, rate or cap: a blank
reference or date is refused by name with nothing recorded, the
same reference standing twice is refused, an early forecast is
named early with zero exposure, if no completion date is recorded
the exposure is named not recorded and is not treated as zero, and
a scenario that has reached the cap is named with the remaining
cap shown. Correction, cancellation and restore require a written
reason with the history preserved, and the CSV export has one line
per scenario with its exposure.

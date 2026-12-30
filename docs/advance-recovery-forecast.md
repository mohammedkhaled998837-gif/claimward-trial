# Advance recovery forecast

(Balance now from the latest certified claim; each future gross is
written by the user; recovery follows the contract's recorded method
and rounding, capped at the outstanding balance, and the claim that
fully recovers the advance is named.)

From the contract page: **Advance recovery forecast**. The advance
payment is in GCC 53 and its recovery method is as the contract
states, recorded in the contract settings (a percentage of the
claim gross, or at the same percentage as the advance, or equal
installments over a number of claims the user sets, or a manual
amount in each claim), but the engineer writes the gross of each
coming claim himself from his forecast: a reference, a description
in his own words, an expected period end and an expected Decimal
gross. The program invents no gross, and a blank field, a wrong
date, a zero or negative gross and a duplicate reference are
refused by name with nothing recorded. The current advance balance
is the balance of the latest certified claim (together with any
scheduled advance installment still outstanding), and if there is
no certified claim yet that is named and the balance is the whole
advance recorded in the contract settings. Recovery in each coming
claim is calculated by the contract's recorded method and the
contract's rounding, capped at the remaining balance so the
advance is never recovered twice; the claim that completes the
recovery is named, and recovery after it is zero. If the contract
method is manual, the manual recovery amount for each coming claim
is required and a blank is refused, and writing it with another
method is refused rather than silently ignored. The CSV export has
one line per coming claim with the recovery and the balance after
it. Correcting the date/gross, cancellation and restore require a
written reason with the history preserved, and the claim money is
not changed by this register.

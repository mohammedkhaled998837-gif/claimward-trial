# Undo and correction

Everything done from the screen can be undone or corrected from the
screen: reverse a BOQ import, correct quantities and measurement
sheets, amend/withdraw a variation order, correct a deduction before
certification, withdraw a withholding before its claim certifies and
undo its release before the releasing claim certifies, cancel a draft,
supersede a certified claim with a
corrected version (original preserved; active payment allocations
move to the corrected version when it certifies so no amount is paid
twice, and certifying below what was already paid needs an explicit
confirmation naming the overpaid difference), and correct contract
settings with the effect on drafts shown. The written reason for
reversing a payment, correcting its allocation, or archiving or
unarchiving a contract is refused past 50,000 characters naming
the actual length, with nothing changed. Archiving an already
archived contract, or unarchiving one that is not archived, is
refused naming the current state; archiving and restoring change no
recorded count, and writes resume after a restore. A correction form
resent after it already applied — materials, site diary, or purchase
payment terms stating exactly what already stands — is refused by
name as the same correction twice, so history never records a
correction that changed nothing.
In detail: reverse a BOQ import (before claims are built on it),
correct measurement quantities and delete a measurement sheet,
amend a variation order and withdraw it reversing its effect,
delete and correct a consultant deduction before certification,
cancel a withholding before its claim is certified and cancel its
release before the releasing claim is certified, cancel a draft,
cancel a return recorded by mistake (before a reworked version is
created) and cancel the reworked draft, issue a **corrected
version** of a certified claim keeping the original marked as
superseded and recalculating the next claim's starting point from
the corrected certified figure, and correct contract settings with
their effect on drafts shown — submitted and certified figures are
frozen and do not change. A corrected version of an old claim (or
sub-claim) is calculated under that claim's own frozen terms —
retention, price indices, advance recovery, delay damages, tax and
line rates as certified — never today's settings or price list;
late-payment interest likewise runs at the rate frozen with the
claim. Only an explicit variation decision that includes certified
quantities reprices them, as a named line. Nothing is done by touching the database
directly.

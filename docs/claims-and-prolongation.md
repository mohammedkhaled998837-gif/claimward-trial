# Claims and prolongation

(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>)
and FAR 52.249-10(b) (<https://www.acquisition.gov/far/52.249-10>).
(Written register text over 50,000 characters is refused naming the field and its actual length, nothing stored.) Net claim
(<https://www.acquisition.gov/far/52.216-2>),
Source: <https://www.acquisition.gov/far/52.216-4>
From the contract page: the **claims and prolongation register**.
Each claim carries a number and a notice reference, each unique in
the contract — a repeat is refused naming the existing one — a
cause from your list, event and notice dates, and a notice deadline
in days from your contract. The program calculates the days elapsed
and says whether notice was in time or late; it does not decide
entitlement. Sources: SPD GCC 46/44.5/51 and FAR 52.249-10(b)
(<https://www.acquisition.gov/far/52.249-10>).

Prolongation cost lines carry a quantity, a rate, and evidence, in
two columns that never merge: claimed and assessed, each line with
its quantity, rate, and valuation basis, and the difference shown.
Only the approved amount enters the claim money, as a line named
with the claim number. The decision — accepted, partly accepted,
or rejected — carries approved days, a reference, and a date, and a
settled or withdrawn claim is neither decided again nor given new
lines in silence: reopening takes a new written fact first,
withdrawal takes a reason, and the history is kept.

Dates — event, notice, and decision — are checked on the server: an
unreadable date is refused naming it and its value with nothing
stored, an event end before its start is refused, and notice
before the event is refused except under a named rule from your
contract written in the register. A prolongation line with no
valuation basis or evidence reference, or with a negative quantity
or rate, is refused by name. Rejected means zero approved days and
zero approved amount, and an approved amount above the assessed
total is refused except with a named written excess reason. Claim
identity and notice-reference identity ignore letter case, spacing,
and zero-width characters; any day count — notice deadline, claimed,
or approved — over 3650 is refused by name; approved days above the
days claimed are refused except with a named reason; and a
prolongation line worth more than 10 times the contract value is
refused except with explicit confirmation. A certified claim with
a negative net, a deduction larger than the claim, is certified
only with explicit confirmation of the negative net. The decision
date shows on the register, deciding again after reopening leaves
the old approved amount visible in the history, and a wrong date
stored earlier shows as a named error on its card without bringing
the whole register down. Any payment reference, owner or
subcontractor, is unique even with the program open twice on the
same database: the second recording is refused naming the reference
and the totals do not change.

The FAR price adjustment limits are named when they bite:
52.216-2 and 52.216-4 cap the aggregate increase at 10% of the
original unit price, and under 52.216-4 there is no adjustment if
the net change is less than 3% of the total contract value
(<https://www.acquisition.gov/far/52.216-2>,
<https://www.acquisition.gov/far/52.216-4>). The hand-calculated
figures are in `fixtures/price-claims/` (CL-01 claimed 48,750.75,
assessed and approved 41,250.25) and the design in
`docs/price-claims-payment.md`.

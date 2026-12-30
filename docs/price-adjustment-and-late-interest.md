# Price adjustment and late interest

(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>):
(<https://www.acquisition.gov/far/52.216-2>),
Source: <https://www.acquisition.gov/far/52.216-4>
name_ar, name, index_source or index_reference over 300 characters
is refused naming the line, field and actual length, all at once,
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(An increase certified in a corrected version earns GCC 45.2
interest from the original certificate's due date, named beside the
`docs/price-claims-payment.md`.
From the contract settings: the **price adjustment basis** is a
choice in your name — no price adjustment, the **GCC 49** formula
in SPD September 2025, `Pc = A + Σ B·Im/Io`, applied to the claim
total before adjustment, or a negotiated amount under FAR
52.216-2/-4 (<https://www.acquisition.gov/far/52.216-2>,
<https://www.acquisition.gov/far/52.216-4>) entered on the claim
with a written reason. The coefficients, indices, their source,
reference, and period come from your contract and the index
bulletin you enter: the program fetches no indices and guesses no
blank field, A plus the sum of B must equal 1 exactly or the entry
is refused naming the line, and a base index near zero or an
abnormal Im/Io ratio is refused by name before it reaches a claim.
An index name in Arabic or English, its source, and its reference
over 300 characters are refused naming the line, the field, and the
actual length, all at once, with nothing recorded; at exactly the
limit the entry records. Arabic entered as data still works;
program text and refusals are in English.

The retention basis — on the certified amount after adjustment or
before it — is a named setting, and the adjustment line, Pc, and
the basis show on every claim; if the basis is not recorded, the
claim says so and there is no silent adjustment. The index review
(name, B, Io, Im, source, reference, and period, with
gross_before, price_adjustment, and Pc) shows on the claim and
contract pages and in the CSV export, frozen with the claim at
submission. Each index period is a month, `YYYY-MM`, and must fall
inside the claim period; an index from another month — a June claim
with a May index, for example — is refused at creation, editing,
submission, and certification, naming both periods, and a draft
made stale by a settings correction carries an explicit warning:
a wrong month's index is never applied silently. Correcting an
index after certification is a correction line with an amount and a
reason in the next claim, and the certified original does not
change. A manual adjustment amount larger than the whole revised
contract value is neither submitted nor certified in silence:
submission and certification stop, naming the amount and the
contract value, until an explicit `confirm_sanity` in the same
form, so an extra zero in a manual amount never becomes certified
money; a draft may carry it, and an ordinary amount needs no
confirmation.

**Late payment interest** is a named choice, interest or none, and
the rate and day-count basis come from your contract. It is
calculated on each owner payment from its due date (the certificate
plus the contract payment days) to the payment date, and shows
beside the payment in the contract payment ledger. Where a
corrected version increases a certified claim's net, interest on
the increase runs from the original certificate's due date (its
date plus the contract payment days), not from the correction
certificate, and is named GCC 45.2 beside the payment; allocation
up to the original net is the original amount and keeps the
original due date — correcting a claim does not reset the age of
the unchanged debt — and only what is above it is the paid
increase. One rule covers any increase, even after a decrease:
100,000 then 80,000 then 100,000 is all 100,000 from the first
certificate, because the increase earns interest from the date it
should have been certified but for the dispute. The oldest
certificate in the chain is the date; word-only corrections keep
it too. The hand-calculated figures are in
`fixtures/price-claims/` (Pc=1.0775, net 1,947,250.00, interest
5,917.81 + 3,234.90 = 9,152.71) and the design in
`docs/price-claims-payment.md`.

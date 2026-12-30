# Variation decisions

(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
(From the contract page: **Variation decisions**. If the
Contractor's quotation is unreasonable, the Project Manager
may order the Variation and make a change to the Contract
Price based on his own forecast of the effects of the
Variation on the Contractor's costs, GCC 42.3; if urgency
would prevent a quotation being given and considered without
delaying the work, no quotation shall be given and the
Variation shall be treated as a Compensation Event, GCC 42.4.
The path and states are explicit with no default, not ordered
and not yet recorded are named against their clause, and
quotation and forecast amounts total per currency, separate,
never mixed.)

- Each record is one Variation decision: the Variation and decision date
  are typed exactly as they are, and the path is chosen explicitly with
  no default.
- Unreasonable quotation: its reference and a positive Decimal amount in
  a named currency, with an explicit order state — ordered, with
  reference and date, a non-zero Decimal forecast change in the same
  currency, and its basis typed; or not yet ordered, with no fields,
  named against GCC 42.3.
- Urgent with no quotation: the urgency reason typed, with no quotation,
  order, or forecast fields, named treated as a Compensation Event, with
  its recording state explicit — recorded with its reference, or not yet
  recorded, named against GCC 42.4.
- Correcting the path, cancelling, and restoring each need a written
  reason and preserve the history; an archived contract refuses
  creation, correction, and cancelling.
- Source: World Bank SPD Small Works Sep 2025 GCC 42.3-42.4.

# Liquidated damages overpayments

**Liquidated damages overpayments** — GCC 51.2, SPD Small
Works, September 2025:
<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>.
From the contract page: **Liquidated damages overpayments**.
Extension after liquidated damages paid: the overpayment is
corrected in the next payment certificate with interest from
payment to repayment at GCC 45.1 rates; correction state,
typed rate and day basis are explicit, totals per currency.

- Each record is one overpayment: the extension reference, its date (not
  before the liquidated-damages payment date), and a positive Decimal
  amount in a named currency are typed exactly as they are, and nothing
  is invented.
- The correction state is explicit with no default: corrected, with the
  certificate reference, a repayment date not before the extension date,
  the interest rate exactly as typed (zero is typed as zero and never
  guessed), and the day basis chosen explicitly, 365 or 360; interest =
  amount x rate/100 x days from payment to repayment / basis, in
  Decimal, rounded half-up to two places. Or not yet corrected, with no
  fields, named awaiting correction in the next payment certificate with
  interest against the clause.
- Totals are kept per currency separately (overpaid, interest, corrected
  amount due), never mixing currencies. Correcting the state,
  cancelling, and restoring each need a written reason and preserve the
  history; an archived contract refuses creation, correction, and
  cancelling.
- Source: World Bank SPD Small Works Sep 2025 GCC 51.2.

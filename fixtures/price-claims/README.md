# Price adjustment / claims / payments fixtures

Hand calculation: `docs/price-claims-payment.md` §5. All values are the
fixture contract's entered settings, not program defaults.
Expected: Pc 1.0775; adjusted 2155000.00; retention 107750.00;
net payable 1947250.00; index-correction delta -10000.00;
interest 5917.81 + 3234.90 = 9152.71; outstanding 0.00;
prolongation claimed 48750.75, assessed/certified 41250.25.
Duplicate payment reference PAY-2027-0510 re-import must be rejected
with paid cumulative unchanged at 1947250.00.
Self-contained: settings CSV carries gross/retention/advance/rounding;
expected_* columns are outputs to check, not inputs. Interest rounds
per payment line; notice counts elapsed days (7 elapsed = day 8).

# Multi-contract fixture — hand calculation

Three contracts in one database, snapshot date **2027-05-15** (chosen by
the engineer on the dashboard; never assumed to be today). A and C are
EGP, B is USD. **EGP and USD are never added together** — the dashboard
shows one subtotal block per currency and no grand total.

Inputs: `contracts.csv` (named settings per contract, incl. owner,
original amount, approved-VO amount, revised value, defects end),
`claims.csv` (per-claim certified period figures — the source every
cumulative comes from), `claims-summary.csv` (cumulative certified
position, checked against the sum of `claims.csv`), `payments.csv`
(money actually received; ISO and DD/MM/YYYY dates),
`payment-allocations.csv` (which claim each payment amount was
allocated to), `open-claims.csv` (draft / awaiting-certification claim,
claimed gross, next action and its entered date).
Expected outputs: `expected-tranches.csv` (every claim's tranche,
derived — never entered), `expected-dashboard.csv` (complete dashboard
row per contract + per-currency subtotal), `expected-workload.csv`.

## Tranche derivation (Decimal, per contract)

```
net_payable_period = certified_gross_period
                     − (retention_withheld_period − retention_released_period)
                     − advance_recovered_period − delay_damages_period
allocated_cum(claim) = Σ payment-allocations for that contract+claim
outstanding(claim)   = net_payable_period − allocated_cum(claim)
due_date             = certificate_date + contract payment_due_days
overdue              = outstanding > 0 and due_date < as-of date
```

Allocation is explicit and entered by the engineer; the program never
auto-allocates FIFO or otherwise. Refusals, nothing saved: allocations
for one payment not summing to the payment amount (unallocated or
over-allocated payment), allocation pushing a claim's allocated_cum
above its net payable, allocation to a claim of another contract, or
to a draft/awaiting claim. A partial allocation leaves a partial
tranche: A claim 1 net 1,250,000.00, PAY-A-01 allocated 1,200,000.00
(tranche 50,000.00), then PAY-A-02 allocated 50,000.00 to claim 1 and
650,000.00 to claim 2, closing both. C claim 4 (final) net
113,750.00, allocated 40,000.00 of PAY-C-01, tranche 73,750.00 overdue.

## Cumulative identities (Decimal, per contract)

```
retention_held       = retention_withheld_cum − retention_released_cum
advance_outstanding  = advance_paid − advance_recovered_cum
net_payable_cum      = certified_gross_cum − retention_held
                       − advance_recovered_cum − delay_damages_deducted_cum
                     = Σ net_payable_period over claims.csv
paid_cum             = Σ payments = Σ allocations
outstanding          = net_payable_cum − paid_cum = Σ outstanding(claim)
overdue              = Σ outstanding(claim) with due_date < as-of
not_yet_due          = outstanding − overdue
pct_certified        = certified_gross_cum / revised_value × 100
                       (denominator printed; revised = original + approved VOs)
```

Note the advance itself is cash already received; only its *recovery*
reduces claim payables. `advance_outstanding` is shown so the engineer
sees what future claims still owe back. Claimed-but-uncertified gross
(A claim 5: 180,000.00 awaiting certification since 2027-05-01; B
claim 4: 50,000.00 draft) is its own column and never enters payable,
outstanding or overdue.

## Hand figures

| | A (EGP) | B (USD) | C (EGP) |
|---|---:|---:|---:|
| Original / approved VOs / revised | 3,000,000 / 150,000 / 3,150,000.00 | 1,000,000 / 0 / 1,000,000.00 | 1,000,000 / 50,000 / 1,050,000.00 |
| Certified gross cum | 2,400,000.00 | 800,000.00 | 950,000.00 |
| % certified of revised | 76.19 | 80.00 | 90.48 |
| Claimed uncertified | 180,000.00 | 50,000.00 | 0.00 |
| Retention withheld − released = held | 120,000 − 0 = 120,000.00 | 40,000 − 20,000 = 20,000.00 | 47,500 − 23,750 = 23,750.00 |
| Advance paid − recovered = outstanding | 240,000 − 150,000 = 90,000.00 | 80,000 − 80,000 = 0.00 | 95,000 − 47,500 = 47,500.00 |
| Damages deducted | 10,000.00 | 0.00 | 5,000.00 |
| Net payable cum | 2,120,000.00 | 700,000.00 | 873,750.00 |
| Paid cum | 1,900,000.00 | 700,000.00 | 800,000.00 |
| Outstanding | 220,000.00 | 0.00 | 73,750.00 |
| Overdue at 2027-05-15 | 150,000.00 (claim 3, due 2027-04-01, 44 days) | 0.00 | 73,750.00 (claim 4, due 2027-03-28, 48 days) |
| Not yet due | 70,000.00 (claim 4, due 2027-05-28) | 0.00 | 0.00 |
| Next action | certificate expected 2027-05-29 | measurement due 2027-05-31 | retention release due 2028-02-28 (defects end) |

Per-currency subtotals: EGP (A+C) original 4,000,000.00, revised
4,200,000.00, gross 3,350,000.00, % certified 79.76, claimed
180,000.00, held 143,750.00, advance outstanding 137,500.00, damages
15,000.00, net payable 2,993,750.00, paid 2,700,000.00, outstanding
293,750.00, overdue 223,750.00, not yet due 70,000.00. USD (B) stands
alone. There is no EGP+USD line anywhere on the screen, in the CSV, or
in the report.

Workload at 2027-05-15 (`expected-workload.csv`): Sara Adel carries
A+C, 1 awaiting certification (oldest waiting 14 days), 2 overdue
tranches, 1 deadline in the next 90 days (2027-05-29; C's 2028-02-28
is outside). Omar Fathy carries B, 1 draft, 0 overdue, 1 deadline
(2027-05-31). Nile Consulting (A): 1 awaiting, 1 overdue, 1 deadline.
Delta Review (B+C): 1 draft, 1 overdue (C claim 4), 1 deadline.

Due dates are certificate date + the contract's own payment-due setting
(A/C 28 days, B 14 days — from each contract, never a program default).
A tranche due exactly on the as-of date is not yet overdue.

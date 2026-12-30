# Subcontractor fixtures — hand-computed, 2 subcontractors × 3 months

Design: `docs/subcontractors-design.md`. Money is Decimal; every amount
below was computed by hand from the quantities and rates in these files
(line = quantity × rate, half-up to 2 decimals — the rounding rule written
in `subcontracts.csv`, chosen for these fixture subcontracts, not a
program default). Percentages and due rules come from each fixture
subcontract's own named settings, never from a source as defaults.

## Files

- `subcontracts.csv` — one row per subcontract: named settings (currency,
  payment-due rule and days, retention %, retention release, advance
  amount and recovery, rounding, late-payment interest agreed or not).
- `sub-items.csv` — subcontract items, subcontract rates, and the main
  BOQ item each one links to (main rate shown for reference only; it is
  never used to price the subcontractor).
- `sub-measurements.csv` — current measured quantity per item per month,
  with measurement-sheet reference. An explicit `0` is a measured zero,
  not a missing cell.
- `sub-deductions-backcharges.csv` — certification deductions (quantity
  measured but not certified, with reason) kept separate from
  back-charges (money owed back, with reason, notice date, remedial
  action).
- `main-link.csv` — the anti-double-counting link: main certified
  quantity/value per item per month beside the subcontractor's certified
  share and the own/other remainder.
- `expected-sub-claims.csv` — the six sub-claims as they must compute.
- `sub-payments.csv` — due dates, amounts paid, and status as of
  2027-04-15.
- `dirty-sub-claim.csv` — must be rejected whole, 0 imported, with all
  five errors at once (see below).

## Hand calculation

### SUB-A — Al-Noor, plaster + paint (retention 10%, advance 27,420.00)

Subcontract value: plaster 2,400 × 150.00 = 360,000.00; paint
2,400 × 78.50 = 188,400.00; total **548,400.00**. Advance 27,420.00 is
5% of that value as written in this subcontract; recovery is 10% of each
certified gross, capped at the balance.

| Claim | Measured gross | Deduction | Certified gross | Retention 10% | Advance recovery | Back-charge | Net payable |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 600×150 = 90,000.00 | — | 90,000.00 | 9,000.00 | 9,000.00 | — | **72,000.00** |
| 2 | 800×150 + 500×78.50 = 159,250.00 | 20 m² × 150 = 3,000.00 | 156,250.00 | 15,625.00 | 15,625.00 | 2,500.00 | **122,500.00** |
| 3 | 1,000×150 + 900×78.50 = 220,650.00 | — | 220,650.00 | 22,065.00 | 2,795.00 (balance cap) | — | **195,790.00** |
| **Total** | | **3,000.00** | **466,900.00** | **46,690.00 held** | **27,420.00 recovered** | **2,500.00** | **390,290.00** |

Check: 466,900.00 − 46,690.00 − 27,420.00 − 2,500.00 = 390,290.00. ✓
Advance balance after claim 3: 27,420.00 − 9,000.00 − 15,625.00 −
2,795.00 = 0.00. ✓ Certified plaster cumulative 600 + 780 + 1,000 =
2,380 m² of 2,400; paint 1,400 m² of 2,400.

### SUB-B — United Masonry (retention 5%, explicitly no advance)

Subcontract value: 320 × 980.00 = **313,600.00**.

| Claim | Measured gross | Deduction | Certified gross | Retention 5% | Back-charge | Net payable |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 80×980 = 78,400.00 | — | 78,400.00 | 3,920.00 | — | **74,480.00** |
| 2 | 120×980 = 117,600.00 | 5 m³ × 980 = 4,900.00 | 112,700.00 | 5,635.00 | 1,800.00 | **105,265.00** |
| 3 | 125×980 = 122,500.00 | — | 122,500.00 | 6,125.00 | — | **116,375.00** |
| **Total** | | **4,900.00** | **313,600.00** | **15,680.00 held** | **1,800.00** | **296,120.00** |

Check: 313,600.00 − 15,680.00 − 1,800.00 = 296,120.00. ✓ Measured
cumulative 80 + 120 + 125 = 325 m³ exceeds the 320 m³ subcontract
quantity — flagged as overrun, paid at the subcontract rate because the
certified cumulative is exactly 320 m³ after the month-2 deduction; any
re-rating is the subcontract's own written rule, never automatic.

### Combined, and the link to the main claim (no double counting)

- Subcontractors' certified gross: 466,900.00 + 313,600.00 =
  **780,500.00**. Retention held 46,690.00 + 15,680.00 = **62,370.00**.
  Advance recovered **27,420.00**. Back-charges **4,300.00**. Net
  payable 390,290.00 + 296,120.00 = **686,410.00**.
  Check: 780,500.00 − 62,370.00 − 27,420.00 − 4,300.00 = 686,410.00. ✓
- The same work inside the main claim, at main BOQ rates
  (`main-link.csv`): plaster 2,400 × 185.35 = 444,840.00; paint
  1,400 × 95.80 = 134,120.00; masonry 320 × 1,150.60 = 368,192.00;
  linked main certified total **947,152.00** (months 203,258.00 /
  324,792.00 / 419,102.00). The subcontractors' 780,500.00 is a cost
  allocation **under** that 947,152.00, never added to it. The
  difference, 166,652.00, is labelled "main value above subcontract
  cost before own costs" — not profit.
- Allocation never exceeds the main certified quantity: plaster
  subcontractor certified cumulative 2,380 ≤ main 2,400 (own/other
  remainder 20 m² in month 3); paint 1,400 = 1,400; masonry 320 = 320.

### Payments as of 2027-04-15 (`sub-payments.csv`)

- Paid: 72,000.00 + 100,000.00 + 74,480.00 + 105,265.00 =
  **351,745.00**. Outstanding: 686,410.00 − 351,745.00 =
  **334,665.00**, of which **overdue 22,500.00** (SUB-A claim 2 balance,
  due 2027-03-29, partly paid) and not yet due 312,165.00
  (195,790.00 + 116,375.00).
- SUB-B claim 2 was paid 6 days late (due 2027-03-19, paid
  2027-03-25). Neither fixture subcontract agrees late-payment
  interest, so the program shows the 6 days and no interest money.

## Dirty file — expected rejection (initial state stated)

Initial state: main claims certified months 1-3; SUB-A/SUB-B sub-claims
1-2 certified, claim 3 not certified. Schema includes notice_date,
remedial_action and back_charge_reference. Exactly five errors:
line 2 duplicate SUB-A claim 2; line 3 unknown item A-99; line 4
allocation 195+200=395 above main certified 320; line 5 empty required
rate; line 5 back-charge without reason. Imports **0**, totals unchanged.

Negative net: fixture subcontracts choose `carry_forward_excess`
(named owner setting; alternatives negative_payable /
refuse_certification, unchosen until answered) — see negative-net.csv.
Rounding digit case: rounding-line.csv. At 2027-04-15 SUB-A claim 3 due
date is not yet computable (main receipt recorded 2027-04-20).

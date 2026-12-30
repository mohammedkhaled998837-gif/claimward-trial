# Claimward — sources, verified versions, and the rules taken from them

Every rule below sits next to its source URL.
Paraphrases are ours; the linked text governs. Percentages, rates, caps,
currency and rounding are **never** taken from these sources as defaults —
they come from the user's signed contract (in SPD terms, from its
Particular Conditions of Contract, PCC). Where a source gives bracketed
guidance for filling in the PCC, that guidance is reported as guidance and
explicitly marked "not a default".

## 1. World Bank SPD Small Works — which version

The user cited: *Standard Procurement Document, Small Works, December 2019,
thedocs.worldbank.org, clauses 38–51 and 57.*

**A newer version exists.** The September 2025 document's own Revisions page
lists the chain: December 2019 → March 2021 → July 2023 → March 2025 →
**September 2025**. Claimward therefore uses the September 2025 text.

- **Version used:** *Standard Procurement Document — Request for Bids —
  Small Works (Two-Envelope Bidding Process with Rated Criteria)*,
  **September 2025** (not for contracts under projects assessed as high
  risk for SEA/SH unless otherwise agreed with the Bank).
- **Exact URL used:**
  https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt
- The SPD covers works of **admeasurement** (unit price/rate — the BOQ
  case Claimward is built for) or lump sum; lump-sum variants of the
  clauses are footnoted in the document and are not Claimward's first path.
- Structure that matters here: **Section VIII** is the General Conditions
  of Contract (GCC, clauses 1–66, not to be modified); **Section IX** is
  the Particular Conditions (PCC), where each contract fills in its own
  numbers (retention proportion, liquidated-damages rate and maximum,
  advance amount and date). That GCC/PCC split is exactly Claimward's
  "named contract setting" design: rules from the GCC, numbers from the
  user's contract.
- **Flagged, unverified:** the December 2019 text itself was not re-read
  clause by clause; the clause numbering in the September 2025 text matches
  the range the user cited (38 Correction of Defects … 51 Liquidated
  Damages, 57 Completion), but identical 2019 wording is **not** claimed.
  Also unverified: that no version newer than September 2025 exists —
  none was found when checked, which is not proof none exists.

### GCC clauses 38–51 and 57 — what each governs

Source for every row in this table:
https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt

| Clause | Governs | Rule (paraphrase) | What Claimward does with it |
|---|---|---|---|
| 38 Correction of Defects | Defects liability | Project Manager notifies defects before the end of the Defects Liability Period (length set in the PCC, running from Completion, extended while defects remain uncorrected); contractor corrects within the time in the notice. | Record defect notices with correction deadlines; retention second half depends on this period ending clean (cl. 50.2). |
| 39 Uncorrected Defects | Cost of uncorrected defects | If the contractor does not correct in time, the Project Manager assesses the cost of correction and the contractor pays that amount. | A deduction line with amount + reason, recorded like a consultant deduction — never a silent adjustment. |
| 40 Contract Price | **Measurement basis** | The BOQ contains priced items; it is used to calculate the Contract Price; the contractor is paid for the **quantity of work accomplished at the BOQ rate** for each item. | The core calculation: measured quantity × BOQ rate, per item. |
| 41 Changes in the Contract Price | **Quantity overrun / re-rating** | If the **final** quantity of an item differs from the BOQ quantity by **more than 25%**, **and** the change exceeds **1% of the Initial Contract Price**, the Project Manager adjusts the rate. Rates must not be adjusted if that would exceed the Initial Contract Price by more than 15% without the Employer's prior approval. Contractor provides a rate breakdown if asked. | Flag items crossing 25% final-quantity change; never re-rate automatically — the adjusted rate is entered by the user with its approval. Both thresholds are settings of this named rule set, shown on screen. |
| 42 Variations | **Variation orders** | Variations go into updated Programs; contractor quotes within 7 days of request (or longer period stated) before the variation is ordered; unreasonable quotation → Project Manager orders it and adjusts the Contract Price on his own forecast; urgent variation → treated as a Compensation Event; no payment for costs avoidable by early warning. Valuation: BOQ rate if the work corresponds to a BOQ item and unit cost is unchanged, otherwise new rates from the quotation. (42.7 value engineering: shared savings per PCC percentage.) | VO record with approval, quotation/rate basis stated per item (BOQ rate vs new rate), only approved VOs enter the money. |
| 43 Cash Flow Forecasts | Forecasts | With each updated Program, contractor provides an updated cash-flow forecast, per contract currency at contract exchange rates. | Out of the claim calculation; a forecast view may come later. Not a payment rule. |
| 44 Payment Certificates | **Monthly claim + certification** | Contractor submits **monthly statements of the estimated value of work executed less the cumulative amount certified previously** (44.1). Project Manager checks and certifies the amount to be paid (44.2); value of work executed is determined by the Project Manager (44.3) and comprises BOQ quantities completed (44.4) plus Variations and Compensation Events (44.5). The Project Manager **may exclude or reduce any item previously certified** in light of later information (44.6). Withholding for unperformed ES obligations (44.7), local-labour statement (44.8) or cyber-security obligations (44.9) until performed/rectified. | This is the claim engine: current = cumulative value − previously **certified**; certification can reduce earlier items, so "previous" must be certified figures that can themselves be corrected with a reason; withholding lines carry amount + cause + release condition. |
| 45 Payments | **Payment timing and deductions** | Payments are adjusted for deductions for **advance payments and retention** (45.1). Employer pays certified amounts **within 28 days** of each certificate; late payment earns interest in the next payment at the prevailing commercial-borrowing rate for each currency. Interest also on amounts increased by a later certificate or award (45.2). Payments/deductions in the currency proportions of the Contract Price unless otherwise stated (45.3). **An item with no rate entered is not paid** and is deemed covered by other rates (45.4). | Net payable = certified gross − retention − advance recovery − other recorded deductions; due date = certificate date + 28 days under this rule set (a named setting, not universal); a missing-rate BOQ row is an import error, matching 45.4. |
| 46 Compensation Events | Employer-risk events | Listed events (no site access, late drawings/instructions, adverse ground, delayed advance payment, …) increase the Contract Price and/or extend the Intended Completion Date as the Project Manager decides, on the contractor's forecast cost; no compensation to the extent early warning/cooperation was lacking. | Recorded as priced adjustments with cause; they change contract value and/or completion date (which moves the liquidated-damages start). Not auto-computed. |
| 47 Tax | Tax changes | Contract Price adjusted for tax/duty/levy changes between 28 days before bid submission and the last Completion certificate, by the change in tax payable, if not already reflected. | Adjustment line with reason if the user's contract has it; Claimward does not compute taxes. |
| 48 Currencies | Exchange rates | Payments in currencies other than the employer's-country currency (PCC) use the exchange rates stated in the contractor's Bid. | Multi-currency is a contract setting with user-entered rates; single-currency contracts never see a guessed rate. |
| 49 Price Adjustment | Fluctuation | Only if the PCC provides for it: certified amounts (before advance deduction) adjusted by a per-currency factor `Pc = Ac + Bc·Imc/Ioc` with PCC coefficients and indices; index corrections flow into the next certificate. | Optional named setting, off unless the user's contract provides it; coefficients/indices are user-entered, never defaulted. |
| 50 Retention | **Retention** | Employer retains **the proportion stated in the PCC** from each payment until Completion of the whole Works (50.1). On the Certificate of Completion, **half** the total retained is repaid; the other half when the Defects Liability Period has passed and all notified defects are certified corrected. Contractor may substitute retention money with an on-demand bank guarantee (50.2). PCC guidance (bracketed, **not a default**): retention "usually close to 5 percent and in no case exceeds 10 percent". | Retention % from the user's contract; withheld per claim on certified gross; cumulative held tracked; release half/half under this rule set, remaining balance always shown; guarantee substitution recorded if used. |
| 51 Liquidated Damages | **Delay damages** | Contractor pays liquidated damages **at the rate per day stated in the PCC** for each day the Completion Date is later than the Intended Completion Date; total **capped at the amount defined in the PCC**; employer may deduct from payments due; payment does not affect other liabilities (51.1). If the Intended Completion Date is later extended, overpaid damages are corrected in the next certificate with interest (51.2). PCC template expresses rate and maximum as percentages of the final Contract Price; bracketed guidance (**not a default**): usually 0.05–0.10% per day, total cap 5–10% of Contract Price. | Days late × contract rate, cap checked, cumulative deducted tracked so damages are never deducted twice; extension of time after deduction creates a correcting line, not an edit of history. |
| 57 Completion | Completion certificate | Contractor requests a Certificate of Completion; Project Manager issues it on deciding the whole Works is completed. (58 Taking Over: employer takes over within 7 days of the certificate.) | Completion date is a recorded event that triggers retention first-half release and stops liquidated damages. |

### Two clauses outside the cited range that the claim cannot work without

Flagged because the user's range (38–51, 57) does not include them, but
advance recovery and the final claim live there. Same source URL as above.

| Clause | Governs | Rule (paraphrase) |
|---|---|---|
| 53 Advance Payment | **Advance + recovery** | Employer pays the advance **amounts stated in the PCC by the date stated in the PCC**, against an unconditional bank guarantee equal to the advance, progressively reduced as repaid; no interest on the advance (53.1). Advance used only for equipment, plant, materials and mobilisation for this contract, evidenced by invoices (53.2). **Repaid by deducting proportionate amounts from payments otherwise due, following the schedule of completed percentages of the Works on a payment basis**; advance/repayment ignored when assessing valuations, variations, price adjustment, compensation events, bonuses or liquidated damages (53.3). PCC: "[insert amount(s)] … no later than [insert date(s)]" — no guidance percentage is given, so none may be assumed. |
| 59 Final Account | **Final claim** | Before the end of the Defects Liability Period the contractor supplies a detailed account of the total amount he considers payable; within **56 days** the Project Manager issues the Defects Liability Certificate and certifies any final payment due if the account is correct and complete, otherwise issues a schedule of corrections/additions within 56 days; if still unsatisfactory after resubmission, the Project Manager decides the amount and issues a payment certificate. |

## 2. FAR 52.232-5 — Payments under Fixed-Price Construction Contracts

- **Clause date:** May 2014, as prescribed in FAR 32.111(a)(5).
- **Exact URL:** https://www.acquisition.gov/far/52.232-5
- This is a United States federal contract clause: Government as owner,
  Contracting Officer as certifier. It is a **different rule set** from the
  World Bank SPD and must be a separately named contract setting; the two
  must never be blended silently (their retention rules contradict).

What it requires, paragraph by paragraph:

- **(a) Payment of price** — Government pays the contract price as provided
  in the contract. https://www.acquisition.gov/far/52.232-5
- **(b) Progress payments** — monthly as work proceeds (or more often if
  the Contracting Officer determines), on **estimates of work accomplished
  meeting contract quality standards, as approved by the Contracting
  Officer**. Each request must substantiate: itemization of amounts by
  element of work; amount for each subcontractor's work; total of each
  subcontract; amounts previously paid to each subcontractor; any further
  data the Contracting Officer requires. Materials delivered on site (and,
  if the contract authorizes and title is evidenced, off site) and
  preparatory work may be taken into consideration.
  https://www.acquisition.gov/far/52.232-5
- **(c) Contractor certification** — every progress-payment request carries
  the contractor's signed certification (amounts only for conforming
  performance; subcontractors/suppliers paid from previous payments and
  will be paid timely; request excludes amounts the prime intends to
  withhold from subcontractors; not final acceptance of subcontractor
  performance) — **or payment shall not be made**.
  https://www.acquisition.gov/far/52.232-5
- **(d) Refund of unearned amounts** — if a certified request included
  payment for non-conforming performance, the contractor notifies the
  Contracting Officer and owes interest on the unearned amount from the
  8th day after receipt until correction or reduction of a later request;
  **(j)** interest at the 91-day Treasury bill average bond equivalent
  rate, deducted from the next available payment.
  https://www.acquisition.gov/far/52.232-5
- **(e) Retainage** — if satisfactory progress was achieved, the Contracting
  Officer **shall authorize payment in full**; only if satisfactory
  progress was **not** made may he retain **a maximum of 10%** of the
  payment until satisfactory progress is achieved. At substantial
  completion he retains only what he considers adequate protection and
  releases the rest; on completion/acceptance of a separately priced
  building/division, payment for it is made **without retention**.
  https://www.acquisition.gov/far/52.232-5
- **(f) Title** — material/work covered by progress payments becomes
  Government property at payment, without relieving the contractor's
  responsibility or waiving the Government's rights.
  https://www.acquisition.gov/far/52.232-5
- **(g) Bond premiums** — reimbursed on request with evidence of full
  payment to the surety; retainage does not apply to that portion.
  https://www.acquisition.gov/far/52.232-5
- **(h) Final payment** — after completion and acceptance of all work,
  a properly executed voucher, and release of all claims (except stated
  excepted claims; assignee release may also be required).
  https://www.acquisition.gov/far/52.232-5
- **(i) Undefinitized work** — progress payments capped at **80%** of work
  accomplished on undefinitized contract actions (in-scope modifications,
  e.g. under the Changes clause, are not undefinitized actions).
  https://www.acquisition.gov/far/52.232-5

## 3. FAR 52.232-27 — Prompt Payment for Construction Contracts

- **Clause date:** January 2017, as prescribed in FAR 32.908(b) (inserted
  in all solicitations and contracts for construction).
- **Exact URL:** https://www.acquisition.gov/far/52.232-27
- All days are calendar days unless otherwise specified. This clause sets
  **when** money is due and what a proper invoice is; 52.232-5 sets **how
  much** progress payment is earned and retained.

What it requires:

- **Progress-payment due date:** **14 days** after the designated billing
  office receives a proper payment request (if receipt is not annotated,
  the 14th day after the request date, provided it is proper and there is
  no disagreement over quantity, quality or compliance).
  https://www.acquisition.gov/far/52.232-27
- **Retained-amount due date:** as specified in the contract, or if not
  specified **30 days after the Contracting Officer approves release**.
  https://www.acquisition.gov/far/52.232-27
- **Final-payment due date:** the later of the **30th day** after a proper
  invoice is received and the **30th day** after Government acceptance
  (for final invoices subject to settlement, acceptance is deemed on the
  settlement's effective date). https://www.acquisition.gov/far/52.232-27
- **Proper invoice contents (a)(2)(i)–(xi):** contractor name/address;
  invoice date and number; contract/order/line-item number; description
  of work; delivery and payment terms; payee name/address; contact for a
  defective invoice; for progress payments, the substantiation and
  certification required by 52.232-5; TIN and EFT information only if
  required elsewhere in the contract (correct EFT information must
  otherwise already be on file); anything else the contract requires.
  An improper invoice must be **returned within 7 days** with reasons.
  https://www.acquisition.gov/far/52.232-27
- **Interest penalty:** paid **automatically, without request**, if payment
  misses the due date and the conditions are met (proper invoice received;
  receiving documentation processed with no disagreement over quantity,
  quality, compliance or amount; final amount not subject to further
  settlement). Computed under 5 CFR Part 1315. No interest penalty where
  delay is due to disagreement or on amounts temporarily withheld/retained
  under the contract. Additional penalty if the interest penalty itself is
  not paid within 10 days and the contractor demands it in writing within
  40 days. https://www.acquisition.gov/far/52.232-27
- **Subcontractor flow-down (c):** every subcontract (including material
  suppliers) must obligate the contractor to pay the subcontractor for
  satisfactory performance **not later than 7 days** after receiving
  payment from the Government, with an interest-penalty clause at the
  Treasury rate under 41 U.S.C. 7109, flowed down to lower tiers.
  https://www.acquisition.gov/far/52.232-27
- **Retainage/withholding from subcontractors (d)–(h):** subcontracts may
  still permit agreed retainage (specified percentage, without cause, no
  interest obligation) and withholding for performance deficiencies —
  but withholding without interest penalty requires a prior **written
  notice** to the subcontractor, copy to the Contracting Officer,
  specifying **the amount, the specific causes, and the remedial actions**
  needed to receive payment (g). Withheld amounts are paid within 7 days
  of correction (or of recovery from the Government), else interest is
  owed; the prime owes the Government interest on withheld amounts from
  the 8th day after receipt until correction or reduction of a later
  request; the prime may not request Government payment of an amount
  withheld from a subcontractor until it certifies the subcontractor is
  entitled to it. https://www.acquisition.gov/far/52.232-27
- **Overpayments (l):** a contractor who becomes aware of a duplicate or
  other overpayment must remit it with a description (circumstances,
  contract/delivery-order and line-item numbers, point of contact) and
  give the Contracting Officer a copy. https://www.acquisition.gov/far/52.232-27

## 4. Where the two rule sets differ — why each contract is a named setting

| Question | World Bank SPD Small Works (Sep 2025) | FAR 52.232-5 / 52.232-27 |
|---|---|---|
| Retention | Proportion in the PCC retained from **each** payment until Completion; half released at Completion certificate, half after defects period (GCC 50). | **No retainage if progress is satisfactory** — payment in full; max 10% only if progress unsatisfactory; release at substantial completion except adequate protection (52.232-5(e)). |
| Claim rhythm | Monthly statement = value executed − cumulative previously certified; Project Manager certifies (GCC 44). | Monthly progress payments on approved estimates of work accomplished, with itemized substantiation and contractor certification (52.232-5(b)–(c)). |
| Payment due | Within **28 days** of certificate; late interest at commercial-borrowing rate (GCC 45.1). | Progress **14 days** after proper request; final later of 30/30 days; automatic interest penalty under 5 CFR 1315 (52.232-27(a)). |
| Advance | PCC amount/date, bank guarantee, proportionate deduction from payments (GCC 53). | Neither clause provides an advance; contract financing is separate (52.232-27(b)). |
| Delay damages | Rate/day and cap in PCC, deducted from payments (GCC 51). | Neither clause sets liquidated damages. |
| Final | Detailed final account before defects period ends; certified within 56 days (GCC 59). | After completion/acceptance, voucher and release of claims (52.232-5(h)). |

A contract in Claimward therefore names its rule set (for example
"World Bank SPD Small Works" or "FAR construction") and carries its own
numbers. Switching rule set on an existing contract must be an explicit,
recorded act — the arithmetic genuinely differs.

## 5. What no source here decides (the user/contract decides)

- Retention %, advance %/amount and recovery schedule, liquidated-damages
  rate and cap, currency or currencies, completion and defects-period
  dates: from the signed contract/PCC. Bracketed PCC guidance is not a
  default and Claimward must ask, not assume.
- **Rounding rule** for money: no source above specifies one. It is a
  written contract setting the user chooses and enters by name.
- How each item is measured (method of measurement, deductions for
  openings, waste allowances, etc.): from the contract's specification/
  BOQ preamble, not from these clauses.
- Tax/VAT presentation on the claim, and any country-specific law
  (including Egyptian law): **no source was checked for these**; they are
  user-decided settings until a source is added here with its URL.
- Whether materials on site are paid before incorporation: SPD GCC 44
  values BOQ quantities completed (activity schedules in lump-sum may
  show materials separately); FAR 52.232-5(b)(2) allows it if authorized.
  A contract setting, never assumed.

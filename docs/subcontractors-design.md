# Claimward — subcontractors and their claims (design)

This document covers **subcontractors and their claims**
(مستخلصات مقاولين الباطن), with a hand-computed fixture in
`fixtures/subcontractors/` (2 subcontractors × 3 months) whose figures
the program must reproduce exactly.

The user moment: the technical-office engineer who produces the main
monthly claim also certifies each subcontractor's monthly claim
(مستخلص مقاول باطن), deducts what was not executed or was defective,
back-charges what the subcontractor owes (materials, equipment, damage,
cleaning), and must answer the manager: what did we certify to each
subcontractor, what did we actually pay, what is overdue, and how much
retention are we holding — without ever counting the same work twice,
once in the main claim to the owner and again as if it were new money.

Ground rules: money is `Decimal` end to end;
rounding is a written rule the user chooses per subcontract; every rule
sits next to its source link or is a named setting the user enters;
nothing is preselected or invented; the six import/form bugs stay
absent; everything doable from the screen is undoable or correctable
from the screen with the correction visible; no new module the day
does not reach; no filler commits.

## 1. Sources — what governs subcontractor payment, and what does not

### FAR 52.232-27 — Prompt Payment for Construction Contracts (Jan 2017)

https://www.acquisition.gov/far/52.232-27 — already verified in
`docs/sources.md` §3. For a contract whose named rule set is FAR
construction, these are rules, not settings:

- **Pay the subcontractor not later than 7 days after receiving payment
  from the Government** for satisfactory performance, with an
  interest-penalty clause at the Treasury rate under 41 U.S.C. 7109,
  flowed down to lower tiers — paragraph (c), every subcontract
  including material suppliers.
  https://www.acquisition.gov/far/52.232-27
- **Agreed retainage is permitted** (specified percentage, without
  cause, no interest obligation), and withholding for performance
  deficiencies is permitted — paragraphs (d)–(f).
  https://www.acquisition.gov/far/52.232-27
- **Withholding without interest penalty requires prior written
  notice** to the subcontractor, copy to the Contracting Officer,
  specifying **the amount, the specific causes, and the remedial
  actions** needed to receive payment — paragraph (g). This is why
  every deduction and back-charge record below carries amount + cause +
  remedial action + notice date as required fields, not decoration.
  https://www.acquisition.gov/far/52.232-27
- **Withheld amounts are paid within 7 days of correction** (or of
  recovery from the Government), else interest is owed; the prime owes
  the Government interest on withheld amounts from the 8th day after
  receipt until correction or reduction of a later request; the prime
  may not request Government payment of an amount withheld from a
  subcontractor until it certifies the subcontractor is entitled to it
  — paragraphs (g)–(h). https://www.acquisition.gov/far/52.232-27
- **Substantiation:** each progress-payment request itemizes amounts by
  element of work, the amount for each subcontractor's work, the total
  of each subcontract, and amounts previously paid to each
  subcontractor — FAR 52.232-5(b), https://www.acquisition.gov/far/52.232-5
- **Contractor certification:** every request certifies subcontractors
  and suppliers were paid from previous payments and will be paid
  timely, and excludes amounts the prime intends to withhold from
  subcontractors — FAR 52.232-5(c), or payment shall not be made.
  https://www.acquisition.gov/far/52.232-5

Design consequence for FAR contracts: the subcontract payment-due rule
is fixed by the clause (7 days after Government payment received, so
the main payment receipt date is a required recorded fact), the
withholding notice fields are required, and the main claim pack gains
the subcontractor substantiation table (per subcontractor: work this
period, subcontract total, previously paid) plus the certification
wording. The program shows these; it does not let the user switch them
off on a FAR contract.

### World Bank SPD Small Works (September 2025) — silence, stated plainly

https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt
(the version in use, `docs/sources.md` §1). The GCC clauses Claimward
uses (38–51, 53, 57, 59) govern payment **to the contractor**; they do
not set subcontractor payment timing, subcontractor retention, or
back-charge mechanics. Claimward must not pretend otherwise: on an SPD
contract, every subcontractor term below is a **named setting copied
from the signed subcontract**, exactly as PCC numbers are copied from
the main contract. The one SPD rule that touches subcontractor work is
measurement: the contractor is paid for quantity accomplished at the
BOQ rate (GCC 40), and the Project Manager may reduce previously
certified items (GCC 44.6) — which is why the allocation link in §4
caps subcontractor certified quantity at the main certified quantity
and why a main-claim reduction names the subcontractor allocations it
touches.

### Egyptian practice — owner-decided, never presented as law

No Egyptian-law source has been checked (`docs/sources.md` §5 already
flags this). Common local practice — pay-when-paid wording, retention
percentages, tax withholding from subcontractor payments, guarantee
substitution, delay penalties against the subcontractor — enters
Claimward only as **named settings the user copies from the signed
subcontract**, labelled owner-decided in the UI and README. In
particular:

- A tax-withholding percentage or amount is a user-entered deduction
  line with its written basis named by the user; the program computes
  no tax and states no rate.
- "Pay when paid" is a due-rule choice the user names; the program
  records the main receipt date it depends on and shows the resulting
  due date, without asserting the clause is enforceable anywhere.
- Delay damages against a subcontractor use the subcontract's own
  rate/cap settings, same discipline as GCC 51 on the main contract:
  entered, capped, cumulative, never deducted twice, correction by
  reasoned line only.

## 2. Entities and named settings

### Subcontract (one per subcontractor per main contract)

Created from the main contract screen. Nothing preselected; empty
required fields are refused by name, all problems at once:

- Subcontractor name Arabic + English, subcontract code (unique within
  the main contract, DB-enforced), scope description.
- Currency — must be chosen; if it differs from the main contract
  currency, the exchange-rate basis is a named user-entered setting
  (no guessed rate, no silent conversion; totals per currency are
  never added together).
- Payment-due rule, chosen by name: *days after sub-claim
  certification*, *days after main-contract payment received*, or on a
  FAR contract the clause rule above (fixed, shown, not editable).
  Days count entered by the user where the rule allows it.
- Retention percent and release rule as written in the subcontract
  (e.g. half/half, all at completion, guarantee substitution allowed
  or not) — entered, shown back on every sub-claim pack.
- Advance: amount (explicit `0.00` with "no advance" stated is a
  choice, blank is an error) and recovery rule (percent of certified
  gross capped at balance, or fixed amounts per claim as entered).
- Rounding rule, written, per subcontract.
- Late-payment interest: agreed rate basis as written, or explicitly
  "not agreed — show days late only". Blank is an error.
- Delay damages rate/cap if the subcontract has them, else explicitly
  none.
- Tax withholding basis if the user records one (named, owner-decided),
  else explicitly none.
- Completion and defects-period dates when they occur (recorded
  events, like the main contract), driving retention release.

Settings are versioned like main-contract settings: correcting a
setting shows its effect on drafts; submitted and certified sub-claims
keep the frozen snapshot they were computed under.

### Subcontract items

Item code (unique within the subcontract), Arabic + English
description, unit, contract quantity, subcontract rate, and the
**main BOQ item it links to** (chosen from the main contract's items;
an item with no main link is allowed only when the user states why —
e.g. subcontractor-supplied temporary works the main BOQ does not
price — and is then excluded from the allocation cap but listed
separately in every report so it cannot hide). Subcontract value =
Σ quantity × rate, shown against any stated subcontract price the user
enters, difference named, never forced to match silently.

### Sub-claim (monthly, per subcontract)

Same state machine and sequence discipline as main claims, per
subcontract: draft → submitted → certified (→ superseded by a
corrected version), periods must not overlap, no certifying out of
order, claim numbers never reused, previous always from the previous
**certified** sub-claim. Each sub-claim records: period, measured
quantities per item with measurement-sheet references, certification
deductions, back-charges, retention withheld, advance recovery, delay
damages if any, tax withholding line if configured, net payable,
certifier name and certification date as entered, frozen snapshot at
submission and at certification (settings, rates, lines), claimed vs
certified both retrievable after certification.

Arithmetic, identical shape to the main claim so the engineer reads one
language: measured gross = Σ current measured × subcontract rate
(rounded per the subcontract's rule); certified gross = measured gross
− certification deductions; net payable = certified gross − retention
withheld − advance recovery − back-charges − delay damages this claim
− tax withholding line. Every term is shown on the pack with its
setting beside it; a term that is zero because the subcontract says so
is stated ("no advance in this subcontract"), never omitted into
ambiguity.

## 3. Deductions vs back-charges — two different things, kept apart

- **Certification deduction** (خصم اعتماد): work measured but not
  certified — defective, out of line, not yet complete. Recorded as
  item + quantity deducted + amount (quantity × subcontract rate,
  cross-checked; a qty+amount pair that does not reconcile is refused,
  same rule as main-claim deductions) + written reason + notice date +
  remedial action. Rectified work is re-measured in a later claim and
  linked back to the deduction it closes, exactly as the consultant
  deduction flow works on the main claim; the deduction record shows
  open / partly rectified / closed with quantities.
- **Back-charge** (خصم مستحقات / تحميل): money the subcontractor owes
  back — materials supplied, equipment share, damage, cleaning,
  third-party repair. Recorded as amount + written reason + notice
  date + remedial action or dispute path. A back-charge with no reason
  is refused, nothing saved. Back-charges never change certified
  quantities; they reduce net payable only, and cumulative back-charges
  per subcontract are always visible so the same damage cannot be
  charged twice — a second back-charge with the same reference is
  refused by identity.
- On a FAR contract both records carry the (g) notice fields and the
  pack prints the notice (amount, causes, remedial actions) ready to
  send, with copy-to-Contracting-Officer stated; withheld-for-deficiency
  amounts get a correction date field, and payment of a corrected
  withholding later than 7 days after correction is flagged with days
  counted, interest only per the clause basis recorded.

## 4. The link to the main claim — no double counting

The main claim is the only money claimed from the owner. A sub-claim is
a cost allocation under it. The program enforces and displays:

- **Allocation cap:** for each linked item, when cumulative
  subcontractor certified quantity across all subcontractors on that
  main item would exceed the main cumulative **certified** quantity,
  the sub-claim page warns naming both quantities (sub cumulative and
  owner certified cumulative) in Arabic and English. Certifying then
  proceeds only with the confirm checkbox and a written reason, saved
  on the claim (migration 184) and shown on the sub-claim page and in
  the contract audit history; without both it is refused naming the
  item and both quantities — nothing saved. (Fixture: plaster
  allocated 2,380 ≤ main 2,400; the dirty file's masonry 395 > 320 is
  refused without confirmation and reason.)
- **Remainder is named:** main certified − allocated = own work / other
  subcontractors / not yet allocated, shown per item per month
  (`main-link.csv` shape). A remainder is information, not an error.
- **Values are never added:** reports show main certified value and
  subcontractor certified cost in separate columns with the difference
  labelled "main value above subcontract cost before own costs" —
  never "profit", never summed into a combined gross. Cash views keep
  money in (owner payments) and money out (subcontractor payments) as
  separate lines with dates.
- **Main reduction flows down visibly:** if the consultant reduces a
  main item previously certified (GCC 44.6 route), the program names
  the subcontractor allocations on that item and the engineer records
  the corresponding sub-claim correction as a superseding version with
  reason; the program never silently rewrites a certified sub-claim.
- **FAR substantiation:** on a FAR contract the main claim pack lists
  per subcontractor the period amount, subcontract total, and
  previously paid — computed from these records, so the certification
  in 52.232-5(c) is signed over numbers the program can show.

## 5. Payment status — paid, partly paid, overdue, not yet due

- A payment record per sub-claim: amount, date, method/reference as
  entered. Partial payments accumulate; overpayment beyond net payable
  is refused naming the balance (money from nothing is the B7 class of
  bug and stays dead here too).
- Due date is derived from the subcontract's named due rule and
  recorded facts only: certification date, or main payment receipt
  date + entered days, or the FAR 7-day rule. If the fact the rule
  needs is not recorded, status reads "due date not yet computable —
  main payment receipt not recorded", never a guessed date.
- Status as of a date the user picks (default today, shown): paid /
  partly paid with balance / overdue with days / not yet due. The
  subcontractor list and the contract page carry totals: certified,
  retention held, advance balance, back-charges cumulative, paid,
  outstanding, overdue — each total the sum of the sub-claims listed
  under it, drillable to the packs.
- Late payment shows days late; interest money appears only where the
  subcontract (or the FAR clause) provides a basis the user recorded,
  computed and labelled with that basis. Fixture: SUB-B claim 2 paid
  6 days late, no interest agreed, days shown, no money invented.
- Retention release is its own claim kind per subcontract (like the
  main contract's), gated on the recorded completion/defects dates,
  capped at retention held, titled retention-release — never "final".

## 6. Screen path

Main contract → Subcontractors (مقاولين الباطن) → subcontract (settings
shown back, items, claims in sequence, totals) → sub-claim pack
(claimed/certified, deductions and back-charges with reasons, link
table to main items, payment status) → payment recording. Contract
page gains a subcontractor summary block; report screen gains
paid/outstanding/overdue by subcontractor and by month, reconciling to
the sub-claims listed. Import screens for subcontract items and
sub-measurements follow the existing import discipline: explicit
encoding choice, delimiter shown, all errors at once with line
numbers, duplicate file/claim identity rejected with totals unchanged,
empty required cell an error, all-invalid says 0 imported, foreign
Origin/Host and missing token refused with nothing saved.

## 7. Undo / correct — every action, from the screen

| Action | Correct / undo path |
|---|---|
| Create subcontract / settings | Correct settings as new version with effect on drafts shown; delete only a subcontract with no claims, naming what is lost |
| Import items / measurements | Reverse the batch (added removed, updated restored), then re-import; duplicate identity released only by reversal |
| Draft sub-claim quantities | Edit freely; cleared cell = unentered, submission requires explicit quantities or a named no-work confirmation |
| Submit | Withdraw submission back to draft with reason; submitted snapshot preserved |
| Certify | Superseding corrected version with written reason; original frozen, marked superseded, delta explicit and settled as a correcting line in the next sub-claim; later claims whose previous moved are named |
| Deduction / back-charge | Correct or withdraw before certification with reason; after certification only via superseding version; rectification linked, never edited away |
| Payment record | Correct amount/date with reason, or reverse the payment record; status recomputes, history shows both |
| Retention release | Supersede like a claim; held balance never negative |
| Allocation link change | Re-link item with reason; cap re-checked against main certified cumulative before saving |

No dead ends: the final sub-claim and the retention-release claim can
each be superseded (the main-claim dead-end bug class is a named
regression test here from the first commit), and a genuinely second
final is refused naming the supersede path.

## 8. Fixture and hand calculation

`fixtures/subcontractors/` — SUB-A plaster+paint (retention 10%,
advance 27,420.00 recovered 10% of certified gross capped) and SUB-B
masonry (retention 5%, explicitly no advance), three monthly claims
each, one certification deduction and one back-charge each in month 2,
partial payment leaving 22,500.00 overdue, one payment 6 days late
with no interest agreed. Headline numbers, computed by hand in
`fixtures/subcontractors/README.md`: certified gross 780,500.00,
retention held 62,370.00, advance recovered 27,420.00, back-charges
4,300.00, net payable 686,410.00, paid 351,745.00, outstanding
334,665.00 of which overdue 22,500.00; linked main certified value
947,152.00 with allocation never above main certified quantity. The
dirty file must import 0 with five named errors (duplicate claim,
unknown item, allocation above main certified, empty rate, back-charge
without reason).

## 9. Module impact

Subcontractors are web screens over `store` and `domain`, arithmetic
in `domain`/`money`, imports in `importing`. The subcontractor rules
sit beside their source links in the README (FAR 52.232-27 (c)–(h),
52.232-5(b)–(c); SPD silence stated; Egyptian practice labelled
owner-decided).


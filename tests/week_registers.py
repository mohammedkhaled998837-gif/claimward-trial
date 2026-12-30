"""One phase of the one-contract week, split by job; assertions unchanged."""

from decimal import Decimal

D = Decimal


class WeekRegistersPhase:
    def week_registers_phase(self, cid, claim2):
        # Material wastage in the week: theoretical 100, actual 112,
        # allowance 10% written by the user -> allowed 110, excess 2
        # valued at unit price 10 = 20; claim money above untouched.
        self.ok(
            f"/contracts/{cid}/wastage",
            {
                "reference": ["W-W1"],
                "material": ["cement"],
                "boq_code": ["A"],
                "unit": ["kg"],
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-31"],
                "theoretical_qty": ["100"],
                "actual_qty": ["112"],
                "allowance_pct": ["10"],
                "unit_price": ["10"],
            },
        )
        wastage = self.store.wastage_totals(cid)
        self.assertEqual((wastage["standing"], wastage["over"]), (1, 1))
        self.assertEqual(wastage["over_refs"], ["W-W1"])
        self.assertEqual(wastage["excess_value"], 20)

        # Variation rate build-up during the week: VR-WEEK quoted
        # 10 units at 500; labour 1x200 + material 2x100 = build-up
        # rate 400, difference 100, value at build-up 4,000. Claim
        # money above is untouched by the build-up register.
        self.ok(
            f"/contracts/{cid}/variation-rates",
            {
                "reference": ["VR-WEEK"],
                "variation": ["VO-WEEK"],
                "basis_state": ["new_rates"],
                "cause": ["unit_cost_changes"],
                "quotation_reference": ["Q-WEEK"],
                "quantity": ["10"],
                "unit": ["m2"],
                "rate": ["500"],
                "currency": ["EGP"],
            },
        )
        vr = next(r for r in self.store.list_variation_rates(cid) if r["reference"] == "VR-WEEK")
        for kind, desc, qty, unit, rate in (
            ("labour", "tilers", "1", "day", "200"),
            ("material", "tiles", "2", "m2", "100"),
        ):
            self.ok(
                f"/variation-rates/{vr['id']}/components",
                {
                    "kind": [kind],
                    "description": [desc],
                    "quantity_per_unit": [qty],
                    "unit": [unit],
                    "unit_rate": [rate],
                },
            )
        buildup = self.store.rate_buildup_totals(vr["id"])
        self.assertEqual(buildup["buildup_rate"], D("400"))
        self.assertEqual(buildup["difference"], D("100"))
        self.assertEqual(buildup["value_at_buildup"], D("4000"))
        # Daywork sheet: labour 16x250=4,000 + plant 8x600=4,800 +
        # material 10x300=3,000 = 11,800; user percentage 12.5 adds
        # 1,475; signed in time, payable 13,275.  Claim money unmoved.
        self.ok(
            f"/contracts/{cid}/dayworks",
            {
                "reference": ["DW-WEEK"],
                "instruction_date": ["2027-01-05"],
                "description": ["additional dewatering"],
                "currency": ["EGP"],
            },
        )
        instruction = self.store.list_daywork_instructions(cid)[0]
        self.ok(
            f"/daywork-instructions/{instruction['id']}/forms",
            {
                "reference": ["DS-WEEK"],
                "work_date": ["2027-01-10"],
                "percentage": ["12.5"],
                "lines": [
                    "labour | gang | hour | 16 | 250\nplant | pump | hour | 8 | 600\nmaterial | gravel | m3 | 10 | 300"
                ],
            },
        )
        sheet = self.store.list_daywork_forms(cid)[0]
        self.assertEqual(D(sheet["amount"]), D("13275"))
        self.ok(
            f"/daywork-forms/{sheet['id']}/sign",
            {"signed_date": ["2027-01-12"], "signer": ["PM office"]},
        )
        self.assertEqual(self.store.daywork_totals(cid)["EGP"]["payable"], D("13275"))
        # Rate variance in the week: final cumulative A100 B200.
        # A tender 1000 actual 850 -> margin 150 x 100 = 15,000.
        # B tender 500 actual 560 -> margin -60 x 200 = -12,000,
        # named losing. Total margin on measured 3,000; claim money
        # above is untouched.
        for code, actual in (("A", "850"), ("B", "560")):
            self.ok(
                f"/contracts/{cid}/rate-variance",
                {
                    "boq_code": [code],
                    "actual_unit_cost": [actual],
                    "as_of": ["2027-01-11"],
                    "note": ["week cost records"],
                },
            )
        variance = self.store.rate_variance_totals(cid)
        self.assertEqual(variance["recorded"], 2)
        self.assertEqual(variance["losing"], ["B"])
        self.assertEqual(variance["margin_measured"], D("3000"))
        self.assertEqual(self.summary(claim2)["net_current"], D("204500.00"))
        # Earned value in the week: PV 250,000, EV 220,000,
        # AC 200,000 -> CV 20,000, SV -30,000, CPI 1.1000,
        # SPI 0.8800; claim money above is untouched.
        self.ok(
            f"/contracts/{cid}/earned-value",
            {"month": ["2027-01"], "pv": ["250000"], "ev": ["220000"], "ac": ["200000"]},
        )
        ev = self.store.earned_value_totals(cid)
        self.assertEqual(ev["latest_month"], "2027-01")
        self.assertEqual(ev["latest_cv"], D("20000"))
        self.assertEqual(ev["latest_sv"], D("-30000"))
        self.assertEqual(ev["latest_cpi"], D("1.1000"))
        self.assertEqual(ev["latest_spi"], D("0.8800"))
        self.assertEqual(self.summary(claim2)["net_current"], D("204500.00"))

        # Preliminaries during the week: PR-W1 mobilisation fixed
        # 50,000 earned in full; PR-W2 site staff time-related
        # 200,000 over 200 days, elapsed 50 -> earned 50,000.
        # Week earned 100,000, remaining 150,000; claim money above
        # is untouched by the preliminaries register.
        self.ok(
            f"/contracts/{cid}/preliminaries",
            {
                "reference": ["PR-W1"],
                "description": ["mobilisation"],
                "kind": ["fixed"],
                "amount": ["50000"],
                "total_days": [""],
                "elapsed_days": [""],
            },
        )
        self.ok(
            f"/contracts/{cid}/preliminaries",
            {
                "reference": ["PR-W2"],
                "description": ["site staff"],
                "kind": ["time_related"],
                "amount": ["200000"],
                "total_days": ["200"],
                "elapsed_days": ["50"],
            },
        )
        prelims = self.store.preliminaries_totals(cid)
        self.assertEqual(prelims["standing"], 2)
        self.assertEqual(prelims["earned"], D("100000"))
        self.assertEqual(prelims["remaining"], D("150000"))
        self.assertEqual(prelims["fixed_earned"], D("50000"))
        self.assertEqual(prelims["time_earned"], D("50000"))

        # Receivables aging in the week: claim 1 fully paid
        # 93,500 (excluded, counted); claim 2 outstanding 48,000,
        # certificate 2027-01-10 + 28 recorded payment days = due
        # 2027-02-07, so as of 2027-03-09 it is 30 days overdue
        # and lands in the declared 1-30 bucket.
        aging = self.store.receivables_aging(cid, "2027-03-09", [30, 60])
        buckets = {b["label"]: (b["claims"], b["amount"]) for b in aging["buckets"]}
        self.assertEqual(buckets["1-30"], (1, D("48000.00")))
        self.assertEqual(buckets["not_yet_due"], (0, D("0")))
        self.assertEqual(buckets["no_due_date"], (0, D("0")))
        self.assertEqual(aging["total_outstanding"], D("48000.00"))
        self.assertEqual(aging["paid_tranches"], 1)
        self.assertEqual(aging["rows"][0]["days_overdue"], 30)

        # Tender comparison during the week: package Tiling, one
        # compliant bid 300,000 and one non-compliant 280,000; the
        # lowest compliant is 300,000 and claim money is untouched.
        for bidder, amount, compliance in (
            ("Tile Co", "300000", "compliant"),
            ("Cheap Tiles", "280000", "non_compliant"),
        ):
            self.ok(
                f"/contracts/{cid}/tender-bids",
                {
                    "package": ["Tiling"],
                    "bidder": [bidder],
                    "bid_amount": [amount],
                    "currency": ["EGP"],
                    "compliance": [compliance],
                    "validity_date": [""],
                    "notes": [""],
                },
            )
        tender = self.store.tender_bid_totals(cid)
        self.assertEqual(tender["standing"], 2)
        pkg = tender["packages"][("Tiling", "EGP")]
        self.assertEqual(pkg["lowest_overall"], "Cheap Tiles")
        self.assertEqual(pkg["lowest_compliant"], "Tile Co")
        self.assertEqual(pkg["lowest_compliant_amount"], D("300000"))

        # Insurance claim in the week: policy POL-WEEK works cover
        # 500,000 EGP deductible 5,000; claim IC-WEEK claimed 30,000,
        # recovery 12,000 recorded -> outstanding 18,000 open.
        # Claim money above is untouched by the claim register.
        self.ok(
            f"/contracts/{cid}/insurance",
            {
                "reference": ["POL-WEEK"],
                "event_kind": ["works"],
                "other_event": [""],
                "insurer": ["Nile Insurance"],
                "joint_names": ["yes"],
                "amount": ["500000"],
                "deductible": ["5000"],
                "currency": ["EGP"],
                "cover_from": ["2027-01-01"],
                "cover_to": ["2028-06-30"],
                "delivered_date": ["2026-12-28"],
                "approval_date": ["2026-12-30"],
                "start_date": ["2027-01-01"],
            },
        )
        self.ok(
            f"/contracts/{cid}/insurance-claims",
            {
                "reference": ["IC-WEEK"],
                "policy_reference": ["POL-WEEK"],
                "incident_date": ["2027-01-06"],
                "notified_date": ["2027-01-09"],
                "description": ["storm damage to formwork"],
                "claimed_amount": ["30000"],
            },
        )
        ic_week = self.store.list_insurance_claims(cid)[0]
        self.ok(
            f"/insurance-claims/{ic_week['id']}/recovery",
            {"amount": ["12000"], "recovery_date": ["2027-02-10"]},
        )
        ic_totals = self.store.insurance_claim_totals(cid)["EGP"]
        self.assertEqual(ic_totals["claimed"], D("30000"))
        self.assertEqual(ic_totals["recovered"], D("12000"))
        self.assertEqual(ic_totals["outstanding"], D("18000"))
        self.assertEqual(ic_totals["open_refs"], ["IC-WEEK"])
        # Delay damages forecast in the week: revised completion
        # is 2027-01-08 (the granted extension above was
        # cancelled), rate 1,000/day, cap 10% of 300,000 =
        # 30,000. Forecast 2027-01-18 is 10 days late, so the
        # exposure is 10,000 with 20,000 of cap headroom; claim
        # money above is untouched.
        self.ok(
            f"/contracts/{cid}/ld-forecast",
            {
                "reference": ["F-WEEK"],
                "forecast_date": ["2027-01-18"],
                "basis": ["week programme"],
            },
        )
        ld = self.store.ld_forecast_totals(cid)
        self.assertEqual(ld["revised_completion_date"], "2027-01-08")
        self.assertEqual(ld["rate_per_day"], D("1000"))
        self.assertEqual(ld["cap"], D("30000"))
        self.assertEqual(ld["worst_exposure"], D("10000"))
        self.assertEqual(ld["worst_reference"], "F-WEEK")
        # Claim calendar in the week: January period end
        # 2027-01-31, user-entered 7/14/28 days -> submission due
        # 2027-02-07, certification due 2027-02-21, payment due
        # 2027-03-21. Submitted and certified on their due dates
        # (0 late), payment not yet actual; as of 2027-03-09
        # nothing overdue and claim money untouched.
        self.ok(
            f"/contracts/{cid}/claim-calendar",
            {
                "month": ["2027-01"],
                "period_end": ["2027-01-31"],
                "submission_days": ["7"],
                "certification_days": ["14"],
                "payment_days": ["28"],
                "actual_submitted": ["2027-02-07"],
                "actual_certified": ["2027-02-21"],
                "actual_paid": [""],
            },
        )
        calendar = self.store.claim_calendar_totals(cid, "2027-03-09")
        self.assertEqual(calendar["standing"], 1)
        self.assertEqual(calendar["overdue"], [])
        self.assertEqual(calendar["next_due"], ("2027-01", "payment", "2027-03-21"))
        week_row = self.store.list_claim_calendar(cid)[0]
        self.assertEqual(week_row["submission_late_days"], 0)
        self.assertEqual(week_row["certification_late_days"], 0)
        self.assertIsNone(week_row["payment_late_days"])
        # Cost codes in the week: CC-WEEK budget 250,000, actual
        # 180,000, open committed 40,000 -> forecast 220,000,
        # variance 30,000, 88.00% of budget; claim money untouched.
        self.ok(
            f"/contracts/{cid}/cost-codes",
            {
                "code": ["CC-WEEK"],
                "description": ["week concrete"],
                "budget": ["250000"],
                "actual": ["180000"],
                "committed": ["40000"],
            },
        )
        cc = self.store.cost_code_totals(cid)
        self.assertEqual(cc["budget"], D("250000"))
        self.assertEqual(cc["actual"], D("180000"))
        self.assertEqual(cc["committed"], D("40000"))
        self.assertEqual(cc["forecast"], D("220000"))
        self.assertEqual(cc["variance"], D("30000"))
        self.assertEqual(cc["over_budget_codes"], [])
        # Long-lead procurement in the week: required on site
        # 2027-03-01, lead 4 weeks written by the engineer, ordered
        # 2027-01-15 -> expected arrival 2027-02-12, float 17 days,
        # latest order date 2027-02-01; claim money untouched.
        self.ok(
            f"/contracts/{cid}/procurement",
            {
                "reference": ["LL-WEEK"],
                "item": ["Chillers"],
                "supplier": ["Cool Co"],
                "required_on_site": ["2027-03-01"],
                "lead_weeks": ["4"],
                "order_date": ["2027-01-15"],
                "delivered_on": [""],
            },
        )
        procurement = self.store.procurement_totals(cid, "2027-03-09")
        self.assertEqual(procurement["standing"], 1)
        self.assertEqual(procurement["ordered"], 1)
        self.assertEqual(procurement["late_arrival"], [])
        self.assertEqual(procurement["overdue_to_order"], [])
        week_item = self.store.list_procurement(cid)[0]
        self.assertEqual(week_item["expected_arrival"], "2027-02-12")
        self.assertEqual(week_item["float_days"], 17)
        self.assertEqual(week_item["latest_order_date"], "2027-02-01")
        self.assertEqual(self.summary(claim2)["net_current"], D("204500.00"))
        # Document transmittal during the week: TR-WEEK sent
        # 2027-01-06 with a written 5-day acknowledgement period is
        # due 2027-01-11 and acknowledged 2027-01-08 on time; claim
        # money is untouched.
        self.ok(
            f"/contracts/{cid}/transmittals",
            {
                "reference": ["TR-WEEK"],
                "subject": ["Shop drawings"],
                "recipient": ["Consultant"],
                "sent_date": ["2027-01-06"],
                "ack_days": ["5"],
                "notes": [""],
            },
        )
        tr_week = next(r for r in self.store.list_transmittals(cid) if r["reference"] == "TR-WEEK")
        self.assertEqual(tr_week["ack_due_date"], "2027-01-11")
        self.ok(
            f"/transmittals/{tr_week['id']}/acknowledge",
            {"ack_date": ["2027-01-08"], "ack_by": ["Consultant office"]},
        )
        transmittals = self.store.transmittal_totals(cid, "2027-01-12")
        self.assertEqual(transmittals["standing"], 1)
        self.assertEqual(transmittals["acknowledged"], 1)
        self.assertEqual(transmittals["overdue"], 0)

        # Payment certificate register for the week: claim 1 claimed
        # and certified 93,500, claim 2 claimed and certified
        # 204,500 (the week deduction was deleted before
        # certification), so claimed = certified = 298,000 and the
        # variance is 0 with nothing pending.
        register = self.store.certificate_register(cid)
        self.assertEqual(register["totals"]["certified_claims"], 2)
        self.assertEqual(register["totals"]["claimed_net"], D("298000.00"))
        self.assertEqual(register["totals"]["certified_net"], D("298000.00"))
        self.assertEqual(register["totals"]["variance"], D("0.00"))
        self.assertEqual(register["totals"]["pending_claimed_net"], D("0"))

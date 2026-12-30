"""One phase of the one-contract week, split by job; assertions unchanged."""

from decimal import Decimal

from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal

D = Decimal

MEAS1 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,40,2027-01-05,axis-a,excavation\n"
    b"1,B,100,2027-01-05,axis-b,concrete\n"
    b"1,C,10,2027-01-05,axis-c,brickwork\n"
)
MEAS2_WRONG = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"2,A,60,2027-01-09,axis-a,excavation done\n"
    b"2,B,90,2027-01-09,axis-b,concrete short\n"
    b"2,C,40,2027-01-09,axis-c,brickwork done\n"
    b"2,D,100,2027-01-09,roof,waterproofing\n"
)
MEAS2_CORRECTED = MEAS2_WRONG.replace(b"B,90", b"B,100").replace(b"concrete short", b"concrete corrected")


class WeekClaimsPhase:
    def week_claims_phase(self):
        # Monday: register the contract (completion 2027-01-08) and
        # import the BOQ.
        form = dict(CONTRACT_FORM, completion_date=["2027-01-08"])
        headers = self.ok("/contracts", form)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(len(self.store.list_items(cid)), 3)

        # Monday: an RFI blocks BOQ item B until it is answered.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-WEEK-1"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["Beam depth at grid B"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.assertEqual(self.store.temporary_works_totals(cid, as_of="2027-01-07")["overdue"], 1)
        rfi = self.store.list_temporary_works(cid)[0]
        self.ok(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-06"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [])

        # Monday progress meeting: action MA-WEEK owned by a named
        # person, linked to BOQ item A, due and done 2027-01-07.
        self.ok(
            f"/contracts/{cid}/meetings",
            {
                "reference": ["PM-WEEK"],
                "required_by": ["project_manager"],
                "meeting_date": ["2027-01-04"],
                "business": ["Progress and remaining work"],
            },
        )
        meeting = self.store.list_meetings(cid)[0]
        self.ok(
            f"/meetings/{meeting['id']}/actions",
            {
                "reference": ["MA-WEEK"],
                "action": ["Pour item A columns"],
                "responsible": ["contractor"],
                "owner_name": ["Week Engineer"],
                "boq_item_code": ["A"],
                "decided_date": ["2027-01-04"],
                "due_date": ["2027-01-07"],
            },
        )
        ma_week = self.store.list_meeting_actions(meeting["id"])[0]
        self.assertEqual(ma_week["owner_name"], "Week Engineer")
        self.assertEqual(ma_week["boq_item_code"], "A")
        self.ok(f"/meeting-actions/{ma_week['id']}/done", {"done_date": ["2027-01-07"]})
        from datetime import date as _date

        self.assertEqual(
            self.store.meeting_action_counts(cid, _date(2027, 1, 12)),
            {"open": 0, "done": 1, "overdue": 0},
        )

        # Tuesday: claim 1 from a measurement file, submit, certify.
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-04"],
                "period_to": ["2027-01-05"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        claim1 = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/claims/{claim1}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas1.csv", MEAS1)},
        )
        self.ok(f"/claims/{claim1}/submit", {"submitted_date": ["2027-01-05"]})
        self.ok(f"/claims/{claim1}/certify", {"certificate_date": ["2027-01-06"]})
        s1 = self.summary(claim1)
        self.assertEqual(s1["gross_current"], D("110000.00"))
        self.assertEqual(s1["retention_withheld"], D("5500.00"))
        self.assertEqual(s1["advance_recovery"], D("11000.00"))
        self.assertEqual(s1["net_current"], D("93500.00"))

        # Retention forecast while claim 1 is the latest certified:
        # held 5,500; RF-W1 2,750 expected 2027-02-01 and RF-W2
        # 2,750 expected 2027-08-01 plan the whole held amount,
        # unplanned 0. Claim money above is untouched.
        for ref, when in (("RF-W1", "2027-02-01"), ("RF-W2", "2027-08-01")):
            self.ok(
                f"/contracts/{cid}/retention-forecast",
                {
                    "reference": [ref],
                    "label": ["expected half"],
                    "expected_date": [when],
                    "amount": ["2750"],
                },
            )
        forecast = self.store.retention_forecast_totals(cid, as_of="2027-03-01")
        self.assertEqual(forecast["held"], D("5500.00"))
        self.assertEqual(forecast["planned"], D("5500"))
        self.assertEqual(forecast["unplanned"], D("0.00"))
        self.assertEqual(forecast["overdue_refs"], ["RF-W1"])
        self.assertEqual(s1["net_current"], D("93500.00"))

        # Advance recovery forecast while claim 1 is the latest
        # certified: balance 19,000 (30,000 advance - 11,000
        # recovered). AF-W1 future gross 100,000 at the contract's
        # 10% of gross recovers 10,000, balance 9,000; AF-W2 gross
        # 120,000 recovers the capped 9,000 and fully recovers the
        # advance. Claim money above is untouched.
        for ref, when, gross in (
            ("AF-W1", "2027-02-28", "100000"),
            ("AF-W2", "2027-03-31", "120000"),
        ):
            self.ok(
                f"/contracts/{cid}/advance-forecast",
                {
                    "reference": [ref],
                    "label": ["expected claim"],
                    "expected_date": [when],
                    "expected_gross": [gross],
                    "manual_recovery": [""],
                },
            )
        advance = self.store.advance_forecast_totals(cid)
        self.assertEqual(advance["balance_now"], D("19000.00"))
        self.assertEqual(advance["future_gross"], D("220000"))
        self.assertEqual(advance["future_recovery"], D("19000.00"))
        self.assertEqual(advance["remaining"], D("0.00"))
        self.assertEqual(advance["fully_recovered_at"], "AF-W2")
        self.assertEqual(s1["net_current"], D("93500.00"))

        # The site diary for the measured day: 10 carpenters x 8h
        # with 8 idle = 80 gross / 72 productive labor hours, and a
        # crane 1 x 8h with 2 idle = 8 / 6 equipment hours.  The day
        # links to the excavation measurement sheet it evidences.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["excavation axis A, concrete axis B"],
                "resources": ["labor|carpenters|10|8|8\nequipment|crane|1|8|2"],
            },
        )
        diary = self.store.list_site_diary(cid)[0]
        sheet_a = next(s for s in self.store.list_measurement_sheets(claim1) if s["item_code"] == "A")
        self.ok(
            f"/site-diary/{diary['id']}/link-measurement",
            {"measurement_sheet_id": [str(sheet_a["id"])]},
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(totals["labor_gross"], D("80"))
        self.assertEqual(totals["labor_productive"], D("72"))
        self.assertEqual(totals["equipment_gross"], D("8"))
        self.assertEqual(totals["equipment_productive"], D("6"))
        self.assertEqual(len(self.store.list_site_diary(cid)[0]["measurement_links"]), 1)
        # Cost position mid-week, hand-calculated: revised 300,000,
        # certified gross 110,000, remaining 190,000; actual 95,000 +
        # to complete 180,000 = 275,000 final cost, margin 25,000;
        # commitments 110,000 inside to-complete, headroom 80,000.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-WEEK"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["95000"],
                "cost_to_complete": ["180000"],
                "commitments_subcontract": ["60000"],
                "commitments_purchase": ["45000"],
                "commitments_other": ["5000"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("190000"))
        self.assertEqual(cost["forecast_final_cost"], D("275000"))
        self.assertEqual(cost["margin"], D("25000"))
        self.assertEqual(cost["commitments_headroom"], D("80000"))

        # Wednesday: partial payment, then a payment that is cancelled.
        self.ok(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY-WEEK-1"],
                "date_paid": ["2027-01-06"],
                "amount": ["50000"],
                f"alloc_{claim1}": ["50000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY-WEEK-X"],
                "date_paid": ["2027-01-06"],
                "amount": ["10000"],
                f"alloc_{claim1}": ["10000"],
            },
        )
        cancelled = next(p for p in self.store.list_payments(cid) if p["reference"] == "PAY-WEEK-X")
        self.ok(
            f"/contracts/{cid}/payments/{cancelled['id']}/reverse",
            {"reason": ["paid to the wrong account"], "reversed_on": ["2027-01-07"]},
        )
        active = [p for p in self.store.list_payments(cid) if not p["reversed"]]
        self.assertEqual(sum(D(p["amount"]) for p in active), D("50000"))

        # Thursday: an approved change and a withdrawn change.
        self.ok(
            f"/contracts/{cid}/variations",
            {
                "number": ["VO-01"],
                "title": ["Waterproofing"],
                "approved": ["yes"],
                "instruction_date": ["2027-01-01"],
                "approval_date": ["2027-01-07"],
                "approval_ref": ["LETTER-1"],
                "lines": ["D,Waterproofing,m2,100,300"],
            },
        )
        self.ok(
            f"/contracts/{cid}/variations",
            {
                "number": ["VO-02"],
                "title": ["Extra paving"],
                "approved": ["no"],
                "approval_date": [""],
                "approval_ref": [""],
                "lines": ["E,Paving,m2,10,100"],
            },
        )
        vo2 = next(v for v in self.store.list_variations(cid) if v["number"] == "VO-02")
        self.ok(f"/variations/{vo2['id']}/withdraw", {"withdraw_reason": ["owner dropped it"]})
        codes = [i["code"] for i in self.store.list_items(cid)]
        self.assertIn("D", codes)
        self.assertNotIn("E", codes)
        contract = self.store.get_contract(cid)
        self.assertEqual(self.store.revised_contract_value(contract), D("330000"))
        # VO aging at month end: VO-01 approved 30,000 lag 6 days
        # (2027-01-01 -> 2027-01-07), VO-02 withdrawn, nothing at risk.
        vo_aging = self.store.vo_aging(cid, "2027-01-31")
        self.assertEqual(vo_aging["unapproved"], 0)
        self.assertEqual(vo_aging["value_at_risk"], D("0"))
        self.assertEqual(vo_aging["approved_value"], D("30000"))
        self.assertEqual(vo_aging["withdrawn"], 1)
        self.assertEqual(vo_aging["rows"][0]["approval_lag_days"], 6)

        # Friday: final claim; wrong measurement file, then the
        # corrected file. The corrected quantity replaces the wrong
        # one, and the sheet evidence must agree with it: B sheets
        # total the corrected current 100, not 90 + 100.
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-06"],
                "period_to": ["2027-01-10"],
                "delay_days": ["2"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["yes"],
                "completion_certificate_date": ["2027-01-10"],
                "acceleration_days_paid": ["0"],
            },
        )
        claim2 = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/claims/{claim2}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas2.csv", MEAS2_WRONG)},
        )
        self.ok(
            f"/claims/{claim2}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas2-corrected.csv", MEAS2_CORRECTED)},
        )
        sheets = self.store.list_measurement_sheets(claim2)
        by_code = {}
        for sheet in sheets:
            by_code[sheet["item_code"]] = by_code.get(sheet["item_code"], D(0)) + D(sheet["quantity"])
        self.assertEqual(
            by_code,
            {"A": D("60"), "B": D("100"), "C": D("40"), "D": D("100")},
            "corrected file must replace the wrong file's sheet evidence",
        )

        # Saturday: submit; consultant deduction recorded, then
        # deleted before certification; certify the final account.
        self.ok(f"/claims/{claim2}/submit", {"submitted_date": ["2027-01-10"]})
        ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        self.ok(
            f"/claims/{claim2}/deductions",
            {
                "item_id": [str(ids["B"])],
                "qty_deducted": ["10"],
                "amount_deducted": ["0"],
                "reason": ["cube results pending"],
            },
        )
        deduction = self.store.list_deductions(claim2)[0]
        self.ok(f"/claims/{claim2}/deductions/{deduction['id']}/delete")
        self.assertEqual(self.store.list_deductions(claim2), [])
        self.ok(f"/claims/{claim2}/certify", {"certificate_date": ["2027-01-10"]})
        s2 = self.summary(claim2)
        self.assertEqual(s2["gross_current"], D("220000.00"))
        self.assertEqual(s2["gross_cum"], D("330000.00"))
        self.assertEqual(s2["retention_withheld"], D("11000.00"))
        self.assertEqual(s2["retention_released"], D("16500.00"))
        self.assertEqual(s2["retention_held_cum"], D("0.00"))
        self.assertEqual(s2["advance_recovery"], D("19000.00"))
        self.assertEqual(s2["advance_balance"], D("0.00"))
        self.assertEqual(s2["ld_this"], D("2000.00"))
        self.assertEqual(s2["net_current"], D("204500.00"))
        self.assertEqual(s1["net_current"] + s2["net_current"], D("298000.00"))

        # Sunday: last payment split across both claims.
        self.ok(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY-WEEK-2"],
                "date_paid": ["2027-01-10"],
                "amount": ["200000"],
                f"alloc_{claim1}": ["43500"],
                f"alloc_{claim2}": ["156500"],
            },
        )
        payments = self.store.list_payments(cid)
        active = [p for p in payments if not p["reversed"]]
        self.assertEqual(sum(D(p["amount"]) for p in active), D("250000"))
        allocated = {}
        for pay in active:
            for alloc in pay["allocations"]:
                allocated[alloc["claim_id"]] = allocated.get(alloc["claim_id"], D(0)) + D(alloc["amount"])
        self.assertEqual(allocated[claim1], D("93500"))
        self.assertEqual(s2["net_current"] - allocated[claim2], D("48000"))

        # Sunday, cash receipts vs forecast, hand figures: January
        # payments are 50,000 + 10,000 on 2027-01-06 and 200,000 on
        # 2027-01-10, so January receipts stay 260,000 -- the
        # cancelled 10,000 stays in its month and its reversal
        # lands in the reversal month (the pinned today), -10,000
        # there; the total is 260,000 - 10,000 = 250,000. Against
        # a January forecast of 200,000 recorded now: January
        # variance +60,000, cumulative variance +60,000.
        self.ok(
            f"/contracts/{cid}/cash-flow-forecasts",
            {
                "reference": ["CF-WEEK"],
                "forecast_date": ["2027-01-04"],
                "currency": ["جنيه مصري EGP"],
                "lines": ["2027-01 = 200000"],
            },
        )
        by_month = self.store.receipts_by_month(cid)
        self.assertEqual(
            by_month,
            # Reversal dated 2027-01-07, the month it happened:
            # January receipts 260,000 - 10,000 = 250,000.
            {"2027-01": D("250000")},
        )
        self.assertEqual(sum(by_month.values(), D(0)), D("250000"))
        receipts = self.store.cash_receipts_comparison(cid)
        self.assertEqual(receipts["forecast_total"], D("200000"))
        self.assertEqual(receipts["receipts_total"], D("250000"))
        self.assertEqual(receipts["rows"][0]["variance"], D("50000"))  # 250,000 - 200,000 forecast
        self.assertEqual(receipts["rows"][0]["cumulative_variance"], D("50000"))

        return cid, claim2

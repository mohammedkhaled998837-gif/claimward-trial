"""One phase of the one-contract week, split by job; assertions unchanged."""

from datetime import date
from decimal import Decimal

D = Decimal


class WeekSitePhase:
    def week_site_phase(self, cid, claim2):
        # Sunday, purchasing: order waterproofing material, partial
        # delivery, supplier invoice. Hand calc: 100 x 250 = 25,000
        # ordered, 60 received and invoiced at 250 -> payable 15,000,
        # 40 still to deliver, due 2027-01-09 + 14 user terms days
        # = 2027-01-23. Supplier payable is not claim money.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-WEEK"],
                "supplier": ["material supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["waterproofing material"],
                "unit": ["roll"],
                "qty_ordered": ["100"],
                "unit_price": ["250"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-WEEK"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-WEEK"],
                "invoiced_on": ["2027-01-09"],
                f"qty_{line_id}": ["60"],
                f"price_{line_id}": ["250"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("25000"))
        self.assertEqual(match["payable_total"], D("15000"))
        self.assertEqual(match["invoices"][0]["due_on"], "2027-01-23")
        self.assertEqual(match["lines"][0]["still_to_deliver"], D("40"))

        # The final account on screen and in CSV carries the same end.
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim2}")
        self.assertEqual(status, 200)
        self.assertIn("204,500.00", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim2}/export.csv")
        self.assertEqual(status, 200)
        self.assertIn("330000", payload.decode("utf-8-sig"))

        # The performance bond (5% of 300,000 = 15,000, written by
        # hand) expires 2027-02-01; judged at 2027-01-10 with a
        # 30-day horizon the user entered, expiry is 22 days away and
        # the whole 15,000 is due within the horizon. The claim
        # deadline 2027-03-03 is copied from the bond wording.
        self.ok(
            f"/contracts/{cid}/securities",
            {
                "reference": ["BG-WEEK"],
                "kind": ["performance"],
                "form_kind": ["bank_guarantee"],
                "issuer": ["Bank Week"],
                "amount": ["15000"],
                "currency": ["جنيه مصري EGP"],
                "issue_date": ["2027-01-04"],
                "expiry_date": ["2027-02-01"],
                "provided_date": ["2027-01-04"],
                "loa_deadline_date": ["2027-01-04"],
            },
        )
        bond = self.store.list_securities(cid)[0]
        self.ok(
            f"/contracts/{cid}/bonds/deadline",
            {
                "kind": ["performance"],
                "bond_id": [str(bond["id"])],
                "claim_deadline": ["2027-03-03"],
                "reason": ["copied from the bond wording"],
            },
        )
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/bonds?as_of=2027-01-10&within_days=30")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("15,000", payload.decode())
        self.assertIn("expiry due within horizon", payload.decode())

        # Materials for the next phase are recorded, then cancelled
        # with a reason: the claim position returns to zero and the
        # record stays in history (materials enter a claim only
        # while standing on site).
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-WEEK"],
                "name": ["طوب Bricks"],
                "boq_code": ["C"],
                "unit": ["m2"],
                "delivered_qty": ["10"],
                "installed_qty": ["0"],
                "unit_value": ["1000"],
                "contract_pct": ["50"],
                "recorded_on": ["2027-01-10"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("5000.00"))
        mat = self.store.list_materials(cid)[0]
        self.ok(f"/materials/{mat['id']}/cancel", {"reason": ["returned to supplier"]})
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))

        # Plant hire during the week: loader on 2027-01-04, off
        # 2027-01-06 inclusive 3 days, idle 1, working 2,
        # 2x2,000 + 1x500 = 4,500.00 hire cost; claim money above
        # is unchanged by the hire register.
        self.ok(
            f"/contracts/{cid}/plant-hire",
            {
                "reference": ["LD-WEEK"],
                "plant_name": ["لودر Loader"],
                "hirer": ["Plant Co"],
                "on_hire": ["2027-01-04"],
                "off_hire": ["2027-01-06"],
                "as_of": ["2027-01-06"],
                "idle_days": ["1"],
                "daily_rate": ["2000"],
                "idle_daily_rate": ["500"],
            },
        )
        hire = self.store.plant_hire_totals(cid)
        self.assertEqual(hire["hire_days"], 3)
        self.assertEqual(hire["working_days"], 2)
        self.assertEqual(hire["cost"], D("4500.00"))
        # Snagging walk before handover: two snags by location and
        # party, one closed after reinspection, one failed and back
        # open. Claim money above is untouched by the punch list.
        for ref, loc, party, due in (
            ("SN-W1", "Lobby", "painting subcontractor", "2027-01-12"),
            ("SN-W2", "Roof", "waterproofing subcontractor", "2027-01-09"),
        ):
            self.ok(
                f"/contracts/{cid}/snagging",
                {
                    "reference": [ref],
                    "location": [loc],
                    "description": [f"snag {ref}"],
                    "responsible_party": [party],
                    "raised_date": ["2027-01-08"],
                    "due_date": [due],
                },
            )
        snags = {s["number"]: s for s in self.store.list_snags(cid)}
        self.ok(f"/snags/{snags['SN-W1']['id']}/ready", {"ready_date": ["2027-01-10"]})
        self.ok(
            f"/snags/{snags['SN-W1']['id']}/reinspect",
            {"outcome": ["pass"], "reinspection_date": ["2027-01-10"], "reinspector": ["consultant"]},
        )
        self.ok(f"/snags/{snags['SN-W2']['id']}/ready", {"ready_date": ["2027-01-10"]})
        self.ok(
            f"/snags/{snags['SN-W2']['id']}/reinspect",
            {
                "outcome": ["fail"],
                "reinspection_date": ["2027-01-10"],
                "reinspector": ["consultant"],
                "reason": ["still ponding"],
            },
        )
        # The measurement book behind the final quantities:
        # A 25x2x1x2 = 100 and B 10x2x0.5x20 = 200, exactly the
        # final cumulative and BOQ quantities, difference 0.
        for ref, code, dims in (
            ("MB-W1", "A", ("25", "2", "1", "2")),
            ("MB-W2", "B", ("10", "2", "0.5", "20")),
        ):
            self.ok(
                f"/contracts/{cid}/measure-book",
                {
                    "reference": [ref],
                    "item_code": [code],
                    "kind": ["add"],
                    "location": ["axis"],
                    "sketch_ref": [f"SK-{ref}"],
                    "measured_on": ["2027-01-09"],
                    "measured_by": ["site engineer"],
                    "length": [dims[0]],
                    "width": [dims[1]],
                    "depth": [dims[2]],
                    "count": [dims[3]],
                },
            )
        book = {row["code"]: row for row in self.store.measure_book_check(cid)}
        self.assertEqual(book["A"]["book_qty"], D("100"))
        self.assertEqual(book["A"]["claim_qty"], D("100"))
        self.assertEqual(book["A"]["difference"], D("0"))
        self.assertEqual(book["B"]["book_qty"], D("200"))
        self.assertEqual(book["B"]["difference"], D("0"))

        totals = self.store.snag_totals(cid, date(2027, 1, 11))
        self.assertEqual((totals["open"], totals["closed"], totals["overdue"]), (1, 1, 1))
        self.assertEqual(totals["by_location"], {"Roof": 1})
        self.assertEqual(self.store.open_defect_notices(cid), [])

        # Next-claim forecast: restore the bricks and the only
        # uncertified value is their 5,000 on-site position (all
        # work is certified in the final claim); at the entered
        # 90% the expected certified gross is 4,500.  Cancelling
        # again returns the forecast to zero.
        self.ok(f"/materials/{mat['id']}/restore", {"reason": ["back on site"]})
        forecast = self.store.next_claim_forecast(cid, "90")
        self.assertEqual(forecast["uncertified_work"], D("0.00"))
        self.assertEqual(forecast["materials_delta"], D("5000.00"))
        self.assertEqual(forecast["forecast_gross"], D("5000.00"))
        self.assertEqual(forecast["expected_certified_gross"], D("4500.00"))
        self.ok(f"/materials/{mat['id']}/cancel", {"reason": ["returned to supplier"]})
        self.assertEqual(self.store.next_claim_forecast(cid, "90")["forecast_gross"], D("0.00"))

        # Monthly progress for January: planned 40% of the revised
        # 330,000 = 132,000 planned value; the final claim certified
        # cumulative 330,000 with period to 2027-01-10, so actual is
        # 100.00%, variance +60.00 points and +198,000 value. The
        # claim money above is unchanged by the progress table.
        self.ok(
            f"/contracts/{cid}/program-reports/progress",
            {"month": ["2027-01"], "planned_percent": ["40"]},
        )
        progress = self.store.monthly_progress(cid)
        self.assertEqual(len(progress), 1)
        self.assertEqual(progress[0]["planned_value"], D("132000"))
        self.assertEqual(progress[0]["certified_value"], D("330000"))
        self.assertEqual(progress[0]["actual_percent"], D("100.00"))
        self.assertEqual(progress[0]["variance_points"], D("60.00"))
        self.assertEqual(progress[0]["variance_value"], D("198000"))

        # Subcontractor payment statement: item on A at 800, qty 50
        # -> 40,000.00 measured; retention 5% entered = 2,000.00;
        # back-charge 1,500.00; net 36,500.00; pay 10,000.00;
        # balance due 26,500.00; certified 2027-01-10 + 7 entered
        # days = due 2027-01-17. Main claim money is unchanged.
        headers = self.ok(
            f"/contracts/{cid}/subcontractors",
            {
                "code": ["SUB-WEEK"],
                "name_ar": ["مقاول باطن الأسبوع"],
                "name_en": ["SUB-WEEK"],
                "scope_ar": ["حفر"],
                "scope_en": ["excavation"],
                "currency": ["EGP"],
                "due_rule": ["after_certification"],
                "due_days": ["7"],
                "retention_pct": ["5"],
                "retention_release": ["as written in subcontract"],
                "advance_amount": ["0"],
                "advance_recovery_pct": ["0"],
                "rounding_rule": ["line_half_up_2"],
                "interest_basis": ["Not agreed - show days late only"],
                "delay_damages": ["None - explicitly none"],
                "tax_withholding": ["None - explicitly none"],
                "stated_price": ["80000"],
                "completion_date": ["2027-01-08"],
                "defects_end_date": ["2028-01-08"],
                "negative_net_rule": ["carry_forward_excess"],
                "tax_pct": ["0"],
                "delay_damages_amount": ["0"],
            },
        )
        sub_id = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/subcontractors/{sub_id}/items",
            {
                "code": ["W-01"],
                "description_ar": ["حفر"],
                "description_en": ["excavation"],
                "unit": ["m3"],
                "contract_qty": ["100"],
                "rate": ["800"],
                "main_item_code": ["A"],
            },
        )
        headers = self.ok(
            f"/subcontractors/{sub_id}/claims",
            {"period_from": ["2027-01-04"], "period_to": ["2027-01-10"]},
        )
        sub_claim = int(headers["Location"].rsplit("/", 1)[1])
        sub_item = self.store.list_sub_items(sub_id)[0]["id"]
        self.ok(f"/subclaims/{sub_claim}/quantities", {f"qty_{sub_item}": ["50"], f"sheet_{sub_item}": ["MS-W1"]})
        self.ok(
            f"/subclaims/{sub_claim}/deductions",
            {
                "kind": ["back_charge"],
                "item_code": [""],
                "qty": ["0"],
                "amount": ["1500.00"],
                "reason": ["Shared crane"],
                "notice_date": ["2027-01-09"],
                "remedial_action": ["Pay share"],
                "reference": ["BC-WEEK"],
            },
        )
        self.ok(f"/subclaims/{sub_claim}/submit", {})
        self.ok(
            f"/subclaims/{sub_claim}/certify",
            {"certified_date": ["2027-01-10"], "main_received_date": [""], "certifier": ["مهندس"]},
        )
        self.ok(
            f"/subclaims/{sub_claim}/payments",
            {"amount": ["10000.00"], "paid_date": ["2027-01-12"], "reference": ["PAY-WEEK"]},
        )
        status, _, payload, _ = self.app.handle("GET", f"/subclaims/{sub_claim}/statement.csv")
        self.assertEqual(status, 200, payload.decode())
        statement = payload.decode()
        for figure in ("net_payable,36500.00", "balance_due,26500.00", "due_date,2027-01-17", "BC-WEEK"):
            self.assertIn(figure, statement)
        self.assertEqual(self.summary(claim2)["net_current"], D("204500.00"))
        # Extension of time: delay event EV-W1, claimed 14, assessed
        # 10, granted 7 moves completion 2027-01-08 -> 2027-01-15.
        # Cancelling returns the revised date to 2027-01-08.
        self.ok(
            f"/contracts/{cid}/claim-events",
            {"number": ["EV-W1"], "event_start": ["2026-12-20"], "event_end": ["2027-01-02"]},
        )
        self.ok(
            f"/contracts/{cid}/extensions",
            {
                "reference": ["EOT-W1"],
                "decision_date": ["2027-01-05"],
                "cause_kind": ["compensation_event"],
                "new_intended_date": ["2027-01-15"],
                "reason": ["PM decision on EV-W1"],
                "delay_event_number": ["EV-W1"],
                "days_claimed": ["14"],
                "days_assessed": ["10"],
                "days_granted": ["7"],
            },
        )
        eot = self.store.eot_totals(cid)
        self.assertEqual(
            (eot["days_claimed"], eot["days_assessed"], eot["days_granted"]),
            (14, 10, 7),
        )
        self.assertEqual(eot["revised_completion_date"], "2027-01-15")
        ext = self.store.list_completion_extensions(cid)[0]
        self.ok(f"/extensions/{ext['id']}/cancel", {"reason": ["superseded"]})
        self.assertEqual(self.store.eot_totals(cid)["revised_completion_date"], "2027-01-08")
        # QC tests in the week: two cube tests on item A against the
        # specification value 30 MPa written by the user; 33 passes,
        # 27 fails. Standing 2, passed 1, failed 1; claim money
        # above is untouched by the QC register.
        for ref, measured in (("QC-W1", "33"), ("QC-W2", "27")):
            self.ok(
                f"/contracts/{cid}/qc-tests",
                {
                    "reference": [ref],
                    "material": ["concrete cubes"],
                    "boq_code": ["A"],
                    "location": ["columns"],
                    "sample_date": ["2027-01-04"],
                    "test_date": ["2027-01-11"],
                    "required_value": ["30"],
                    "unit": ["MPa"],
                    "comparison": ["at_least"],
                    "measured_value": [measured],
                },
            )
        qc = self.store.qc_test_totals(cid)
        self.assertEqual((qc["standing"], qc["passed"], qc["failed"]), (2, 1, 1))
        self.assertEqual(qc["failed_refs"], ["QC-W2"])
        self.assertEqual(qc["by_item"]["A"], {"standing": 2, "failed": 1})

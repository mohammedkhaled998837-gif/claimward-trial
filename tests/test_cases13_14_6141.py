"""Cases 13 and 14 (Trial 2026-12-31): paid-month correction; check reports.

Case 13 hand figures: A at 100, retention 10%. January qty 10:
gross 1,000.00, retention 100.00, net 900.00, paid in full.
Correction qty 9 dated March: net 810.00, difference -90.00 only,
employer credit 90.00; January aging unchanged. Second correction
qty 9.5: net 855.00, new difference +45.00, credit 45.00.
With a later certified claim standing, supersede refuses naming the
negative-quantity route; March -1 with reason nets -90.00 and
April +0.5 nets +45.00. Subcontractor at 1,000, retention 5%,
tax 5%: January qty 10 net 9,000.00 paid; qty 9 net 8,100.00
(overpaid 900.00); qty 9.5 net 8,550.00 (overpaid 450.00);
January totals as of 2027-01-31 stay 9,000.00.

Case 14 hand figures: A at 100 and B at 50 in January, retention
10%: gross 1,500.00, retention 150.00, net 1,350.00 paid in full.
February B 10: net 450.00, paid 200.00, outstanding 250.00 due
2027-03-29, so at 2027-03-15 nothing is overdue or overpaid.
Every check-family report is silent then, and each names its own
seeded wrong case afterwards.
"""

import json
import re
import unittest
from decimal import Decimal

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class Cases1314Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(
            CONTRACT_FORM,
            contract_amount=["1000000"],
            retention_pct=["10"],
            advance_kind=["amount"],
            advance_value=["0"],
            advance_recovery_method=["manual"],
            advance_recovery_value=[""],
            ld_rate_kind=["none"],
            ld_rate_value=[""],
            ld_cap_kind=["none"],
            ld_cap_value=[""],
            price_adjustment_basis=["off"],
            price_fixed_a=[""],
            price_retention_base=[""],
            price_inputs=[""],
        )
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        boq = b"code,description,unit,qty,rate\nA,works,lot,200,100\nB,works2,lot,200,50\n"
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("b.csv", boq)},
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.assertEqual(
            self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})[0],
            303,
        )
        self.items = {i["code"]: i for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path)
        return status, payload.decode()

    def claim(self, period, qtys, cert, reason=""):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code, item in self.items.items():
            form[f"current_{item['id']}"] = [str(qtys.get(code, 0))]
        if reason:
            form["correction_reason"] = [reason]
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{claim_id}/submit", {"submitted_date": [period[1]]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/certify",
            {
                "certificate_date": [cert],
                "confirm_overpaid": ["1"],
                "confirm_negative_net": ["1"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def summary(self, claim_id):
        claim = self.store.get_claim(claim_id)
        raw = claim["certified_snapshot_json"] or claim["snapshot_json"]
        return from_jsonable(json.loads(raw))["summary"]

    def correct(self, claim_id, qty, submit, cert):
        status, _, payload, headers = self.post(f"/claims/{claim_id}/supersede")
        self.assertEqual(status, 303, payload.decode())
        new = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{self.items['A']['id']}": [str(qty)],
            f"current_{self.items['B']['id']}": ["0"],
        }
        self.assertEqual(self.post(f"/claims/{new}/quantities", form)[0], 303)
        self.assertEqual(self.post(f"/claims/{new}/submit", {"submitted_date": [submit]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{new}/certify",
            {"certificate_date": [cert], "confirm_overpaid": ["1"]},
        )
        self.assertEqual(status, 303, payload.decode())
        return new

    def test_case13_paid_month_correction_main_and_sub(self):
        jan = self.claim(("2027-01-01", "2027-01-31"), {"A": 10}, "2027-02-01")
        self.assertEqual(self.summary(jan)["net_current"], D("900.00"))
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments",
            {
                "reference": ["PAY13"],
                "date_paid": ["2027-02-10"],
                "amount": ["900"],
                f"alloc_{jan}": ["900"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        jan_aging = self.store.receivables_aging(self.cid, "2027-01-31", [30, 60, 90])
        feb_portfolio = self.store.portfolio("2027-02-15")

        c1 = self.correct(jan, 9, "2027-03-01", "2027-03-02")
        self.assertEqual(self.summary(c1)["net_current"], D("810.00"))
        aging = self.store.receivables_aging(self.cid, "2027-03-03", [30, 60, 90])
        self.assertEqual(aging["employer_credit"], D("90.00"))
        self.assertEqual(self.store.receivables_aging(self.cid, "2027-01-31", [30, 60, 90]), jan_aging)
        self.assertEqual(self.store.portfolio("2027-02-15"), feb_portfolio)

        c2 = self.correct(c1, "9.5", "2027-03-04", "2027-03-05")
        self.assertEqual(self.summary(c2)["net_current"], D("855.00"))
        aging = self.store.receivables_aging(self.cid, "2027-03-06", [30, 60, 90])
        self.assertEqual(aging["employer_credit"], D("45.00"))

        # Later certified claim standing: refusal names the route,
        # and the negative-quantity route carries only the difference.
        feb = self.claim(("2027-02-01", "2027-02-28"), {"A": 5}, "2027-03-01")
        self.assertEqual(self.summary(feb)["net_current"], D("450.00"))
        status, _, payload, _ = self.post(f"/claims/{c2}/supersede")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("negative quantity in the next claim", payload.decode())
        self.assertIn("written reason", payload.decode())
        mar = self.claim(("2027-03-01", "2027-03-31"), {"A": -1}, "2027-04-01", reason="January overstated")
        self.assertEqual(self.summary(mar)["net_current"], D("-90.00"))
        apr = self.claim(("2027-04-01", "2027-04-30"), {"A": "0.5"}, "2027-05-01", reason="re-measure")
        self.assertEqual(self.summary(apr)["net_current"], D("45.00"))

    def test_case13_subcontractor_paid_then_corrected(self):
        sub_form = {
            "code": ["SUB-13"],
            "name_ar": ["x"],
            "name_en": ["SUB-13"],
            "scope_ar": ["x"],
            "scope_en": ["scope"],
            "currency": ["EGP"],
            "due_rule": ["after_certification"],
            "due_days": ["7"],
            "retention_pct": ["5"],
            "retention_release": ["none"],
            "advance_amount": ["0.00"],
            "advance_recovery_pct": ["0"],
            "rounding_rule": ["line_half_up_2"],
            "interest_basis": ["Not agreed"],
            "delay_damages": ["None"],
            "tax_withholding": ["5%"],
            "stated_price": ["200000"],
            "completion_date": ["2027-12-31"],
            "defects_end_date": ["2028-12-31"],
            "negative_net_rule": ["carry_forward_excess"],
            "overpayment_rule": ["offset_next_claim"],
            "tax_pct": ["5"],
            "delay_damages_amount": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/subcontractors", sub_form)
        self.assertEqual(status, 303, payload.decode())
        sub_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/subcontractors/{sub_id}/items",
            {
                "code": ["S-01"],
                "description_ar": ["x"],
                "description_en": ["S-01"],
                "unit": ["lot"],
                "contract_qty": ["200"],
                "rate": ["1000"],
                "main_item_code": ["A"],
            },
        )
        self.assertEqual(status, 303, payload.decode())

        def sub_claim(qty, claim_id=None, cert="2027-02-01"):
            if claim_id is None:
                status, _, payload, headers = self.post(
                    f"/subcontractors/{sub_id}/claims",
                    {"period_from": ["2027-01-01"], "period_to": ["2027-01-31"]},
                )
                self.assertEqual(status, 303, payload.decode())
                claim_id = int(headers["Location"].rsplit("/", 1)[1])
            si = self.store.list_sub_items(sub_id)[0]
            self.assertEqual(
                self.post(
                    f"/subclaims/{claim_id}/quantities",
                    {f"qty_{si['id']}": [str(qty)], f"sheet_{si['id']}": ["MS-1"]},
                )[0],
                303,
            )
            self.assertEqual(self.post(f"/subclaims/{claim_id}/submit", {})[0], 303)
            status, _, payload, _ = self.post(
                f"/subclaims/{claim_id}/certify",
                {
                    "certified_date": [cert],
                    "main_received_date": [""],
                    "certifier": ["engineer"],
                    "confirm_over_allocation": ["1"],
                    "over_allocation_reason": ["case13"],
                    "confirm_overpaid": ["1"],
                },
            )
            self.assertEqual(status, 303, payload.decode())
            return claim_id

        def snap(claim_id):
            raw = self.store.get_sub_claim(claim_id)["snapshot_json"]
            return from_jsonable(json.loads(raw))["summary"]

        sc = sub_claim(10)
        self.assertEqual(snap(sc)["net_payable"], D("9000.00"))
        self.assertEqual(
            self.post(
                f"/subclaims/{sc}/payments",
                {"amount": ["9000"], "paid_date": ["2027-02-10"], "reference": ["SP13"]},
            )[0],
            303,
        )
        jan_totals = self.store.subcontractor_totals(sub_id, "2027-01-31")
        feb_totals = self.store.subcontractor_totals(sub_id, "2027-02-15")

        def sub_correct(claim_id, qty, cert):
            status, _, payload, headers = self.post(f"/subclaims/{claim_id}/supersede", {"reason": ["re-measure"]})
            self.assertEqual(status, 303, payload.decode())
            return sub_claim(qty, int(headers["Location"].rsplit("/", 1)[1]), cert)

        sc1 = sub_correct(sc, 9, "2027-03-02")
        self.assertEqual(snap(sc1)["net_payable"], D("8100.00"))
        self.assertEqual(self.store.subcontractor_totals(sub_id, "2027-01-31"), jan_totals)
        self.assertEqual(self.store.subcontractor_totals(sub_id, "2027-02-15"), feb_totals)
        sc2 = sub_correct(sc1, "9.5", "2027-03-05")
        self.assertEqual(snap(sc2)["net_payable"], D("8550.00"))

    def test_case14_sound_month_check_reports_silent_then_catch(self):
        jan = self.claim(("2027-01-01", "2027-01-31"), {"A": 10, "B": 10}, "2027-02-01")
        self.assertEqual(self.summary(jan)["net_current"], D("1350.00"))
        self.assertEqual(
            self.post(
                f"/contracts/{self.cid}/payments",
                {
                    "reference": ["P14A"],
                    "date_paid": ["2027-02-10"],
                    "amount": ["1350"],
                    f"alloc_{jan}": ["1350"],
                },
            )[0],
            303,
        )
        feb = self.claim(("2027-02-01", "2027-02-28"), {"B": 10}, "2027-03-01")
        self.assertEqual(self.summary(feb)["net_current"], D("450.00"))
        self.assertEqual(
            self.post(
                f"/contracts/{self.cid}/payments",
                {
                    "reference": ["P14B"],
                    "date_paid": ["2027-03-10"],
                    "amount": ["200"],
                    f"alloc_{feb}": ["200"],
                },
            )[0],
            303,
        )
        cid = self.cid
        silent = {
            f"/contracts/{cid}/aging?as_of=2027-03-15&edges=30,60,90": [
                "not yet due | 1 | 250.00",
                "1-30 days overdue | 0 | 0.00",
                "Employer credit (paid more than the corrected net, owed back): | 0.00",
            ],
            f"/contracts/{cid}/vo-aging?as_of=2027-03-15&edges=30,60,90": ["Unapproved: 0"],
            "/portfolio?as_of=2027-03-15": ["250.00 | 0.00 | 250.00 | 0.00", "not_yet_due 0"],
            f"/contracts/{cid}/bank-audits": ["Totals | Standing | Permitted | Refused | 0 | 0 | 0"],
            f"/contracts/{cid}/defect-checks": [
                "Standing checks | Defect found | No defect | Awaiting outcome | 0 | 0 | 0 | 0"
            ],
            f"/contracts/{cid}/ld-overpayments?as_of=2027-03-15": ["no liquidated damages overpayments recorded yet"],
            f"/contracts/{cid}/rate-variance": ["not recorded"],
            f"/contracts/{cid}/wastage": ["no wastage reconciliations recorded yet"],
            f"/contracts/{cid}/final-accounts": ["No final account submissions yet."],
        }
        for path, needles in silent.items():
            status, text = self.get(path)
            self.assertEqual(status, 200, path)
            flat = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", text))
            flat = re.sub(r"(\s*\|\s*)+", " | ", flat)
            for needle in needles:
                self.assertIn(needle, flat, path)
        # Final checklist blockers are the true open 250.00 / 200.00.
        status, text = self.get(f"/contracts/{cid}/final-checklist")
        self.assertEqual(status, 200)
        self.assertIn("unpaid certified amount 250.00", text)
        self.assertIn("retention still held 200.00", text)
        # Measurement file check: clean file silent, bad row named.
        clean = b"code,quantity_current\nA,10\nB,10\n"
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/check-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("m.csv", clean)},
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("The file is clean", payload.decode())
        bad = b"code,quantity_current\nZZ,10\n"
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/check-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("m.csv", bad)},
        )
        self.assertIn("error(s)", payload.decode())

        # Wrong cases: each report names its own.
        aging = self.store.receivables_aging(cid, "2027-04-15", [30, 60, 90])
        buckets = {b["label"]: b["amount"] for b in aging["buckets"]}
        self.assertEqual(buckets["1-30"], D("250.00"))
        status, text = self.get("/portfolio?as_of=2027-04-15")
        self.assertIn("overdue 17", text)

        self.assertEqual(
            self.post(
                f"/contracts/{cid}/variations",
                {
                    "number": ["VO-14"],
                    "title": ["late approval"],
                    "approved": ["no"],
                    "instruction_date": ["2027-01-15"],
                    "lines": ["A,,,5,100"],
                },
            )[0],
            303,
        )
        status, text = self.get(f"/contracts/{cid}/vo-aging?as_of=2027-03-15&edges=30,60,90")
        self.assertIn("Unapproved: 1", text)

        self.assertEqual(
            self.post(
                f"/contracts/{cid}/bank-audits",
                {
                    "reference": ["BA-14"],
                    "requested_on": ["2027-03-01"],
                    "auditor": ["Bank"],
                    "subject_party": ["Contractor head office"],
                    "material_kind": ["accounts"],
                    "relation": ["contract_execution"],
                    "access_status": ["refused"],
                    "access_details": [""],
                    "refusal_reason": ["books not shown"],
                },
            )[0],
            303,
        )
        status, text = self.get(f"/contracts/{cid}/bank-audits")
        self.assertIn("BA-14", text)

        self.assertEqual(
            self.post(
                f"/contracts/{cid}/defect-checks",
                {
                    "reference": ["DC-14"],
                    "kind": ["check_notification"],
                    "check_date": ["2027-03-01"],
                    "work_description": ["wall"],
                },
            )[0],
            303,
        )
        status, text = self.get(f"/contracts/{cid}/defect-checks")
        self.assertIn("DC-14", text)

        self.assertEqual(
            self.post(
                f"/contracts/{cid}/ld-overpayments",
                {
                    "reference": ["LD-14"],
                    "extension_reference": ["EXT-14"],
                    "damages_paid_date": ["2027-02-01"],
                    "extension_date": ["2027-03-01"],
                    "amount": ["1000"],
                    "currency": ["EGP"],
                    "correction_state": ["not_yet"],
                    "certificate_reference": [""],
                    "repayment_date": [""],
                    "interest_rate_percent": [""],
                    "day_basis": [""],
                },
            )[0],
            303,
        )
        status, text = self.get(f"/contracts/{cid}/ld-overpayments?as_of=2027-03-15")
        self.assertIn("LD-14", text)
        self.assertIn("overpayment 1000 EGP", text)

        self.assertEqual(
            self.post(
                f"/contracts/{cid}/rate-variance",
                {
                    "boq_code": ["A"],
                    "actual_unit_cost": ["130"],
                    "as_of": ["2027-03-15"],
                    "note": ["actual"],
                },
            )[0],
            303,
        )
        status, text = self.get(f"/contracts/{cid}/rate-variance")
        self.assertIn("130", text)

        self.assertEqual(
            self.post(
                f"/contracts/{cid}/wastage",
                {
                    "reference": ["W-14"],
                    "material": ["cement"],
                    "boq_code": ["A"],
                    "unit": ["bag"],
                    "period_from": ["2027-01-01"],
                    "period_to": ["2027-01-31"],
                    "theoretical_qty": ["100"],
                    "actual_qty": ["120"],
                    "allowance_pct": ["5"],
                    "unit_price": ["10"],
                },
            )[0],
            303,
        )
        status, text = self.get(f"/contracts/{cid}/wastage")
        self.assertIn("W-14", text)

        # Purchase-order three-way match: invoice price over PO price.
        self.assertEqual(
            self.post(
                f"/contracts/{cid}/purchase-orders",
                {
                    "reference": ["PO-14"],
                    "supplier": ["supplier"],
                    "ordered_on": ["2027-01-02"],
                    "payment_terms_days": ["30"],
                },
            )[0],
            303,
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.assertEqual(
            self.post(
                f"/purchase-orders/{po['id']}/lines",
                {
                    "description": ["cement"],
                    "unit": ["bag"],
                    "qty_ordered": ["100"],
                    "unit_price": ["10"],
                },
            )[0],
            303,
        )
        po = self.store.list_purchase_orders(cid)[0]
        line_id = po["lines"][0]["id"]
        self.assertEqual(
            self.post(
                f"/purchase-orders/{po['id']}/deliveries",
                {"reference": ["DN-14"], "delivered_on": ["2027-01-04"], f"qty_{line_id}": ["100"]},
            )[0],
            303,
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["invoices"], [])
        self.assertEqual(match["lines"][0]["over_delivered"], D("0"))
        self.assertEqual(
            self.post(
                f"/purchase-orders/{po['id']}/invoices",
                {
                    "reference": ["INV-14"],
                    "invoiced_on": ["2027-01-06"],
                    f"qty_{line_id}": ["100"],
                    f"price_{line_id}": ["12"],
                },
            )[0],
            303,
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["invoices"][0]["not_payable"], D("200"))

        # Final account submitted after the defects period ended.
        self.assertEqual(
            self.post(
                f"/contracts/{cid}/final-accounts",
                {
                    "reference": ["FA-14"],
                    "submitted_date": ["2027-03-01"],
                    "dlp_end_date": ["2027-02-01"],
                    "claimed_amount": ["1800"],
                    "currency": ["EGP"],
                    "response_state": ["awaiting"],
                    "response_date": [""],
                    "dlc_reference": [""],
                    "final_amount": [""],
                    "schedule_reference": [""],
                    "schedule_scope": [""],
                    "resubmitted_date": [""],
                    "payment_certificate_reference": [""],
                },
            )[0],
            303,
        )
        status, text = self.get(f"/contracts/{cid}/final-accounts")
        self.assertIn("FA-14", text)


if __name__ == "__main__":
    unittest.main()

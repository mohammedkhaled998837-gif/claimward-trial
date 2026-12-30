"""Money-integrity regressions: smaller guards."""

import unittest
from decimal import Decimal

from claimward import importing
from claimward.web import parse_body
from tests.review_blockers_base import ReviewBlockerBase

D = Decimal


class ReviewBlockerMinorsTest(ReviewBlockerBase):
    def test_minor_blank_quantities_need_explicit_no_work(self):
        contract_id = self.setup_contract()
        claim = self.create_claim(contract_id, {"A": 40}, ("2027-01-01", "2027-01-31"))
        status, _, payload, _ = self.post(f"/claims/{claim}/submit")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("B", payload.decode())
        self.assertEqual(self.store.get_claim(claim)["status"], "draft")
        status, *_ = self.submit(claim)
        self.assertEqual(status, 303)

    def test_minor_vo_file_status_and_negative_rate(self):
        header = "vo_number,status,approval_date,approval_ref,item_code,description,unit,quantity,rate\n"
        rows, errors, _ = importing.parse_variation("vo.csv", (header + "VO-1,,,ref,D,new,m2,10,100\n").encode())
        self.assertTrue(errors, "empty status must be an error")
        vo, errors, _ = importing.parse_variation(
            "vo.csv", (header + "VO-1,approved,2027-02-01,,D,new,m2,10,-5\n").encode()
        )
        self.assertTrue(any("rate" in e["message"] for e in errors), errors)
        self.assertTrue(any("approval" in e["message"] for e in errors), errors)

    def test_minor_csv_formula_injection_neutralised(self):
        data = b"code,description,unit,qty,rate\nA,=2+5,m3,100,1000\nB,@SUM(A1),m3,200,500\nC,+cmd,m2,50,2000\n"
        contract_id = self.create_contract()
        self.import_boq(contract_id, data)
        claim = self.create_claim(contract_id, {"A": 1}, ("2027-01-01", "2027-01-31"))
        csv_text = self.text(self.app.handle("GET", f"/claims/{claim}/export.csv"))
        self.assertNotIn(",=2+5,", csv_text)
        self.assertIn("'=2+5", csv_text)
        self.assertIn("'@SUM", csv_text)
        self.assertIn("'+cmd", csv_text)

    def test_minor_multipart_strict_decode(self):
        body = b'--BOUND\r\nContent-Disposition: form-data; name="reason"\r\n\r\n\xff\xfe bad\r\n--BOUND--\r\n'
        with self.assertRaises(ValueError):
            parse_body("multipart/form-data; boundary=BOUND", body)
        with self.assertRaises(ValueError):
            parse_body("application/x-www-form-urlencoded", b"reason=\xff")

    def test_minor_claim_number_never_reused(self):
        contract_id = self.setup_contract()
        claim1 = self.create_claim(contract_id, {"A": 5}, ("2027-01-01", "2027-01-31"))
        self.assertEqual(self.store.get_claim(claim1)["number"], 1)
        status, *_ = self.post(f"/claims/{claim1}/cancel")
        self.assertEqual(status, 303)
        claim2 = self.create_claim(contract_id, {"A": 5}, ("2027-01-01", "2027-01-31"))
        self.assertEqual(self.store.get_claim(claim2)["number"], 2)

    def test_minor_retention_release_and_after_final_sequence(self):
        contract_id = self.setup_contract(retention_release_mode=["half_at_completion"])
        # Retention release before any final claim: refused.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            self.claim_form(contract_id, {}, ("2027-01-01", "2027-01-31"), is_final=["retention_release"]),
        )
        self.assertEqual(status, 400, payload.decode())
        final = self.create_claim(
            contract_id,
            {"A": 100, "B": 200, "C": 50},
            ("2027-01-01", "2027-01-31"),
            is_final=["yes"],
            completion_certificate_date=["2027-01-31"],
            delay_days=["0"],
        )
        self.certify(final)
        # Interim after final: refused.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims", self.claim_form(contract_id, {"A": 1}, ("2027-02-01", "2027-02-28"))
        )
        self.assertEqual(status, 400, payload.decode())
        # Release before defects period (12 months) ends: refused.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            self.claim_form(contract_id, {}, ("2027-06-01", "2027-06-30"), is_final=["retention_release"]),
        )
        self.assertEqual(status, 400, payload.decode())
        # After the defects period it proceeds.
        release = self.create_claim(contract_id, {}, ("2028-02-01", "2028-02-29"), is_final=["retention_release"])
        self.certify(release)
        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(snapshot["summary"]["retention_held_cum"], D(0))

    def test_minor_parse_date_exact_formats(self):
        for bad in ("2027-2-3", "3/2/2027", "2027-02-3"):
            with self.assertRaises(ValueError, msg=bad):
                importing.parse_date(bad)
        self.assertEqual(importing.parse_date("2027-02-03"), "2027-02-03")
        self.assertEqual(importing.parse_date("03/02/2027"), "2027-02-03")

    def test_minor_audit_covers_vo_deduction_sheet(self):
        contract_id = self.setup_contract()
        self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-1"],
                "title": ["x"],
                "approved": ["no"],
                "approval_date": [""],
                "approval_ref": [""],
                "lines": ["D,new,m2,10,100"],
            },
        )
        vo = self.store.list_variations(contract_id)[0]
        self.post(f"/variations/{vo['id']}/approve", {"approval_date": ["2027-02-01"], "approval_ref": ["r"]})
        claim = self.create_claim(contract_id, {"A": 40}, ("2027-01-01", "2027-01-31"))
        ids = self.ids(contract_id)
        self.post(
            f"/claims/{claim}/measurement-sheets",
            {
                "item_id": [str(ids["A"])],
                "location": ["x"],
                "dimensions": [""],
                "count": [""],
                "quantity": ["40"],
                "measured_on": [""],
                "measured_by": [""],
            },
        )
        self.submit(claim)
        self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [""], "qty_deducted": ["0"], "amount_deducted": ["100"], "reason": ["fine"]},
        )
        actions = [e["action"] for e in self.store.list_audit(contract_id)]
        for expected in ("variation_recorded", "variation_approved", "measurement_sheet_added", "deduction_recorded"):
            self.assertIn(expected, actions)


if __name__ == "__main__":
    unittest.main()

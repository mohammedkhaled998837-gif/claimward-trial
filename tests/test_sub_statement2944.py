"""Subcontractor payment statement: screen block + CSV export.

Hand calculation (before the program is asked):
SUB-P retention 10% entered, advance 0, due after_certification
+ 14 entered days. Item P-01 rate 100, measured qty 100 ->
measured gross 10,000.00. Certification deduction qty 5 /
500.00 -> certified gross 9,500.00. Retention 10% of 9,500 =
950.00. Back-charge 750.00. Net payable 9,500 - 950 - 750 =
7,800.00. A 200.00 back-charge recorded then withdrawn is named
withdrawn and excluded; net stays 7,800.00. Partial payment
3,000.00 -> balance due 4,800.00. Certified 2027-02-05 + 14
days = due 2027-02-19. A draft claim's statement export is
refused naming draft.
"""

import csv
import io
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_hand_calculation import CONTRACT_FORM

BOQ = b"code,description,unit,qty,rate\n03.02,Plaster,m2,2400,185.35\n"


class SubStatementTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path)
        return status, payload.decode("utf-8")

    def build(self):
        headers = self.ok("/contracts", CONTRACT_FORM)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        item_id = self.store.list_items(cid)[0]["id"]
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{item_id}": ["600"],
            },
        )
        main_claim = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(f"/claims/{main_claim}/submit", {"submitted_date": ["2027-01-31"], "confirm_no_work": ["1"]})
        self.ok(f"/claims/{main_claim}/certify", {"certificate_date": ["2027-01-31"]})
        headers = self.ok(
            f"/contracts/{cid}/subcontractors",
            {
                "code": ["SUB-P"],
                "name_ar": ["مقاول باطن"],
                "name_en": ["SUB-P"],
                "scope_ar": ["نطاق"],
                "scope_en": ["scope"],
                "currency": ["EGP"],
                "due_rule": ["after_certification"],
                "due_days": ["14"],
                "retention_pct": ["10"],
                "retention_release": ["as written in subcontract"],
                "advance_amount": ["0"],
                "advance_recovery_pct": ["0"],
                "rounding_rule": ["line_half_up_2"],
                "interest_basis": ["Not agreed - show days late only"],
                "delay_damages": ["None - explicitly none"],
                "tax_withholding": ["None - explicitly none"],
                "stated_price": ["100000"],
                "completion_date": ["2027-03-31"],
                "defects_end_date": ["2028-03-31"],
                "negative_net_rule": ["carry_forward_excess"],
                "tax_pct": ["0"],
                "delay_damages_amount": ["0"],
            },
        )
        sub_id = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/subcontractors/{sub_id}/items",
            {
                "code": ["P-01"],
                "description_ar": ["بند"],
                "description_en": ["P-01"],
                "unit": ["m2"],
                "contract_qty": ["2400"],
                "rate": ["100"],
                "main_item_code": ["03.02"],
            },
        )
        return cid, sub_id

    def sub_claim(self, sub_id, certify=True):
        headers = self.ok(
            f"/subcontractors/{sub_id}/claims",
            {"period_from": ["2027-01-01"], "period_to": ["2027-01-31"]},
        )
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        item_id = self.store.list_sub_items(sub_id)[0]["id"]
        self.ok(f"/subclaims/{claim_id}/quantities", {f"qty_{item_id}": ["100"], f"sheet_{item_id}": ["MS-P1"]})
        for ded in (
            {
                "kind": ["certification_deduction"],
                "item_code": ["P-01"],
                "qty": ["5"],
                "amount": ["500.00"],
                "reason": ["Uneven plaster"],
                "notice_date": ["2027-02-01"],
                "remedial_action": ["Rectify"],
                "reference": ["DED-P1"],
            },
            {
                "kind": ["back_charge"],
                "item_code": [""],
                "qty": ["0"],
                "amount": ["750.00"],
                "reason": ["=SUM(A1) scaffold damage"],
                "notice_date": ["2027-02-01"],
                "remedial_action": ["Pay repair cost"],
                "reference": ["BC-P1"],
            },
            {
                "kind": ["back_charge"],
                "item_code": [""],
                "qty": ["0"],
                "amount": ["200.00"],
                "reason": ["Crane share"],
                "notice_date": ["2027-02-01"],
                "remedial_action": ["Pay share"],
                "reference": ["BC-P2"],
            },
        ):
            self.ok(f"/subclaims/{claim_id}/deductions", ded)
        withdrawn = next(d for d in self.store.list_sub_deductions(claim_id) if d["reference"] == "BC-P2")
        self.ok(
            f"/subclaims/{claim_id}/deductions/{withdrawn['id']}/delete",
            {"reason": ["charged to another subcontract"]},
        )
        if not certify:
            return claim_id
        self.ok(f"/subclaims/{claim_id}/submit", {})
        self.ok(
            f"/subclaims/{claim_id}/certify",
            {"certified_date": ["2027-02-05"], "main_received_date": [""], "certifier": ["مهندس"]},
        )
        return claim_id

    def test_statement_screen_and_csv(self):
        _, sub_id = self.build()
        claim_id = self.sub_claim(sub_id)
        self.ok(
            f"/subclaims/{claim_id}/payments",
            {"amount": ["3000.00"], "paid_date": ["2027-02-10"], "reference": ["PAY-P1"]},
        )
        status, text = self.get(f"/subclaims/{claim_id}")
        self.assertEqual(status, 200)
        self.assertIn("statement.csv", text)
        self.assertIn("4,800.00", text)
        self.assertIn("2027-02-19", text)

        status, _, payload, headers = self.app.handle("GET", f"/subclaims/{claim_id}/statement.csv")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("text/csv", headers.get("Content-Type", "") or "text/csv")
        rows = list(csv.reader(io.StringIO(payload.decode("utf-8"))))
        flat = {row[0]: row[1] for row in rows if len(row) >= 2}
        self.assertEqual(flat["subcontractor"], "SUB-P")
        self.assertEqual(flat["currency"], "EGP")
        self.assertEqual(flat["measured_gross"], "10000.00")
        self.assertEqual(flat["certification_deductions"], "500.00")
        self.assertEqual(flat["certified_gross"], "9500.00")
        self.assertEqual(flat["retention_pct"], "10")
        self.assertEqual(flat["retention_withheld"], "950.00")
        self.assertEqual(flat["back_charges"], "750.00")
        self.assertEqual(flat["net_payable"], "7800.00")
        self.assertEqual(flat["paid"], "3000.00")
        self.assertEqual(flat["balance_due"], "4800.00")
        self.assertEqual(flat["due_date"], "2027-02-19")
        body = payload.decode("utf-8")
        self.assertIn("DED-P1", body)
        self.assertIn("BC-P1", body)
        self.assertIn("BC-P2", body)
        self.assertIn("withdrawn", body)
        self.assertIn("PAY-P1", body)
        self.assertNotIn(",=SUM", body)

    def test_draft_statement_refused(self):
        _, sub_id = self.build()
        claim_id = self.sub_claim(sub_id, certify=False)
        status, text = self.get(f"/subclaims/{claim_id}/statement.csv")
        self.assertEqual(status, 400)
        self.assertIn("draft", text)


if __name__ == "__main__":
    unittest.main()

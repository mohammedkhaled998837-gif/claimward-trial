"""Subcontractor claims: fixture totals, allocation cap, payment status.

Hand figures: fixtures/subcontractors/README.md (certified 780500.00,
net 686410.00, outstanding 334665.00, overdue 22500.00 at 2026-04-15).
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_hand_calculation import CONTRACT_FORM

D = Decimal


class SubcontractorTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path)
        return status, payload.decode("utf-8")

    def main_contract(self):
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        boq = (
            b"code,description,unit,qty,rate\n"
            b"03.02,Plaster,m2,2400,185.35\n"
            b"04.01,Paint,m2,2400,95.80\n"
            b"03.01,Masonry,m3,320,1150.60\n"
        )
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", boq)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303)
        return cid

    def main_claim(self, cid, period, current):
        ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code, qty in current.items():
            form[f"current_{ids[code]}"] = [str(qty)]
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        for action, extra in (
            ("submit", {"submitted_date": [period[1]], "confirm_no_work": ["1"]}),
            ("certify", {"certificate_date": [period[1]]}),
        ):
            status, _, payload, _ = self.post(f"/claims/{claim_id}/{action}", extra)
            self.assertEqual(status, 303, payload.decode())
        return claim_id

    def add_sub(self, cid, code, due_rule, due_days, retention, advance, recovery_pct):
        form = {
            "code": [code],
            "name_ar": ["مقاول باطن"],
            "name_en": [code],
            "scope_ar": ["نطاق"],
            "scope_en": ["scope"],
            "currency": ["EGP"],
            "due_rule": [due_rule],
            "due_days": [str(due_days)],
            "retention_pct": [str(retention)],
            "retention_release": ["as written in subcontract"],
            "advance_amount": [str(advance)],
            "advance_recovery_pct": [str(recovery_pct)],
            "rounding_rule": ["line_half_up_2"],
            "interest_basis": ["Not agreed - show days late only"],
            "delay_damages": ["None - explicitly none"],
            "tax_withholding": ["None - explicitly none"],
            "stated_price": ["548400" if code == "SUB-A" else "313600"],
            "completion_date": ["2026-03-31"],
            "defects_end_date": ["2027-03-31"],
            "negative_net_rule": ["carry_forward_excess"],
            "tax_pct": ["0"],
            "delay_damages_amount": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/subcontractors", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def add_item(self, sub_id, code, unit, qty, rate, main_code):
        status, _, payload, _ = self.post(
            f"/subcontractors/{sub_id}/items",
            {
                "code": [code],
                "description_ar": ["بند"],
                "description_en": [code],
                "unit": [unit],
                "contract_qty": [str(qty)],
                "rate": [str(rate)],
                "main_item_code": [main_code],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def sub_claim(self, sub_id, period, quantities, deductions=(), certified_date=None, main_received=""):
        status, _, payload, headers = self.post(
            f"/subcontractors/{sub_id}/claims", {"period_from": [period[0]], "period_to": [period[1]]}
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        items = {i["code"]: i["id"] for i in self.store.list_sub_items(sub_id)}
        form = {}
        for code, qty in quantities.items():
            form[f"qty_{items[code]}"] = [str(qty)]
            form[f"sheet_{items[code]}"] = [f"MS-{code}"]
        status, _, payload, _ = self.post(f"/subclaims/{claim_id}/quantities", form)
        self.assertEqual(status, 303, payload.decode())
        for ded in deductions:
            status, _, payload, _ = self.post(f"/subclaims/{claim_id}/deductions", ded)
            self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/subclaims/{claim_id}/submit", {})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/certify",
            {
                "certified_date": [certified_date or max("2026-02-05", period[0])],
                "main_received_date": [main_received],
                "certifier": ["مهندس المكتب الفني"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def pay(self, claim_id, amount, date, ref):
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/payments", {"amount": [str(amount)], "paid_date": [date], "reference": [ref]}
        )
        self.assertEqual(status, 303, payload.decode())

    def test_fixture_months_totals_and_payment_status(self):
        cid = self.main_contract()
        self.main_claim(cid, ("2026-01-01", "2026-01-31"), {"03.02": 600, "04.01": 0, "03.01": 80})
        self.main_claim(cid, ("2026-02-01", "2026-02-28"), {"03.02": 780, "04.01": 500, "03.01": 115})
        self.main_claim(cid, ("2026-03-01", "2026-03-31"), {"03.02": 1020, "04.01": 900, "03.01": 125})
        a = self.add_sub(cid, "SUB-A", "after_main_receipt", 7, 10, "27420.00", 10)
        b = self.add_sub(cid, "SUB-B", "after_certification", 14, 5, "0.00", 0)
        self.add_item(a, "A-01", "m2", 2400, "150.00", "03.02")
        self.add_item(a, "A-02", "m2", 2400, "78.50", "04.01")
        self.add_item(b, "B-01", "m3", 320, "980.00", "03.01")

        a1 = self.sub_claim(
            a,
            ("2026-01-01", "2026-01-31"),
            {"A-01": 600, "A-02": 0},
            certified_date="2026-02-05",
            main_received="2026-02-20",
        )
        b1 = self.sub_claim(b, ("2026-01-01", "2026-01-31"), {"B-01": 80})
        ded_a = {
            "kind": ["certification_deduction"],
            "item_code": ["A-01"],
            "qty": ["20"],
            "amount": ["3000.00"],
            "reason": ["Uneven plaster"],
            "notice_date": ["2026-03-04"],
            "remedial_action": ["Rectify and re-measure"],
            "reference": ["DED-A2"],
        }
        back_a = {
            "kind": ["back_charge"],
            "item_code": [""],
            "qty": ["0"],
            "amount": ["2500.00"],
            "reason": ["Scaffold damage"],
            "notice_date": ["2026-03-04"],
            "remedial_action": ["Pay repair cost"],
            "reference": ["BC-A2"],
        }
        a2 = self.sub_claim(
            a,
            ("2026-02-01", "2026-02-28"),
            {"A-01": 800, "A-02": 500},
            [ded_a, back_a],
            certified_date="2026-03-05",
            main_received="2026-03-22",
        )
        ded_b = dict(
            ded_a,
            item_code=["B-01"],
            qty=["5"],
            amount=["4900.00"],
            reason=["Masonry out of line"],
            reference=["DED-B2"],
        )
        back_b = dict(back_a, amount=["1800.00"], reason=["Crane share"], reference=["BC-B2"])
        b2 = self.sub_claim(
            b, ("2026-02-01", "2026-02-28"), {"B-01": 120}, [ded_b, back_b], certified_date="2026-03-05"
        )
        self.sub_claim(
            a,
            ("2026-03-01", "2026-03-31"),
            {"A-01": 1000, "A-02": 900},
            certified_date="2026-04-05",
            main_received="2026-04-20",
        )
        self.sub_claim(b, ("2026-03-01", "2026-03-31"), {"B-01": 125}, certified_date="2026-04-05")
        self.pay(a1, "72000.00", "2026-02-26", "PAY-A1")
        self.pay(a2, "100000.00", "2026-03-29", "PAY-A2")
        self.pay(b1, "74480.00", "2026-02-18", "PAY-B1")
        self.pay(b2, "105265.00", "2026-03-25", "PAY-B2")

        totals = self.store.subcontractor_totals(cid, as_of="2026-04-15")
        self.assertEqual(totals["certified_gross"], D("780500.00"))
        self.assertEqual(totals["retention_held"], D("62370.00"))
        self.assertEqual(totals["advance_recovered"], D("27420.00"))
        self.assertEqual(totals["back_charges"], D("4300.00"))
        self.assertEqual(totals["net_payable"], D("686410.00"))
        self.assertEqual(totals["paid"], D("351745.00"))
        self.assertEqual(totals["outstanding"], D("334665.00"))
        self.assertEqual(totals["overdue"], D("22500.00"))

        status, text = self.get(f"/contracts/{cid}/subcontractors?as_of=2026-04-15")
        self.assertEqual(status, 200)
        for figure in ("780,500.00", "686,410.00", "334,665.00", "22,500.00", "947,152.00"):
            self.assertIn(figure, text)
        self.assertIn("not yet computable", text)

        # Allocation above main certified cumulative is refused.
        status, _, payload, headers = self.post(
            f"/subcontractors/{b}/claims", {"period_from": ["2026-04-01"], "period_to": ["2026-04-30"]}
        )
        claim4 = int(headers["Location"].rsplit("/", 1)[1])
        item_id = self.store.list_sub_items(b)[0]["id"]
        self.post(f"/subclaims/{claim4}/quantities", {f"qty_{item_id}": ["1"], f"sheet_{item_id}": ["MS-B4"]})
        self.post(f"/subclaims/{claim4}/submit", {})
        status, _, payload, _ = self.post(
            f"/subclaims/{claim4}/certify",
            {"certified_date": ["2026-05-05"], "main_received_date": [""], "certifier": ["مهندس"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("320", payload.decode())
        self.assertEqual(self.store.get_sub_claim(claim4)["status"], "submitted")

    def test_negative_net_carry_forward_and_duplicate_backcharge(self):
        cid = self.main_contract()
        self.main_claim(cid, ("2026-01-01", "2026-01-31"), {"03.02": 600, "04.01": 0, "03.01": 80})
        a = self.add_sub(cid, "SUB-A", "after_certification", 7, 10, "0.00", 0)
        self.add_item(a, "A-01", "m2", 2400, "100.00", "03.02")
        back = {
            "kind": ["back_charge"],
            "item_code": [""],
            "qty": ["0"],
            "amount": ["12000.00"],
            "reason": ["Damage"],
            "notice_date": ["2026-02-02"],
            "remedial_action": ["Pay"],
            "reference": ["BC-1"],
        }
        claim = self.sub_claim(a, ("2026-01-01", "2026-01-31"), {"A-01": 100}, [back])
        totals = self.store.subcontractor_totals(cid, as_of="2026-02-15")
        self.assertEqual(totals["net_payable"], D("0.00"))
        self.assertEqual(totals["carried_forward"], D("3000.00"))
        status, text = self.get(f"/subclaims/{claim}")
        self.assertIn("3,000.00", text)
        self.assertIn("carry_forward_excess", text)

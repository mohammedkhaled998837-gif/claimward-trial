"""Overpayment and deduction-identity tests.

Numbers: claim net 9000.00 paid 9000.00, corrected to 4500.00,
overpaid 4500.00. Decimal assertions throughout.
"""

import json
import unittest
from decimal import Decimal

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_hand_calculation import CONTRACT_FORM

D = Decimal


class OverpaymentTest(unittest.TestCase):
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

    def setup_sub(self, rule="offset_next_claim", code="SUB-A"):
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        boq = b"code,description,unit,qty,rate\n03.02,Plaster,m2,2400,185.35\n"
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", boq)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        item_id = self.store.list_items(cid)[0]["id"]
        form = {
            "period_from": ["2026-01-01"],
            "period_to": ["2026-03-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{item_id}": ["600"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        main_claim = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{main_claim}/submit", {"submitted_date": ["2026-04-01"], "confirm_no_work": ["1"]})
        self.post(f"/claims/{main_claim}/certify", {"certificate_date": ["2026-04-05"]})
        sub_form = {
            "code": [code],
            "name_ar": ["مقاول باطن"],
            "name_en": [code],
            "scope_ar": ["نطاق"],
            "scope_en": ["scope"],
            "currency": ["EGP"],
            "due_rule": ["after_certification"],
            "due_days": ["7"],
            "retention_pct": ["0"],
            "retention_release": ["none"],
            "advance_amount": ["0.00"],
            "advance_recovery_pct": ["0"],
            "rounding_rule": ["line_half_up_2"],
            "interest_basis": ["Not agreed"],
            "delay_damages": ["None"],
            "tax_withholding": ["None"],
            "stated_price": ["240000"],
            "completion_date": ["2026-03-31"],
            "defects_end_date": ["2027-03-31"],
            "negative_net_rule": ["carry_forward_excess"],
            "tax_pct": ["0"],
            "delay_damages_amount": ["0"],
        }
        if rule is not None:
            sub_form["overpayment_rule"] = [rule]
        status, _, payload, headers = self.post(f"/contracts/{cid}/subcontractors", sub_form)
        self.assertEqual(status, 303, payload.decode())
        sub_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/subcontractors/{sub_id}/items",
            {
                "code": ["A-01"],
                "description_ar": ["بند"],
                "description_en": ["A-01"],
                "unit": ["m2"],
                "contract_qty": ["2400"],
                "rate": ["100.00"],
                "main_item_code": ["03.02"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        return cid, sub_id

    def sub_claim(self, sub_id, period, qty, confirm_overpaid=False):
        status, _, payload, headers = self.post(
            f"/subcontractors/{sub_id}/claims", {"period_from": [period[0]], "period_to": [period[1]]}
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        return self.finish_claim(claim_id, qty, confirm_overpaid)

    def finish_claim(self, claim_id, qty, confirm_overpaid=False):
        claim = self.store.get_sub_claim(claim_id)
        item = self.store.list_sub_items(claim["subcontract_id"])[0]
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/quantities", {f"qty_{item['id']}": [str(qty)], f"sheet_{item['id']}": ["MS-1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/subclaims/{claim_id}/submit", {})
        self.assertEqual(status, 303, payload.decode())
        form = {
            "certified_date": [max("2026-02-05", claim["period_from"])],
            "main_received_date": [""],
            "certifier": ["مهندس"],
        }
        if confirm_overpaid:
            form["confirm_overpaid"] = ["1"]
        status, _, payload, _ = self.post(f"/subclaims/{claim_id}/certify", form)
        return claim_id, status, payload.decode()

    def pay(self, claim_id, amount, ref="PAY-1"):
        claim = self.store.get_sub_claim(claim_id)
        paid = max("2026-02-10", claim["certified_date"] or "")
        return self.post(
            f"/subclaims/{claim_id}/payments",
            {"amount": [str(amount)], "paid_date": [paid], "reference": [ref]},
        )

    def corrected(self, rule="offset_next_claim"):
        """Claim1 9000 paid, superseded, re-certified 4500 confirmed."""
        cid, sub_id = self.setup_sub(rule)
        claim1, status, text = self.sub_claim(sub_id, ("2026-01-01", "2026-01-31"), 90)
        self.assertEqual(status, 303, text)
        status, _, payload, _ = self.pay(claim1, "9000.00")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, headers = self.post(f"/subclaims/{claim1}/supersede", {"reason": ["re-measure"]})
        self.assertEqual(status, 303, payload.decode())
        new_id = int(headers["Location"].rsplit("/", 1)[1])
        return cid, sub_id, claim1, new_id

    def summary(self, claim_id):
        snap = from_jsonable(json.loads(self.store.get_sub_claim(claim_id)["snapshot_json"]))
        return snap["summary"]

    # 1
    def test_overpaid_named_on_correction(self):
        cid, sub_id, claim1, new_id = self.corrected()
        _, status, text = self.finish_claim(new_id, 45)
        self.assertNotEqual(status, 303, "certify without confirmation saved")
        self.assertIn("4,500", text)
        # refused certify leaves it submitted; confirm now
        form = {
            "certified_date": ["2026-02-06"],
            "main_received_date": [""],
            "certifier": ["مهندس"],
            "confirm_overpaid": ["1"],
        }
        status, _, payload, _ = self.post(f"/subclaims/{new_id}/certify", form)
        self.assertEqual(status, 303, payload.decode())
        status, text = self.get(f"/subclaims/{new_id}")
        self.assertIn("Overpaid", text)
        self.assertIn("4,500.00", text)
        totals = self.store.subcontractor_totals(cid, as_of="2026-03-01")
        self.assertEqual(totals["overpaid"], D("4500.00"))

    # 2
    def test_offset_next_claim(self):
        cid, sub_id, claim1, new_id = self.corrected()
        self.finish_claim(new_id, 45, confirm_overpaid=True)
        claim2, status, text = self.sub_claim(sub_id, ("2026-02-01", "2026-02-28"), 90)  # cum 135*100-4500 prev = 9000
        self.assertEqual(status, 303, text)
        s = self.summary(claim2)
        self.assertEqual(D(s["overpayment_offset"]), D("4500.00"))
        self.assertEqual(D(s["net_payable"]), D("4500.00"))
        self.assertEqual(D(s["overpaid_carried_cum"]), D("0.00"))
        status, _, payload, _ = self.pay(claim2, "4500.01", "PAY-2")
        self.assertNotEqual(status, 303)
        totals = self.store.subcontractor_totals(cid, as_of="2026-03-01")
        self.assertEqual(totals["outstanding"], D("4500.00"))
        self.assertEqual(totals["overdue"], D("4500.00"))

    # 5
    def test_recoverable_due_not_netted(self):
        cid, sub_id, claim1, new_id = self.corrected("recoverable_due")
        self.finish_claim(new_id, 45, confirm_overpaid=True)
        claim2, status, text = self.sub_claim(sub_id, ("2026-02-01", "2026-02-28"), 90)
        self.assertEqual(status, 303, text)
        self.assertEqual(D(self.summary(claim2)["net_payable"]), D("9000.00"))
        totals = self.store.subcontractor_totals(cid, as_of="2026-03-01")
        self.assertEqual(totals["overpaid"], D("4500.00"))
        self.assertLessEqual(totals["overdue"], max(D("0"), totals["outstanding"]))

    # 6
    def test_refuse_below_paid(self):
        cid, sub_id, claim1, new_id = self.corrected("refuse_below_paid")
        _, status, text = self.finish_claim(new_id, 45, confirm_overpaid=True)
        self.assertNotEqual(status, 303)
        for figure in ("9,000", "4,500"):
            self.assertIn(figure, text)

    # 7
    def test_no_rule_chosen_refuses(self):
        cid, sub_id, claim1, new_id = self.corrected(None)
        _, status, text = self.finish_claim(new_id, 45, confirm_overpaid=True)
        self.assertNotEqual(status, 303)
        self.assertIn("overpayment", text.lower())

    # 9
    def test_deduction_bypass_needs_confirm(self):
        cid, sub_id = self.setup_sub()
        status, _, payload, headers = self.post(
            f"/subcontractors/{sub_id}/claims", {"period_from": ["2026-01-01"], "period_to": ["2026-01-31"]}
        )
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        item = self.store.list_sub_items(sub_id)[0]
        self.post(f"/subclaims/{claim_id}/quantities", {f"qty_{item['id']}": ["90"], f"sheet_{item['id']}": ["MS"]})
        ded = {
            "kind": ["back_charge"],
            "item_code": [""],
            "qty": ["0"],
            "amount": ["1000.00"],
            "reason": ["Damage"],
            "notice_date": ["2026-02-01"],
            "remedial_action": ["Pay"],
            "reference": ["BC-1"],
        }
        status, *_ = self.post(f"/subclaims/{claim_id}/deductions", ded)
        self.assertEqual(status, 303)
        bypass = dict(ded, reason=["Damage (again)"], reference=["BC-2"])
        status, _, payload, _ = self.post(f"/subclaims/{claim_id}/deductions", bypass)
        self.assertNotEqual(status, 303)
        self.assertIn("BC-1", payload.decode())
        self.assertEqual(len(self.store.list_sub_deductions(claim_id)), 1)
        confirmed = dict(bypass, duplicate_confirmed=["1"], duplicate_note=["second repair invoice INV-9"])
        status, _, payload, _ = self.post(f"/subclaims/{claim_id}/deductions", confirmed)
        self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_sub_deductions(claim_id)
        self.assertEqual(len(rows), 2)
        self.assertIn("INV-9", str(rows[1].get("duplicate_note", "")))

    # 11
    def test_repay_reversed_keeps_history(self):
        cid, sub_id = self.setup_sub()
        claim1, status, text = self.sub_claim(sub_id, ("2026-01-01", "2026-01-31"), 90)
        self.pay(claim1, "9000.00")
        pay_id = self.store.list_sub_payments(claim1)[0]["id"]
        status, *_ = self.post(
            f"/subclaims/{claim1}/payments/{pay_id}/reverse",
            {"reason": ["wrong account"], "reversed_on": ["2026-02-11"]},
        )
        self.assertEqual(status, 303)
        status, _, payload, _ = self.pay(claim1, "4500.00")
        self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_sub_payments(claim1)
        self.assertEqual(len(rows), 2)
        reversed_rows = [r for r in rows if r["reversed"]]
        self.assertEqual(len(reversed_rows), 1)
        self.assertEqual(reversed_rows[0]["reverse_reason"], "wrong account")
        self.assertEqual(D(reversed_rows[0]["amount"]), D("9000.00"))

    # 12
    def test_deduction_withdraw_not_delete(self):
        cid, sub_id = self.setup_sub()
        status, _, payload, headers = self.post(
            f"/subcontractors/{sub_id}/claims", {"period_from": ["2026-01-01"], "period_to": ["2026-01-31"]}
        )
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        item = self.store.list_sub_items(sub_id)[0]
        self.post(f"/subclaims/{claim_id}/quantities", {f"qty_{item['id']}": ["90"], f"sheet_{item['id']}": ["MS"]})
        ded = {
            "kind": ["back_charge"],
            "item_code": [""],
            "qty": ["0"],
            "amount": ["1000.00"],
            "reason": ["Damage"],
            "notice_date": ["2026-02-01"],
            "remedial_action": ["Pay"],
            "reference": ["BC-1"],
        }
        self.post(f"/subclaims/{claim_id}/deductions", ded)
        ded_id = self.store.list_sub_deductions(claim_id)[0]["id"]
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/deductions/{ded_id}/delete", {"reason": ["entered twice"]}
        )
        self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_sub_deductions(claim_id)
        self.assertEqual(len(rows), 1, "withdrawn row must stay listed")
        self.assertTrue(rows[0].get("withdrawn_reason"))


if __name__ == "__main__":
    unittest.main()

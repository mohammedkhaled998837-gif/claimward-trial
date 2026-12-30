"""Huge deduction reasons and ghost sub-claim quantity.

A 100,385-char reason was stored on a main deduction, a sub
back-charge and a manual price adjustment with no named limit, and a
sub-claim quantities POST carrying qty_999385=7 silently dropped the
ghost quantity (main claim fixed in 341, sub path not).  Each must be
refused by name with nothing saved; a reason at the 50,000 limit and
the real quantities form keep working.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

HUGE = "X" * 50001
LIMIT = 50000


class Deduction385Fix398Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def claim_form(self, **extra):
        form = {
            "period_from": ["2027-02-01"],
            "period_to": ["2027-02-28"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{self.ids['A']}": ["5"],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        form.update(extra)
        return form

    def submitted_claim(self):
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", self.claim_form())
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-03-03"]})
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def sub_claim(self):
        sub_id = self.store.create_subcontract(
            self.cid,
            {
                "code": "SUB398",
                "name_ar": "باطن",
                "name_en": "Sub398",
                "scope_ar": "نطاق",
                "scope_en": "scope",
                "currency": "EGP",
                "due_rule": "after_main_received",
                "due_days": "7",
                "retention_pct": "5",
                "retention_release": "as written in subcontract",
                "advance_amount": "0",
                "advance_recovery_pct": "0",
                "rounding_rule": "line_half_up_2",
                "interest_basis": "Not agreed - show days late only",
                "delay_damages": "None - explicitly none",
                "tax_withholding": "None - explicitly none",
                "stated_price": "10000",
                "completion_date": "2027-03-31",
                "defects_end_date": "2028-03-31",
                "negative_net_rule": "carry_forward_excess",
                "tax_pct": "0",
                "delay_damages_amount": "0",
                "overpayment_rule": "",
            },
        )
        item_id = self.store.add_sub_item(
            sub_id,
            {
                "code": "S398",
                "description_ar": "بند",
                "description_en": "S398",
                "unit": "m",
                "contract_qty": "10",
                "rate": "100",
                "main_item_code": "A",
            },
        )
        claim_id = self.store.create_sub_claim(sub_id, "2027-02-01", "2027-02-28")
        return sub_id, item_id, claim_id

    def test_main_deduction_huge_reason_refused_named(self):
        claim_id = self.submitted_claim()
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/deductions", {"reason": [HUGE], "amount_deducted": ["100"]}
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("50001", text)
        self.assertIn(str(LIMIT), text)
        self.assertEqual(self.store.list_deductions(claim_id), [])
        # At the limit it is a real written reason and saves.
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/deductions", {"reason": ["Y" * LIMIT], "amount_deducted": ["100"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_deductions(claim_id)), 1)

    def test_price_adjustment_huge_reason_refused_named(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claims",
            self.claim_form(price_adjustment_manual=["100"], price_adjustment_reason=[HUGE]),
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("50001", text)
        self.assertIn(str(LIMIT), text)
        self.assertEqual(self.store.list_claims(self.cid), [])

    def test_sub_back_charge_huge_reason_refused_named(self):
        _, _, claim_id = self.sub_claim()
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/deductions",
            {
                "kind": ["back_charge"],
                "item_code": [""],
                "reason": [HUGE],
                "notice_date": ["2027-02-10"],
                "remedial_action": ["fix"],
                "reference": ["BC398"],
                "qty": ["0"],
                "amount": ["50"],
            },
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("50001", text)
        self.assertIn(str(LIMIT), text)
        self.assertEqual(self.store.list_sub_deductions(claim_id), [])

    def test_sub_ghost_quantity_refused_named_nothing_saved(self):
        _, item_id, claim_id = self.sub_claim()
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/quantities",
            {f"qty_{item_id}": ["5"], f"sheet_{item_id}": ["MS398"], "qty_999385": ["7"]},
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("999385", text)
        self.assertIn("does not exist", text)
        self.assertEqual(self.store.sub_claim_lines(claim_id), [])
        # The real form still saves.
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/quantities", {f"qty_{item_id}": ["5"], f"sheet_{item_id}": ["MS398"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.sub_claim_lines(claim_id)), 1)


if __name__ == "__main__":
    unittest.main()

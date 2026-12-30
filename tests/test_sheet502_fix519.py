"""Measurement sheets must back the claimed quantity, by name.

A sheet totalling 999 attached to a claim whose current quantity for
the item is 10 submitted and certified silently: the evidence and the
money disagreed and nothing said so.  Sheets are the measurement
evidence behind a claim quantity, so when the sheets attached to a
claim for an item do not total the claim's current quantity for that
item, submitting and certifying refuse by name -- item, sheet total,
claimed current quantity -- until the user confirms the difference
explicitly (confirm_sheet_mismatch), for example when only part of
the work was sheeted or more was measured than is being claimed.
Items with no sheets are untouched: evidence stays optional.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Sheet502Fix519Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def make_claim(self, current_a="10"):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        form = {
            "period_from": ["2027-03-01"],
            "period_to": ["2027-03-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "prepared_by": ["Sara Adel"],
            "consultant_name": ["Nile Consulting"],
            f"current_{self.ids['A']}": [current_a],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def add_sheet(self, claim_id, quantity):
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/measurement-sheets",
            {
                "item_id": [str(self.ids["A"])],
                "location": ["محور 1"],
                "dimensions": [""],
                "count": [""],
                "quantity": [quantity],
                "measured_on": [""],
                "measured_by": [""],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def submit(self, claim_id, confirm=False):
        form = {"submitted_date": ["2027-04-01"]}
        if confirm:
            form["confirm_sheet_mismatch"] = ["1"]
        return self.post(f"/claims/{claim_id}/submit", form)

    def certify(self, claim_id, confirm=False):
        form = {"certificate_date": ["2027-04-05"]}
        if confirm:
            form["confirm_sheet_mismatch"] = ["1"]
        return self.post(f"/claims/{claim_id}/certify", form)

    def test_sheet_total_over_claimed_refused_until_confirmed(self):
        claim = self.make_claim(current_a="10")
        self.add_sheet(claim, "999")
        status, _, payload, _ = self.submit(claim)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("999", text)
        self.assertIn("10", text)
        self.assertIn("confirm_sheet_mismatch", text)
        self.assertEqual(self.store.get_claim(claim)["status"], "draft")
        status, _, payload, _ = self.submit(claim, confirm=True)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.certify(claim)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("confirm_sheet_mismatch", text)
        self.assertEqual(self.store.get_claim(claim)["status"], "submitted")
        status, _, payload, _ = self.certify(claim, confirm=True)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_claim(claim)["status"], "certified")

    def test_partial_sheet_total_refused_by_name(self):
        claim = self.make_claim(current_a="10")
        self.add_sheet(claim, "4")
        status, _, payload, _ = self.submit(claim)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("4", text)
        self.assertIn("10", text)
        self.assertEqual(self.store.get_claim(claim)["status"], "draft")

    def test_sheets_totalling_claimed_quantity_pass(self):
        claim = self.make_claim(current_a="10")
        self.add_sheet(claim, "4")
        self.add_sheet(claim, "6")
        status, _, payload, _ = self.submit(claim)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.certify(claim)
        self.assertEqual(status, 303, payload.decode())

    def test_no_sheets_unchanged(self):
        claim = self.make_claim(current_a="10")
        status, _, payload, _ = self.submit(claim)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.certify(claim)
        self.assertEqual(status, 303, payload.decode())


if __name__ == "__main__":
    unittest.main()

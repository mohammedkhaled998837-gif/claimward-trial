"""Manual price adjustment larger than the whole contract needs
an explicit sanity confirm before it enters the money.

A draft claim with item gross 40,000 on a 200,000 contract carried
a manual price adjustment of 999,999 (with a written reason) and
submitted and certified with no confirm_sanity asked: certified
net 973,999.05, cumulative certified 550% of the contract.  The
claim-gross guard only fires past 10x the contract value, so a
single manual amount several times the whole contract slipped
through silently.  Same sanity class as claim gross / variation
order / prolongation: a manual price-adjustment amount whose
absolute value exceeds the revised contract value needs explicit
confirm_sanity at submit and again at certify (the two points
where it enters the money).  A draft may hold it, and an ordinary
manual amount needs no confirm.
"""

import re
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class PriceAdj534Fix546Test(unittest.TestCase):
    # CONTRACT_FORM: contract_amount 300,000; BOQ A 100x1000,
    # B 200x500, C 50x2000 (total 300,000).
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

    def make_claim(self, manual, reason="تصحيح مؤشر متفق عليه"):
        # Item gross: A current 10 x 1000 = 10,000.
        form = {
            "period_from": ["2027-03-01"],
            "period_to": ["2027-03-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "prepared_by": ["Sara Adel"],
            "consultant_name": ["Nile Consulting"],
            "price_adjustment_manual": [manual],
            "price_adjustment_reason": [reason],
            f"current_{self.ids['A']}": ["10"],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def form_block(self, claim_id, action):
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}", {}, None)
        self.assertEqual(status, 200)
        page = payload.decode()
        match = re.search(rf"action='/claims/{claim_id}/{action}'.*?</form>", page, re.S)
        self.assertIsNotNone(match, f"no {action} form on claim page")
        return match.group(0)

    def test_huge_manual_needs_confirm_at_submit_and_certify(self):
        claim_id = self.make_claim("999999")
        # The confirm control is on the submit form itself, not only
        # beside blank-quantity items.
        self.assertIn("confirm_sanity", self.form_block(claim_id, "submit"))
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-04-03"]})
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("confirm_sanity", text)
        self.assertIn("999,999", text)
        self.assertIn("300,000", text)
        self.assertEqual(self.store.get_claim(claim_id)["status"], "draft")
        # Explicit confirm submits it exactly as written.
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/submit", {"submitted_date": ["2027-04-03"], "confirm_sanity": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "submitted")
        # Certify asks again: that is where the money is certified.
        self.assertIn("confirm_sanity", self.form_block(claim_id, "certify"))
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-04-10"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("confirm_sanity", payload.decode())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "submitted")
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/certify", {"certificate_date": ["2027-04-10"], "confirm_sanity": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "certified")

    def test_huge_negative_manual_needs_confirm_at_submit(self):
        claim_id = self.make_claim("-999999")
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-04-03"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("confirm_sanity", payload.decode())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "draft")

    def test_ordinary_manual_needs_no_confirm(self):
        claim_id = self.make_claim("5000")
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-04-03"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-04-10"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "certified")


if __name__ == "__main__":
    unittest.main()

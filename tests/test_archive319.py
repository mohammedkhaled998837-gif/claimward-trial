"""An archived contract must not silently keep operating.

Archived contracts are excluded from the portfolio, so a new claim or
payment recorded on one lands hidden.  Both must be refused by name
with nothing saved; unarchiving (the screen correction path) makes
the same actions work again.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Archive319Test(unittest.TestCase):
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

    def claim_form(self, qty="5"):
        return {
            "period_from": ["2027-02-01"],
            "period_to": ["2027-02-28"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{self.ids['A']}": [qty],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }

    def archive(self, flag="1", reason="خلص 326"):
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/archive", {"archived": [flag], "reason": [reason]})
        self.assertEqual(status, 303, payload.decode())

    def test_new_claim_on_archived_refused_named_nothing_saved(self):
        self.archive()
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claims", self.claim_form())
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("archived", text)
        self.assertIn("Nothing was saved", text)
        self.assertEqual(self.store.list_claims(self.cid), [])
        # Store guard too: no path creates a claim on an archived contract.
        with self.assertRaises(ValueError) as ctx:
            self.store.create_claim(self.cid, "2027-02-01", "2027-02-28", False, 0, 0, 0, {self.ids["A"]: Decimal("5")})
        self.assertIn("archived", str(ctx.exception))
        self.assertEqual(self.store.list_claims(self.cid), [])
        # Unarchive from the screen, then the same claim works.
        self.archive("0", "رجوع 326")
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claims", self.claim_form())
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_claims(self.cid)), 1)

    def test_payment_on_archived_refused_named_nothing_saved(self):
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", self.claim_form())
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-02-28"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-03-05"]})
        self.assertEqual(status, 303, payload.decode())
        self.archive()
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments",
            {"reference": ["PAY326"], "date_paid": ["2027-03-10"], "amount": ["1"], f"alloc_{claim_id}": ["1"]},
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("archived", text)
        self.assertEqual(self.store.list_payments(self.cid), [])
        # Unarchive, then the same payment reference still works.
        self.archive("0", "رجوع 326")
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments",
            {"reference": ["PAY326"], "date_paid": ["2027-03-10"], "amount": ["1"], f"alloc_{claim_id}": ["1"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_payments(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

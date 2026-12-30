"""Returned-claim written reason past the text limit.

Month step 8: a returned claim records the return date and the
written reason, and the submitted version stays preserved.  The
other written reasons on a claim (consultant deduction,
price adjustment) refuse past 50,000 characters naming the actual
length; the return reason was stored at any length, so one paste
accident lands on the claim page, its CSV and the audit trail.
It must refuse by name with nothing changed; a reason at the
limit is a real written reason and records, and undoing that
return still works from the screen.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

LIMIT = 50000


class ReturnReasonCapTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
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
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        self.claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(f"/claims/{self.claim_id}/submit", {"submitted_date": ["2027-03-03"]})
        self.assertEqual(status, 303, payload.decode())

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def test_over_limit_return_reason_refused_named_nothing_changes(self):
        status, _, payload, _ = self.post(
            f"/claims/{self.claim_id}/return",
            {"return_date": ["2027-03-10"], "return_reason": ["X" * (LIMIT + 1)]},
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("return reason", text)
        self.assertIn(str(LIMIT + 1), text)
        self.assertIn(str(LIMIT), text)
        claim = self.store.get_claim(self.claim_id)
        self.assertEqual(claim["status"], "submitted")
        self.assertEqual(claim["return_reason"], "")
        self.assertEqual(claim["returned_date"], "")

    def test_at_limit_return_reason_records_and_undo_works(self):
        status, _, payload, _ = self.post(
            f"/claims/{self.claim_id}/return",
            {"return_date": ["2027-03-10"], "return_reason": ["Y" * LIMIT]},
        )
        self.assertEqual(status, 303, payload.decode())
        claim = self.store.get_claim(self.claim_id)
        self.assertEqual(claim["status"], "returned")
        self.assertEqual(len(claim["return_reason"]), LIMIT)
        status, _, payload, _ = self.post(f"/claims/{self.claim_id}/undo-return")
        self.assertEqual(status, 303, payload.decode())
        claim = self.store.get_claim(self.claim_id)
        self.assertEqual(claim["status"], "submitted")
        self.assertEqual(claim["return_reason"], "")


if __name__ == "__main__":
    unittest.main()

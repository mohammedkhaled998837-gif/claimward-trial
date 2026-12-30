"""Recorded claim dates must keep chronology.

A claim for February cannot be recorded as submitted in January, and
its certificate cannot predate the recorded submission.  Refusals name
both dates and store nothing; same-day submission/certification works.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Dates209Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def make_claim(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        form = {
            "period_from": ["2027-02-01"],
            "period_to": ["2027-02-28"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "prepared_by": ["Sara Adel"],
            "consultant_name": ["Nile Consulting"],
            f"current_{ids['A']}": ["5"],
            f"current_{ids['B']}": ["0"],
            f"current_{ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def test_submit_before_period_and_certify_before_submit_refused(self):
        claim_id = self.make_claim()
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-01-15"]})
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("2027-01-15", text)
        self.assertIn("2027-02-01", text)
        claim = self.store.get_claim(claim_id)
        self.assertEqual(claim["status"], "draft")
        self.assertEqual(claim.get("submitted_date") or "", "")

        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-02-28"]})
        self.assertEqual(status, 303, payload.decode())

        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2026-12-01"]})
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("2026-12-01", text)
        self.assertIn("2027-02-28", text)
        claim = self.store.get_claim(claim_id)
        self.assertEqual(claim["status"], "submitted")
        self.assertEqual(claim.get("certificate_date") or "", "")

        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-02-28"]})
        self.assertEqual(status, 303, payload.decode())
        claim = self.store.get_claim(claim_id)
        self.assertEqual(claim["status"], "certified")
        self.assertEqual(claim["certificate_date"], "2027-02-28")

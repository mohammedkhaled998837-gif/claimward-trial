"""What the engineer needs after the final checklist.

Hand figures: BOQ A100x1000 B200x500 C50x2000 = 300,000. Interim
claim for the full quantities: gross 300,000, retention 5% = 15,000
held. Final claim (no new work): half released at completion
(GCC 50.2) = 7,500, still held 7,500.
Completion certificate 2027-04-09 + 12 defects months = defects period
ends 2028-04-09; at as-of 2028-03-10 that is 30 days left. The date
and held amount must be visible on the final checklist closing block
and as the portfolio next action date, not only as a refusal when the
engineer tries to create the release claim too early.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class AfterFinalTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["retention_release_mode"] = ["half_at_completion"]
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.import_boq()
        self.certify_interim()
        self.certify_final()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def import_boq(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())

    def certify_interim(self):
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        form = {
            "period_from": ["2027-02-01"],
            "period_to": ["28/02/2027"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{ids['A']}": ["100"],
            f"current_{ids['B']}": ["200"],
            f"current_{ids['C']}": ["50"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-03-01"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-03-05"]})
        self.assertEqual(status, 303, payload.decode())

    def certify_final(self):
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        form = {
            "period_from": ["2027-03-01"],
            "period_to": ["31/03/2027"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["yes"],
            "completion_certificate_date": ["2027-04-09"],
            f"current_{ids['A']}": ["0"],
            f"current_{ids['B']}": ["0"],
            f"current_{ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-04-10"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-04-15"]})
        self.assertEqual(status, 303, payload.decode())

    def test_portfolio_next_action_carries_defects_end_date(self):
        row = self.store.portfolio("2028-03-10")["contracts"][0]
        self.assertEqual(row["stage"], "defects")
        self.assertEqual(row["retention_held"], Decimal("7500.00"))
        self.assertEqual(row["next_action"], "retention_release_due")
        self.assertEqual(row["next_action_date"], "2028-04-09")
        self.assertEqual(row["defects_end_date"], "2028-04-09")
        self.assertEqual(row["defects_days_left"], 30)

    def test_checklist_closing_names_release_date_amount_and_days(self):
        status, _, payload, _ = self.app.handle(
            "GET", f"/contracts/{self.cid}/final-checklist?as_of=2028-03-10", {}, None
        )
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("2028-04-09", text)
        self.assertIn("7,500.00", text)
        self.assertIn("30", text)
        # after the date passes it says overdue, still naming the amount
        status, _, payload, _ = self.app.handle(
            "GET", f"/contracts/{self.cid}/final-checklist?as_of=2028-04-20", {}, None
        )
        text = payload.decode()
        self.assertIn("2028-04-09", text)
        self.assertIn("11", text)

    def test_workload_counts_defects_deadline(self):
        people = self.store.workload("2028-03-10")
        self.assertTrue(people)
        self.assertTrue(all(p["deadlines_next_90_days"] >= 1 for p in people))


if __name__ == "__main__":
    unittest.main()

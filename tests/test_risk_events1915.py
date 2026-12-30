"""Risk events register (SPD GCC 11-12).

Hand figures: start 2027-01-01, completion 2027-12-31, DLC
2028-12-31. A property_other unavoidable 2027-03-01 EGP
10000 Employer 11.1(a). B works employer fault 2027-04-01
EGP 50000 Employer 11.1(b). C equipment other 2027-05-01
EGP 7000 Contractor 12.1. D works other 2028-02-01 EGP
20000 Employer 11.2. E plant defect at completion
2028-03-01 EGP 9000 Contractor 11.2 exception. F materials
other 2029-01-15 EGP 4000 outside period. Totals standing
6 employer 3 contractor 2 outside 1 rectified 0 awaiting 5
EGP employer 80000 contractor 16000. Rectify B: rectified
1 awaiting 4.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class RiskEvents1915Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["RISK-1915"],
            "subject": ["property_other"],
            "cause": ["unavoidable_site_use"],
            "event_date": ["2027-03-01"],
            "start_date": ["2027-01-01"],
            "completion_date": ["2027-12-31"],
            "defects_liability_certificate_date": ["2028-12-31"],
            "estimated_cost": ["10000"],
            "currency": ["EGP"],
            "description": ["neighbour wall cracked by unavoidable site use"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/risk-events", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/risk-events/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        for over in (
            {},
            {
                "reference": ["RISK-1915B"],
                "subject": ["works"],
                "cause": ["employer_fault_design"],
                "event_date": ["2027-04-01"],
                "estimated_cost": ["50000"],
                "description": ["works damaged by employer design fault"],
            },
            {
                "reference": ["RISK-1915C"],
                "subject": ["equipment"],
                "cause": ["other"],
                "event_date": ["2027-05-01"],
                "estimated_cost": ["7000"],
                "description": ["equipment damaged on site"],
            },
            {
                "reference": ["RISK-1915D"],
                "subject": ["works"],
                "cause": ["other"],
                "event_date": ["2028-02-01"],
                "estimated_cost": ["20000"],
                "description": ["works damaged after completion"],
            },
            {
                "reference": ["RISK-1915E"],
                "subject": ["plant"],
                "cause": ["defect_existed_at_completion"],
                "event_date": ["2028-03-01"],
                "estimated_cost": ["9000"],
                "description": ["plant loss from defect existing at completion"],
            },
            {
                "reference": ["RISK-1915F"],
                "subject": ["materials"],
                "cause": ["other"],
                "event_date": ["2029-01-15"],
                "estimated_cost": ["4000"],
                "description": ["materials damaged after DLC issued"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures_and_rectification(self):
        self.build()
        totals = self.store.risk_event_totals(self.cid)
        self.assertEqual(totals["standing"], 6)
        self.assertEqual(totals["employer"], 3)
        self.assertEqual(totals["contractor"], 2)
        self.assertEqual(totals["outside_period"], 1)
        self.assertEqual(totals["rectified"], 0)
        self.assertEqual(totals["awaiting_rectification"], 5)
        self.assertEqual(totals["currencies"]["EGP"]["employer"], "80000")
        self.assertEqual(totals["currencies"]["EGP"]["contractor"], "16000")
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/risk-events")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 11.1(a)", text)
        self.assertIn("GCC 11.2", text)
        self.assertIn("GCC 12.1", text)
        rows = self.store.list_risk_events(self.cid)
        row_b = [r for r in rows if r["reference"] == "RISK-1915B"][0]
        # rectification before the event refused named
        status, _, payload, _ = self.act(row_b["id"], "rectify", rectified_date="2027-03-01", actual_cost="48000")
        self.assertEqual(status, 400)
        self.assertEqual(self.store.risk_event_totals(self.cid)["rectified"], 0)
        status, _, payload, _ = self.act(row_b["id"], "rectify", rectified_date="2027-04-20", actual_cost="48000")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.risk_event_totals(self.cid)
        self.assertEqual(totals["rectified"], 1)
        self.assertEqual(totals["awaiting_rectification"], 4)
        # not twice
        status, _, payload, _ = self.act(row_b["id"], "rectify", rectified_date="2027-04-21", actual_cost="1")
        self.assertEqual(status, 400)
        # withdraw restores awaiting
        status, _, payload, _ = self.act(row_b["id"], "withdraw-rectification", reason="rectification not accepted")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.risk_event_totals(self.cid)["awaiting_rectification"], 5)

    def test_refusals_store_nothing(self):
        self.build()
        for over in (
            {"reference": ["risk-1915\u2060"]},
            {"reference": ["RISK-NEW"], "subject": [""]},
            {"reference": ["RISK-NEW"], "cause": [""]},
            {"reference": ["RISK-NEW"], "estimated_cost": [""]},
            {"reference": ["RISK-NEW"], "estimated_cost": ["-1"]},
            {"reference": ["RISK-NEW"], "currency": [""]},
            {"reference": ["RISK-NEW"], "event_date": [""]},
            {"reference": ["RISK-NEW"], "start_date": [""]},
            {"reference": ["RISK-NEW"], "completion_date": ["2026-12-31"]},
            {"reference": ["RISK-NEW"], "defects_liability_certificate_date": ["2027-06-30"]},
            {"reference": ["RISK-NEW"], "description": [""]},
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.risk_event_totals(self.cid)["standing"], 6)

    def test_cancel_restore_and_correct(self):
        self.build()
        row = [r for r in self.store.list_risk_events(self.cid) if r["reference"] == "RISK-1915"][0]
        status, _, payload, _ = self.act(
            row["id"],
            "correct",
            estimated_cost="10500.25",
            currency="EGP",
            description="neighbour wall estimate corrected",
            reason="surveyor figure",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.risk_event_totals(self.cid)
        self.assertEqual(totals["currencies"]["EGP"]["employer"], "80500.25")
        status, _, payload, _ = self.act(row["id"], "cancel", reason="entered twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.risk_event_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["employer"], 2)
        status, _, payload, _ = self.act(row["id"], "restore", reason="not a duplicate")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.risk_event_totals(self.cid)["employer"], 3)


if __name__ == "__main__":
    unittest.main()

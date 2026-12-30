"""Insurance register (SPD GCC 13.1).

Hand figures: INS-1347 works cover 660,000 EGP, deductible 5,000,
cover 2027-01-01..2028-09-29, delivered and PM-approved 2026-12-31,
Start Date 2027-01-01 (before Start Date).  Events equipment,
property and injury have no standing policy and are named.
INS-1347-B injury delivered 2027-01-01, the Start Date itself:
named not before the Start Date.  Certified final claim completion
certificate 2027-04-09 + 12 defects months = defects period end
2028-04-09; a policy ending 2028-04-01 is 8 days short, named.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Insurance1347Test(unittest.TestCase):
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
        if path.endswith("/submit"):
            form.setdefault("submitted_date", ["2027-04-15"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2027-04-20"])
            form.setdefault("confirm_negative_net", ["1"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path, query=None):
        return self.app.handle("GET", path, query or {}, None)

    def record(self, **over):
        form = {
            "reference": ["INS-1347"],
            "event_kind": ["works"],
            "other_event": [""],
            "insurer": ["Insurer1347"],
            "joint_names": ["yes"],
            "amount": ["660000"],
            "deductible": ["5000"],
            "currency": ["جنيه مصري EGP"],
            "cover_from": ["2027-01-01"],
            "cover_to": ["2028-09-29"],
            "delivered_date": ["2026-12-31"],
            "approval_date": ["2026-12-31"],
            "start_date": ["2027-01-01"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/insurance", form)

    def page(self, suffix=""):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/insurance{suffix}")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_missing_events_and_start_date(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_insurance_policies(self.cid)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["amount"], "660000")
        self.assertEqual(rows[0]["deductible"], "5000")
        text = self.page()
        for needle in ("660,000.00", "5,000.00", "before the Start Date"):
            self.assertIn(needle, text)
        for missing in ("Equipment", "other property", "personal injury"):
            self.assertIn(missing, text)
        self.assertIn("no completion certificate", text)
        status, _, payload, _ = self.record(
            reference=["INS-1347-B"],
            event_kind=["injury"],
            amount=["100000"],
            deductible=["0"],
            delivered_date=["2027-01-01"],
            approval_date=[""],
        )
        self.assertEqual(status, 303, payload.decode())
        text = self.page()
        self.assertIn("not before the Start Date", text)
        self.assertIn("not yet approved", text)

    def test_refusals_store_nothing(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        cases = [
            ({"reference": [" ins-1347 "]}, "ins-1347"),
            ({"reference": ["INS-2"], "event_kind": [""]}, "event"),
            ({"reference": ["INS-3"], "event_kind": ["other"], "other_event": [""]}, "other"),
            ({"reference": ["INS-4"], "joint_names": [""]}, "joint"),
            ({"reference": ["INS-5"], "deductible": [""]}, "deductible"),
            ({"reference": ["INS-6"], "amount": ["0"]}, "amount"),
            ({"reference": ["INS-7"], "cover_to": ["2026-12-31"]}, "cover"),
            ({"reference": ["INS-8"], "approval_date": ["2026-12-30"]}, "approval"),
            ({"reference": ["INS-9"], "currency": [""]}, "currency"),
            ({"reference": [""], "insurer": [""]}, "reference"),
        ]
        for over, needle in cases:
            status, _, payload, _ = self.record(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode().lower())
        self.assertEqual(len(self.store.list_insurance_policies(self.cid)), 1)

    def test_correct_cancel_restore_and_defects_end_shortfall(self):
        self.record(cover_to=["2028-04-01"])
        row = self.store.list_insurance_policies(self.cid)[0]
        status, _, payload, _ = self.post(
            f"/insurance/{row['id']}/correct",
            {
                "amount": ["700000"],
                "deductible": ["6000"],
                "cover_to": ["2028-04-01"],
                "approval_date": ["2026-12-31"],
                "reason": ["endorsement 1347"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.list_insurance_policies(self.cid)[0]
        self.assertEqual(row["amount"], "700000")
        self.assertIn("endorsement 1347", row["history"])
        # Certified final claim: certificate 2027-04-09, 12 defects
        # months in CONTRACT_FORM => defects period end 2028-04-09.
        status, _, payload, headers = self.post(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": ["2027-04-01"],
                "period_to": ["2027-04-09"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["yes"],
                "completion_certificate_date": ["2027-04-09"],
                "acceleration_days_paid": ["0"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        for action in ("submit", "certify"):
            status, _, payload, _ = self.post(f"/claims/{claim_id}/{action}", {})
            self.assertEqual(status, 303, payload.decode())
        text = self.page()
        self.assertIn("2028-04-09", text)
        self.assertIn("8 days short", text)
        text = self.page("?as_of=2028-04-02")
        self.assertIn("expired", text.lower())
        status, _, payload, _ = self.post(f"/insurance/{row['id']}/cancel", {"reason": ["replaced"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/insurance/{row['id']}/cancel", {"reason": ["again"]})
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(f"/insurance/{row['id']}/restore", {"reason": [""]})
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(f"/insurance/{row['id']}/restore", {"reason": ["back"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.list_insurance_policies(self.cid)[0]["status"], "standing")


if __name__ == "__main__":
    unittest.main()

"""Safety officer supervision register (Appendix B(e)(i)).

Hand figures: SO-1 20d 4F 6P reported, SO-2 18/3/5
reported, SO-3 22/5/7 not_reported, SO-4 15/2/4 reported,
SO-5 10/1/3 not_reported. Standing 5, days 85, full 15,
partial 25, reported 3, not_reported 2. Cancel SO-5:
4, days 75, full 14, partial 22, reported 3, not 1.
Correct SO-3 full 5->6 and reported: full 16, reported 4,
not 1, history keeps not_reported.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SafetyOfficer2476Test(unittest.TestCase):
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
            "reference": ["SO-1"],
            "safety_officer": ["Officer A"],
            "reporting_period": ["2027-02"],
            "days_worked": ["20"],
            "full_inspections": ["4"],
            "partial_inspections": ["6"],
            "reports_state": ["reported"],
            "reports": ["weekly report to project management"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/safety-officer", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="SO-2",
                safety_officer="Officer B",
                days_worked="18",
                full_inspections="3",
                partial_inspections="5",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SO-3",
                safety_officer="Officer C",
                days_worked="22",
                full_inspections="5",
                partial_inspections="7",
                reports_state="not_reported",
                reports="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SO-4",
                safety_officer="Officer D",
                days_worked="15",
                full_inspections="2",
                partial_inspections="4",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SO-5",
                safety_officer="Officer E",
                days_worked="10",
                full_inspections="1",
                partial_inspections="3",
                reports_state="not_reported",
                reports="",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/safety-officer")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.safety_officer_totals(self.cid)
        return (
            t["standing"],
            t["days_worked"],
            t["full_inspections"],
            t["partial_inspections"],
            t["reported"],
            t["not_reported"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 85, 15, 25, 3, 2))
        body = self.page()
        self.assertIn("Appendix B(e)(i)", body)
        self.assertIn("safety officer", body)
        rows = {r["reference"]: r for r in self.store.list_safety_officer(self.cid)}
        status, *_ = self.post(f"/safety-officer/{rows['SO-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 75, 14, 22, 3, 1))
        status, *_ = self.post(f"/safety-officer/{rows['SO-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/safety-officer/{rows['SO-3']['id']}/correct",
            {
                "days_worked": ["22"],
                "full_inspections": ["6"],
                "partial_inspections": ["7"],
                "reports_state": ["reported"],
                "reports": ["report sent to construction management"],
                "reason": ["report filed, one full inspection missed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 85, 16, 25, 4, 1))
        row = self.store.get_safety_officer(rows["SO-3"]["id"])
        self.assertIn("not_reported", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "SO-9", "safety_officer": ""},
            {"reference": "SO-9", "reporting_period": ""},
            {"reference": "SO-9", "days_worked": ""},
            {"reference": "SO-9", "days_worked": "-1"},
            {"reference": "SO-9", "full_inspections": "2.5"},
            {"reference": "SO-9", "partial_inspections": "x"},
            {"reference": "SO-9", "reports_state": ""},
            {"reference": "SO-9", "reports_state": "assumed"},
            {"reference": "SO-9", "reports": ""},
            {"reference": "SO-9", "reports_state": "not_reported"},
            {"reference": " so-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.safety_officer_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle("POST", f"/contracts/{self.cid}/safety-officer", {"reference": ["SO-1"]}, None)
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

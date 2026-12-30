"""Sociologist supervision register (Appendix B(j)(ii)).

Hand figures: SO-1 18d 6P 4F reported, SO-2 15/5/3
reported, SO-3 0/0/0 not_reported, SO-4 20/8/5 reported,
SO-5 12/4/2 reported. Standing 5, days 65, partial 23,
full 14, reported 4, not_reported 1. Cancel SO-5:
4, days 53, partial 19, full 12. Correct SO-3 to
10/3/2 reported: days 75, partial 26, full 16,
reported 5, not 0, history keeps not_reported.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Sociologist2572Test(unittest.TestCase):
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
            "sociologist": ["Sociologist A"],
            "reporting_period": ["2027-02"],
            "days_worked": ["18"],
            "partial_inspections": ["6"],
            "full_inspections": ["4"],
            "inspection_areas": ["work camp 3, accommodations 2, clinic 1"],
            "highlights": ["camp visit; no violations observed"],
            "reports_state": ["reported"],
            "reports": ["weekly report to social specialist"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/sociologist", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="SO-2",
                sociologist="Sociologist B",
                days_worked="15",
                partial_inspections="5",
                full_inspections="3",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SO-3",
                sociologist="Sociologist C",
                days_worked="0",
                partial_inspections="0",
                full_inspections="0",
                inspection_areas="",
                highlights="",
                reports_state="not_reported",
                reports="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SO-4",
                sociologist="Sociologist D",
                days_worked="20",
                partial_inspections="8",
                full_inspections="5",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SO-5",
                sociologist="Sociologist E",
                days_worked="12",
                partial_inspections="4",
                full_inspections="2",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/sociologist")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.sociologist_totals(self.cid)
        return (
            t["standing"],
            t["days_worked"],
            t["partial_inspections"],
            t["full_inspections"],
            t["reported"],
            t["not_reported"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 65, 23, 14, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(j)(ii)", body)
        self.assertIn("sociologist", body)
        self.assertIn("not yet recorded", body)
        rows = {r["reference"]: r for r in self.store.list_sociologist(self.cid)}
        status, *_ = self.post(f"/sociologist/{rows['SO-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 53, 19, 12, 3, 1))
        status, *_ = self.post(f"/sociologist/{rows['SO-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/sociologist/{rows['SO-3']['id']}/correct",
            {
                "days_worked": ["10"],
                "partial_inspections": ["3"],
                "full_inspections": ["2"],
                "inspection_areas": ["community centers 2, road section 1"],
                "highlights": ["community meeting held"],
                "reports_state": ["reported"],
                "reports": ["report sent to site management"],
                "reason": ["sociologist started, report filed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 75, 26, 16, 5, 0))
        row = self.store.get_sociologist(rows["SO-3"]["id"])
        self.assertIn("not_reported", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "SO-9", "sociologist": ""},
            {"reference": "SO-9", "reporting_period": ""},
            {"reference": "SO-9", "days_worked": ""},
            {"reference": "SO-9", "days_worked": "-1"},
            {"reference": "SO-9", "partial_inspections": "2.5"},
            {"reference": "SO-9", "full_inspections": "x"},
            {"reference": "SO-9", "inspection_areas": ""},
            {"reference": "SO-9", "highlights": ""},
            {"reference": "SO-9", "reports_state": ""},
            {"reference": "SO-9", "reports_state": "assumed"},
            {"reference": "SO-9", "reports": ""},
            {"reference": "SO-9", "reports_state": "not_reported"},
            {"reference": " so-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.sociologist_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle("POST", f"/contracts/{self.cid}/sociologist", {"reference": ["SO-1"]}, None)
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

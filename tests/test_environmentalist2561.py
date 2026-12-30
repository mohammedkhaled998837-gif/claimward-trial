"""Environmentalist supervision register (Appendix B(j)(i)).

Hand figures: EV-1 days 18 reported, EV-2 15 reported,
EV-3 0 not_reported, EV-4 20 reported, EV-5 12
reported. Standing 5, days 65, reported 4,
not_reported 1. Cancel EV-5: 4/53/3/1, restore back.
Correct EV-3 to days 6 reported: days 71, reported 5,
not_reported 0, history keeps not_reported.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Environmentalist2561Test(unittest.TestCase):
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
            "reference": ["EV-1"],
            "reporting_period": ["2027-02"],
            "environmentalist": ["Mona Adel"],
            "days_worked": ["18"],
            "areas_inspected": ["road section 4, work camp 2, quarries 1"],
            "highlights": ["dust violation at quarry, watering ordered"],
            "reports_state": ["reported"],
            "reports": ["weekly report to site management 2027-02-26"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/environmentalist", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="EV-2", days_worked="15")[0], 303)
        self.assertEqual(
            self.create(
                reference="EV-3",
                days_worked="0",
                areas_inspected="none inspected",
                highlights="no activities",
                reports_state="not_reported",
                reports="",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="EV-4", days_worked="20")[0], 303)
        self.assertEqual(self.create(reference="EV-5", days_worked="12")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/environmentalist")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.environmentalist_totals(self.cid)
        return (t["standing"], t["days_worked"], t["reported"], t["not_reported"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 65, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(j)(i)", body)
        self.assertIn("environmentalist", body.lower())
        rows = {r["reference"]: r for r in self.store.list_environmentalist(self.cid)}
        status, *_ = self.post(f"/environmentalist/{rows['EV-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 53, 3, 1))
        status, *_ = self.post(f"/environmentalist/{rows['EV-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/environmentalist/{rows['EV-3']['id']}/correct",
            {
                "environmentalist": ["Mona Adel"],
                "days_worked": ["6"],
                "areas_inspected": ["borrow areas 2"],
                "highlights": ["erosion controls checked"],
                "reports_state": ["reported"],
                "reports": ["report to environmental specialist"],
                "reason": ["reports filed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 71, 5, 0))
        row = self.store.get_environmentalist(rows["EV-3"]["id"])
        self.assertIn("not_reported", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "EV-9", "reporting_period": ""},
            {"reference": "EV-9", "environmentalist": ""},
            {"reference": "EV-9", "days_worked": ""},
            {"reference": "EV-9", "days_worked": "-1"},
            {"reference": "EV-9", "days_worked": "4.5"},
            {"reference": "EV-9", "areas_inspected": ""},
            {"reference": "EV-9", "highlights": ""},
            {"reference": "EV-9", "reports_state": ""},
            {"reference": "EV-9", "reports_state": "assumed"},
            {"reference": "EV-9", "reports": ""},
            {"reference": "EV-9", "reports_state": "not_reported"},
            {"reference": " ev-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.environmentalist_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/environmentalist",
            {"reference": ["EV-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

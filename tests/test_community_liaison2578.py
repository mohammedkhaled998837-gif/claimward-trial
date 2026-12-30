"""Community liaison supervision register (Appendix B(j)(iii)).

Hand figures: CL-1 days 18 hours 90 people 140 reported,
CL-2 15/75/110 reported, CL-3 0/0/0 not_reported,
CL-4 20/100/165 reported, CL-5 12/60/85 reported.
Standing 5, days 65, hours 325, people 500, reported 4,
not_reported 1. Cancel CL-5: 4/53/265/415/3/1, restore
back. Correct CL-3 to 10/50/70 reported: days 75, hours
375, people 570, reported 5, not_reported 0, history
keeps not_reported.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class CommunityLiaison2578Test(unittest.TestCase):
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
            "reference": ["CL-1"],
            "reporting_period": ["2027-02"],
            "liaison_persons": ["Liaison team A"],
            "days_worked": ["18"],
            "center_hours": ["90"],
            "people_met": ["140"],
            "highlights": ["water point queue raised"],
            "reports_state": ["reported"],
            "reports": ["report to site management 2027-02-20"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/community-liaison", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="CL-2", days_worked="15", center_hours="75", people_met="110")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="CL-3",
                days_worked="0",
                center_hours="0",
                people_met="0",
                highlights="center closed for repairs",
                reports_state="not_reported",
                reports="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="CL-4", days_worked="20", center_hours="100", people_met="165")[0],
            303,
        )
        self.assertEqual(
            self.create(reference="CL-5", days_worked="12", center_hours="60", people_met="85")[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/community-liaison")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.community_liaison_totals(self.cid)
        return (
            t["standing"],
            t["days_worked"],
            t["center_hours"],
            t["people_met"],
            t["reported"],
            t["not_reported"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 65, 325, 500, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(j)(iii)", body)
        self.assertIn("community liaison", body.lower())
        self.assertIn("not yet recorded", body)
        rows = {r["reference"]: r for r in self.store.list_community_liaison(self.cid)}
        status, *_ = self.post(f"/community-liaison/{rows['CL-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 53, 265, 415, 3, 1))
        status, *_ = self.post(f"/community-liaison/{rows['CL-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/community-liaison/{rows['CL-3']['id']}/correct",
            {
                "liaison_persons": ["Liaison team A"],
                "days_worked": ["10"],
                "center_hours": ["50"],
                "people_met": ["70"],
                "highlights": ["center reopened, access road raised"],
                "reports_state": ["reported"],
                "reports": ["report to social specialist 2027-02-27"],
                "reason": ["reports recorded"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 75, 375, 570, 5, 0))
        row = self.store.get_community_liaison(rows["CL-3"]["id"])
        self.assertIn("not_reported", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "CL-9", "reporting_period": ""},
            {"reference": "CL-9", "liaison_persons": ""},
            {"reference": "CL-9", "days_worked": ""},
            {"reference": "CL-9", "days_worked": "-1"},
            {"reference": "CL-9", "days_worked": "4.5"},
            {"reference": "CL-9", "center_hours": "-2"},
            {"reference": "CL-9", "center_hours": "x"},
            {"reference": "CL-9", "people_met": "-3"},
            {"reference": "CL-9", "people_met": "1.5"},
            {"reference": "CL-9", "highlights": ""},
            {"reference": "CL-9", "reports_state": ""},
            {"reference": "CL-9", "reports_state": "assumed"},
            {"reference": "CL-9", "reports": ""},
            {
                "reference": "CL-9",
                "reports_state": "not_reported",
                "reports": "report filed",
            },
            {"reference": " cl-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.community_liaison_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/community-liaison",
            {"reference": ["CL-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

"""Area activities register (SPD Appendix B(d)(ii)).

Hand figures: AA-1 quarry activities, AA-2 asphalt plant
activities, AA-3 batch plant none, AA-4 borrow area none,
AA-5 spoil area activities. Standing 5, activities 3,
none 2. Cancel AA-5: 4/2/2, restore back. Correct AA-3
to activities: activities 4, none 1, history keeps none.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AreaActivities2459Test(unittest.TestCase):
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
            "reference": ["AA-1"],
            "area": ["North quarry"],
            "reporting_period": ["2027-02"],
            "activity_state": ["activities"],
            "major_activities": ["bench excavation"],
            "protection_highlights": ["topsoil salvage"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/area-activities", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="AA-2", area="Asphalt plant")[0], 303)
        for ref, area in (("AA-3", "Batch plant"), ("AA-4", "Borrow area")):
            self.assertEqual(
                self.create(
                    reference=ref,
                    area=area,
                    activity_state="none",
                    major_activities="",
                    protection_highlights="",
                )[0],
                303,
            )
        self.assertEqual(self.create(reference="AA-5", area="Spoil area")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/area-activities")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.area_activity_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["activities"], totals["none"]),
            (5, 3, 2),
        )
        body = self.page()
        self.assertIn("Appendix B(d)(ii)", body)
        self.assertIn("major activities", body)
        self.assertIn("no major activities", body)
        rows = {r["reference"]: r for r in self.store.list_area_activities(self.cid)}
        status, *_ = self.post(
            f"/area-activities/{rows['AA-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        totals = self.store.area_activity_totals(self.cid)
        self.assertEqual((totals["standing"], totals["activities"], totals["none"]), (4, 2, 2))
        status, *_ = self.post(
            f"/area-activities/{rows['AA-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/area-activities/{rows['AA-3']['id']}/correct",
            {
                "activity_state": ["activities"],
                "major_activities": ["plant erection"],
                "protection_highlights": ["boundary marking"],
                "reason": ["work started"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.area_activity_totals(self.cid)
        self.assertEqual((totals["activities"], totals["none"]), (4, 1))
        row = self.store.get_area_activity(rows["AA-3"]["id"])
        self.assertIn("none", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "AA-9", "area": ""},
            {"reference": "AA-9", "reporting_period": ""},
            {"reference": "AA-9", "activity_state": ""},
            {"reference": "AA-9", "activity_state": "assumed"},
            {"reference": "AA-9", "major_activities": ""},
            {"reference": "AA-9", "protection_highlights": ""},
            {"reference": "AA-9", "activity_state": "none"},
            {
                "reference": "AA-9",
                "activity_state": "none",
                "major_activities": "",
            },
            {"reference": " aa-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.area_activity_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/area-activities",
            {"reference": ["AA-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

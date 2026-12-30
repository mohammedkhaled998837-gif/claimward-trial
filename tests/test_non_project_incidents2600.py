"""Non-project vehicle incidents register (Appendix B(l)(ii)).

Hand figures: NP-1..NP-5, follow-up done on NP-1, NP-2,
NP-4, NP-5 and not_yet on NP-3. Standing 5, done 4,
not_yet 1. Cancel NP-5: 4/3/1, restore back. Correct
NP-3 to done: 5/5/0, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class NonProjectIncidents2600Test(unittest.TestCase):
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
            "reference": ["NP-1"],
            "reporting_period": ["2027-02"],
            "incident_date": ["2027-02-03"],
            "vehicle_or_property": ["private car at gate"],
            "location": ["site entrance"],
            "damage": ["bent fence panel"],
            "cause": ["car reversed into fence"],
            "follow_up_state": ["done"],
            "follow_up": ["fence repaired, driver paid"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/non-project-incidents", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="NP-2", incident_date="2027-02-05")[0], 303)
        self.assertEqual(
            self.create(reference="NP-3", follow_up_state="not_yet", follow_up="")[0],
            303,
        )
        self.assertEqual(self.create(reference="NP-4")[0], 303)
        self.assertEqual(self.create(reference="NP-5")[0], 303)

    def totals(self):
        t = self.store.non_project_incidents_totals(self.cid)
        return (t["standing"], t["done"], t["not_yet"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/non-project-incidents")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("Appendix B(l)(ii)", payload.decode())
        rows = {r["reference"]: r for r in self.store.list_non_project_incidents(self.cid)}
        status, *_ = self.post(f"/non-project-incidents/{rows['NP-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(f"/non-project-incidents/{rows['NP-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/non-project-incidents/{rows['NP-3']['id']}/correct",
            {
                "incident_date": ["2027-02-03"],
                "vehicle_or_property": ["private car at gate"],
                "location": ["site entrance"],
                "damage": ["bent fence panel"],
                "cause": ["car reversed into fence"],
                "follow_up_state": ["done"],
                "follow_up": ["fence repaired"],
                "reason": ["follow-up recorded"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0))
        row = self.store.get_non_project_incidents(rows["NP-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "NP-9", "reporting_period": ""},
            {"reference": "NP-9", "incident_date": ""},
            {"reference": "NP-9", "incident_date": "2027-02-30"},
            {"reference": "NP-9", "vehicle_or_property": ""},
            {"reference": "NP-9", "location": ""},
            {"reference": "NP-9", "damage": ""},
            {"reference": "NP-9", "cause": ""},
            {"reference": "NP-9", "follow_up_state": ""},
            {"reference": "NP-9", "follow_up_state": "assumed"},
            {"reference": "NP-9", "follow_up": ""},
            {"reference": "NP-9", "follow_up_state": "not_yet"},
            {"reference": " np-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.non_project_incidents_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/non-project-incidents",
            {"reference": ["NP-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

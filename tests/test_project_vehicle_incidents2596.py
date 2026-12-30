"""Project vehicle incidents register (Appendix B(l)(i)).

Hand figures: PV-1..PV-5, follow-up done on all but
PV-3. Standing 5, done 4, not_yet 1. Cancel PV-5:
4/3/1, restore back. Correct PV-3 to done: 5/5/0,
history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ProjectVehicleIncidents2596Test(unittest.TestCase):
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
            "reference": ["PV-1"],
            "reporting_period": ["2027-02"],
            "incident_date": ["2027-02-03"],
            "vehicle_equipment": ["tipper truck T-7"],
            "location": ["site gate, chainage 1+200"],
            "damage": ["bent mirror, no injuries"],
            "cause": ["reversing without banksman"],
            "follow_up_state": ["done"],
            "follow_up": ["banksman assigned, toolbox talk 2027-02-04"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/project-vehicle-incidents", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="PV-2", incident_date="2027-02-05")[0], 303)
        self.assertEqual(
            self.create(
                reference="PV-3",
                incident_date="2027-02-09",
                follow_up_state="not_yet",
                follow_up="",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="PV-4", incident_date="2027-02-11")[0], 303)
        self.assertEqual(self.create(reference="PV-5", incident_date="2027-02-14")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/project-vehicle-incidents")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.project_vehicle_incidents_totals(self.cid)
        return (t["standing"], t["follow_up_done"], t["follow_up_not_yet"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(l)(i)", body)
        self.assertIn("project vehicle", body.lower())
        rows = {r["reference"]: r for r in self.store.list_project_vehicle_incidents(self.cid)}
        status, *_ = self.post(
            f"/project-vehicle-incidents/{rows['PV-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(
            f"/project-vehicle-incidents/{rows['PV-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/project-vehicle-incidents/{rows['PV-3']['id']}/correct",
            {
                "incident_date": ["2027-02-09"],
                "vehicle_equipment": ["water bowser W-2"],
                "location": ["quarry road junction"],
                "damage": ["cracked windscreen"],
                "cause": ["stone from passing lorry"],
                "follow_up_state": ["done"],
                "follow_up": ["windscreen replaced 2027-02-16"],
                "reason": ["follow-up completed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0))
        row = self.store.get_project_vehicle_incident(rows["PV-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "PV-9", "reporting_period": ""},
            {"reference": "PV-9", "incident_date": ""},
            {"reference": "PV-9", "incident_date": "03/02/2027"},
            {"reference": "PV-9", "incident_date": "2027-02-30"},
            {"reference": "PV-9", "vehicle_equipment": ""},
            {"reference": "PV-9", "location": ""},
            {"reference": "PV-9", "damage": ""},
            {"reference": "PV-9", "cause": ""},
            {"reference": "PV-9", "follow_up_state": ""},
            {"reference": "PV-9", "follow_up_state": "assumed"},
            {"reference": "PV-9", "follow_up": ""},
            {"reference": "PV-9", "follow_up_state": "not_yet"},
            {"reference": " pv-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.project_vehicle_incidents_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/project-vehicle-incidents",
            {"reference": ["PV-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

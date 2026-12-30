"""Health services register (Appendix B(g)).

Hand figures: HS-1 treatments 40 diagnoses 35 provided,
HS-2 25/20 provided, HS-3 12/12 not_yet, HS-4 8/5
provided, HS-5 5/5 not_yet. Standing 5, treatments 90,
diagnoses 77, provided 3, not_yet 2. Cancel HS-5: 4,
treatments 85, diagnoses 72, provided 3, not_yet 1.
Correct HS-3 to 14/13 provided: treatments 92, diagnoses
78, provided 4, not_yet 1, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class HealthServices2507Test(unittest.TestCase):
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
            "reference": ["HS-1"],
            "provider": ["Clinic Provider A"],
            "clinic_location": ["Camp clinic"],
            "reporting_period": ["2027-02"],
            "treatments": ["40"],
            "diagnoses": ["35"],
            "info_state": ["provided"],
            "info_training": ["malaria information session"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/health-services", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="HS-2", provider="Provider B", treatments="25", diagnoses="20")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="HS-3",
                provider="Provider C",
                treatments="12",
                diagnoses="12",
                info_state="not_yet",
                info_training="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="HS-4", provider="Provider D", treatments="8", diagnoses="5")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="HS-5",
                provider="Provider E",
                treatments="5",
                diagnoses="5",
                info_state="not_yet",
                info_training="",
            )[0],
            303,
        )

    def totals(self):
        return self.store.health_service_totals(self.cid)

    def test_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(
            self.totals(),
            {"standing": 5, "treatments": 90, "diagnoses": 77, "provided": 3, "not_yet": 2},
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/health-services")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("Appendix B(g)", text)
        self.assertIn("no names", text)
        rows = {r["reference"]: r for r in self.store.list_health_services(self.cid)}
        status, _, payload, _ = self.post(
            f"/health-services/{rows['HS-5']['id']}/cancel", {"reason": ["duplicate period"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(
            self.totals(),
            {"standing": 4, "treatments": 85, "diagnoses": 72, "provided": 3, "not_yet": 1},
        )
        status, _, payload, _ = self.post(
            f"/health-services/{rows['HS-5']['id']}/restore", {"reason": ["was standing"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.post(
            f"/health-services/{rows['HS-3']['id']}/correct",
            {
                "treatments": ["14"],
                "diagnoses": ["13"],
                "info_state": ["provided"],
                "info_training": ["hygiene training"],
                "reason": ["clinic recount"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(
            self.totals(),
            {"standing": 5, "treatments": 92, "diagnoses": 78, "provided": 4, "not_yet": 1},
        )
        row = self.store.get_health_service(rows["HS-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "hs-1"},
            {"reference": "HS-9", "treatments": "-1"},
            {"reference": "HS-9", "diagnoses": "2.5"},
            {"reference": "HS-9", "info_state": ""},
            {"reference": "HS-9", "info_state": "provided", "info_training": ""},
            {"reference": "HS-9", "info_state": "not_yet", "info_training": "session"},
            {"reference": "HS-9", "provider": ""},
            {"reference": "HS-9", "clinic_location": ""},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 1)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/health-services",
            {"reference": ["HS-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.totals()["standing"], 0)


if __name__ == "__main__":
    unittest.main()

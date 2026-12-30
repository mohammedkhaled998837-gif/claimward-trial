"""Vehicle/equipment condition register (Appendix B(l)(iii)).

Hand figures: VC-1..VC-5, repairs needed VC-1,2,4,5 (4),
none_needed VC-3 (1), standing 5. Cancel VC-5: 4/3/1,
restore back. Correct VC-3 to needed: 5/5/0, history
keeps none_needed.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class VehicleCondition2608Test(unittest.TestCase):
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
            "reference": ["VC-1"],
            "reporting_period": ["2027-02"],
            "environmentalist": ["Mona Adel"],
            "overall_condition": ["fleet serviceable, two tippers smoking"],
            "repairs_state": ["needed"],
            "repairs_needed": ["injector service on tippers 3 and 7 to control smoke"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/vehicle-condition", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="VC-2")[0], 303)
        self.assertEqual(
            self.create(
                reference="VC-3",
                overall_condition="all vehicles and equipment in good order",
                repairs_state="none_needed",
                repairs_needed="",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="VC-4")[0], 303)
        self.assertEqual(self.create(reference="VC-5")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/vehicle-condition")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.vehicle_condition_totals(self.cid)
        return (t["standing"], t["needed"], t["none_needed"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(l)(iii)", body)
        self.assertIn("vehicle", body.lower())
        rows = {r["reference"]: r for r in self.store.list_vehicle_condition(self.cid)}
        status, *_ = self.post(f"/vehicle-condition/{rows['VC-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(f"/vehicle-condition/{rows['VC-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/vehicle-condition/{rows['VC-3']['id']}/correct",
            {
                "environmentalist": ["Mona Adel"],
                "overall_condition": ["grader brakes worn"],
                "repairs_state": ["needed"],
                "repairs_needed": ["non-routine brake overhaul on grader 2"],
                "reason": ["inspection found worn brakes"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0))
        row = self.store.get_vehicle_condition(rows["VC-3"]["id"])
        self.assertIn("none_needed", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "VC-9", "reporting_period": ""},
            {"reference": "VC-9", "environmentalist": ""},
            {"reference": "VC-9", "overall_condition": ""},
            {"reference": "VC-9", "repairs_state": ""},
            {"reference": "VC-9", "repairs_state": "assumed"},
            {"reference": "VC-9", "repairs_needed": ""},
            {"reference": "VC-9", "repairs_state": "none_needed"},
            {"reference": " vc-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.vehicle_condition_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/vehicle-condition",
            {"reference": ["VC-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

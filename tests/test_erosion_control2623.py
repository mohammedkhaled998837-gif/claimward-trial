"""Erosion control register (SPD Appendix B(m)(ii)).

Hand figures: EC-1..EC-5, emergency repairs needed EC-1,2,4,5
(4), none_needed EC-3 (1). Standing 5, needed 4, none 1.
Cancel EC-5: standing 4, needed 3, none 1; restore back.
Correct EC-3 to needed: needed 5, none 0, history keeps
none_needed.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ErosionControl2623Test(unittest.TestCase):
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
            "reference": ["EC-1"],
            "reporting_period": ["2027-02"],
            "location": ["km 4+200 culvert"],
            "controls_implemented": ["silt fence and check dams"],
            "water_crossings_status": ["crossing open, banks stable"],
            "inspections_results": ["environmentalist inspected 2027-02-10, fence intact"],
            "actions_taken": ["replaced torn silt fence section"],
            "emergency_repairs_state": ["needed"],
            "emergency_repairs": ["rebuild washed-out check dam"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/erosion-control", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="EC-2",
                location="borrow pit outlet",
                controls_implemented="sediment pond and berms",
                water_crossings_status="no crossing at this location",
                inspections_results="environmentalist inspected 2027-02-11, pond near full",
                actions_taken="desilted pond",
                emergency_repairs="raise berm before next rain",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="EC-3",
                location="km 7+800 stream crossing",
                controls_implemented="riprap and cofferdam",
                water_crossings_status="crossing passable, no turbidity seen",
                inspections_results="environmentalist inspected 2027-02-12, all sound",
                actions_taken="none required this period",
                emergency_repairs_state="none_needed",
                emergency_repairs="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="EC-4",
                location="spoil area slope",
                controls_implemented="contour drains and grassing",
                water_crossings_status="drain outlet to wadi, flowing clear",
                inspections_results="environmentalist inspected 2027-02-13, rills forming",
                actions_taken="filled rills and reseeded",
                emergency_repairs="install additional contour drain",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="EC-5",
                location="batch plant washout",
                controls_implemented="lined washout pit",
                water_crossings_status="no crossing at this location",
                inspections_results="environmentalist inspected 2027-02-14, liner torn",
                actions_taken="emptied pit",
                emergency_repairs="replace torn liner",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/erosion-control")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.erosion_control_totals(self.cid)
        return (t["standing"], t["needed"], t["none_needed"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(m)(ii)", body)
        self.assertIn("no emergency repairs needed against Appendix B(m)(ii)", body)
        rows = {r["reference"]: r for r in self.store.list_erosion_control(self.cid)}
        status, *_ = self.post(f"/erosion-control/{rows['EC-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(f"/erosion-control/{rows['EC-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/erosion-control/{rows['EC-3']['id']}/correct",
            {
                "location": ["km 7+800 stream crossing"],
                "controls_implemented": ["riprap and cofferdam"],
                "water_crossings_status": ["crossing passable, turbidity after storm"],
                "inspections_results": ["environmentalist reinspected 2027-02-20, riprap displaced"],
                "actions_taken": ["placed temporary silt curtain"],
                "emergency_repairs_state": ["needed"],
                "emergency_repairs": ["reset displaced riprap"],
                "reason": ["storm damage found"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0))
        row = self.store.get_erosion_control(rows["EC-3"]["id"])
        self.assertIn("none_needed", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "EC-9", "reporting_period": ""},
            {"reference": "EC-9", "location": ""},
            {"reference": "EC-9", "controls_implemented": ""},
            {"reference": "EC-9", "water_crossings_status": ""},
            {"reference": "EC-9", "inspections_results": ""},
            {"reference": "EC-9", "actions_taken": ""},
            {"reference": "EC-9", "emergency_repairs_state": ""},
            {"reference": "EC-9", "emergency_repairs_state": "assumed"},
            {"reference": "EC-9", "emergency_repairs": ""},
            {"reference": "EC-9", "emergency_repairs_state": "none_needed"},
            {"reference": " ec-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.erosion_control_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/erosion-control",
            {"reference": ["EC-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

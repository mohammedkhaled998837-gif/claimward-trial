"""Child labor engagement-check register (SPD GCC 9.4.15).

Hand figures: CL-1 contractor 16/min14 engaged none, risk
assessment conducted, monitored; CL-2 subcontractor 17/min15
engaged none, assessment conducted, not yet monitored; CL-3
contractor 13/min14 not engaged, hazardous (b); CL-4
subcontractor 19/min14 engaged hazardous (c); CL-5 contractor
15/min16 not engaged. Totals standing 5, engaged 3, not engaged
2, engaged minors 2, engaged adults 1, monitored 1, engaged
minor not yet monitored 1, hazardous 2. Cancel CL-2 -> 4/2/1/0;
restore -> back. Correct CL-2 to monitored -> monitored 2,
minor not monitored 0, history keeps not yet monitored.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ChildLabor2220Test(unittest.TestCase):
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
            "employer": ["contractor"],
            "person_name": ["young worker one"],
            "age_years": ["16"],
            "minimum_age": ["14"],
            "national_law": ["national labor law minimum age as typed"],
            "work": ["light stores assistance"],
            "place": ["site stores"],
            "check_date": ["2027-03-01"],
            "outcome": ["engaged"],
            "hazardous_category": ["none"],
            "risk_assessment_state": ["conducted"],
            "risk_assessment_date": ["2027-02-25"],
            "pm_approval_reference": ["PM approval letter 44"],
            "monitoring_state": ["monitored"],
            "monitoring_date": ["2027-03-20"],
            "monitoring_note": ["health, conditions and hours checked"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/child-labor", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["CL-2"],
                employer=["subcontractor"],
                person_name=["young worker two"],
                age_years=["17"],
                minimum_age=["15"],
                monitoring_state=["not_yet"],
                monitoring_date=[""],
                monitoring_note=[""],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["CL-3"],
                person_name=["child three"],
                age_years=["13"],
                outcome=["not_engaged"],
                hazardous_category=["b"],
                risk_assessment_state=["not_conducted"],
                risk_assessment_date=[""],
                pm_approval_reference=[""],
                monitoring_state=["not_yet"],
                monitoring_date=[""],
                monitoring_note=[""],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["CL-4"],
                employer=["subcontractor"],
                person_name=["adult four"],
                age_years=["19"],
                hazardous_category=["c"],
                risk_assessment_state=["not_conducted"],
                risk_assessment_date=[""],
                pm_approval_reference=[""],
                monitoring_state=["not_yet"],
                monitoring_date=[""],
                monitoring_note=[""],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["CL-5"],
                person_name=["young worker five"],
                age_years=["15"],
                minimum_age=["16"],
                outcome=["not_engaged"],
                risk_assessment_state=["not_conducted"],
                risk_assessment_date=[""],
                pm_approval_reference=[""],
                monitoring_state=["not_yet"],
                monitoring_date=[""],
                monitoring_note=[""],
            )[0],
            303,
        )

    def test_hand_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.child_labor_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 5,
                "engaged": 3,
                "not_engaged": 2,
                "engaged_minors": 2,
                "engaged_adults": 1,
                "monitored": 1,
                "minor_not_monitored": 1,
                "hazardous": 2,
            },
        )
        rows = {r["reference"]: r for r in self.store.list_child_labor(self.cid)}
        status, _, payload, _ = self.post(f"/child-labor/{rows['CL-2']['id']}/cancel", {"reason": ["duplicate check"]})
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.child_labor_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["engaged"], totals["engaged_minors"], totals["minor_not_monitored"]),
            (4, 2, 1, 0),
        )
        status, _, payload, _ = self.post(f"/child-labor/{rows['CL-2']['id']}/restore", {"reason": ["check stands"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/child-labor/{rows['CL-2']['id']}/correct",
            {
                "monitoring_state": ["monitored"],
                "monitoring_date": ["2027-04-01"],
                "monitoring_note": ["health, conditions and hours checked"],
                "reason": ["PM monitoring done"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.child_labor_totals(self.cid)
        self.assertEqual((totals["monitored"], totals["minor_not_monitored"]), (2, 0))
        row = self.store.get_child_labor(rows["CL-2"]["id"])
        self.assertIn("not yet monitored", row["history"])
        page = self.get(f"/contracts/{self.cid}/child-labor")[2].decode()
        self.assertIn("GCC 9.4.15", page)
        self.assertIn("CL-3", page)

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["CL-6"], "age_years": ["13"]},
            {"reference": ["CL-7"], "hazardous_category": ["b"]},
            {
                "reference": ["CL-8"],
                "risk_assessment_state": ["not_conducted"],
                "risk_assessment_date": [""],
                "pm_approval_reference": [""],
            },
            {"reference": ["CL-9"], "minimum_age": ["13"]},
            {"reference": [" cl-1 "]},
            {"reference": ["CL-10"], "outcome": [""]},
            {"reference": ["CL-11"], "employer": [""]},
            {"reference": ["CL-12"], "hazardous_category": [""]},
            {"reference": ["CL-13"], "pm_approval_reference": [""]},
            {"reference": ["CL-14"], "monitoring_note": [""]},
            {"reference": ["CL-15"], "age_years": ["16.5"]},
            {"reference": ["CL-16"], "monitoring_date": ["2027-02-01"]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.child_labor_totals(self.cid)["standing"], 5)
        form = {"reference": ["CL-17"]}
        status, _, _, _ = self.app.handle("POST", f"/contracts/{self.cid}/child-labor", form, None)
        self.assertEqual(status, 403)
        self.assertEqual(self.store.child_labor_totals(self.cid)["standing"], 5)

    def test_archived_contract_refuses(self):
        self.seed()
        self.store.set_archived(self.cid, True, "contract closed")
        status, _, payload, _ = self.create(reference=["CL-20"])
        self.assertEqual(status, 400, payload.decode())
        rows = self.store.list_child_labor(self.cid)
        status, _, payload, _ = self.post(f"/child-labor/{rows[0]['id']}/cancel", {"reason": ["x"]})
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(
            f"/child-labor/{rows[0]['id']}/correct",
            {
                "monitoring_state": ["not_yet"],
                "monitoring_date": [""],
                "monitoring_note": [""],
                "reason": ["x"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_child_labor(self.cid)), 5)

    def test_arabic_data_stays_and_program_text_is_english(self):
        # Arabic stays in this test because it proves user data (an Arabic
        # person name and Arabic numerals) is stored and shown unchanged
        # while every program label around it is English.
        status, _, payload, _ = self.create(
            reference=["CL-AR"],
            person_name=["عامل صغير"],
            age_years=["١٦"],
            minimum_age=["١٤"],
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/child-labor")
        self.assertEqual(status, 200)
        page = payload.decode()
        self.assertIn("عامل صغير", page)
        self.assertIn("<h1>Child labor checks</h1>", page)
        self.assertIn("Age 16", page)
        self.assertNotIn("فحص تشغيل الأطفال", page)


if __name__ == "__main__":
    unittest.main()

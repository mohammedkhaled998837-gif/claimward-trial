"""Foreign personnel register (SPD GCC 9.4.3).

Hand figures: FP-1 both issued (visa expiry 2027-06-30), FP-2
visa issued + permit applied, FP-3 both not yet + assistance
requested, FP-4 both issued + assistance requested and given.
Standing 4, visa issued 3 / not yet 1, permit issued 2 /
applied 1 / not yet 1, both in place 2, assistance requested 2.
Cancel FP-4: standing 3, both 1; restore back. Correct FP-2
permit to issued: permit issued 3, applied 0, both 3, history
keeps applied. As-of 2027-07-01: FP-1 visa expired named;
without as-of no expiry judgement.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ForeignPersonnel2157Test(unittest.TestCase):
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
            "reference": ["FP-1"],
            "person_name": ["Ivan Petrov"],
            "home_country": ["Bulgaria"],
            "role": ["tunnel boring machine operator"],
            "necessity": ["no local operator certified for this machine"],
            "law_reference": ["Labor Law art. 12 foreign personnel quota"],
            "start_date": ["2027-01-10"],
            "end_date": ["2027-12-31"],
            "visa_state": ["issued"],
            "visa_number": ["RV-100"],
            "visa_issued": ["2027-01-02"],
            "visa_expiry": ["2027-06-30"],
            "visa_applied": [""],
            "permit_state": ["issued"],
            "permit_number": ["WP-100"],
            "permit_issued": ["2027-01-05"],
            "permit_expiry": ["2027-12-31"],
            "permit_applied": [""],
            "assistance_state": ["not_requested"],
            "assistance_requested": [""],
            "assistance_given": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/foreign-personnel", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/foreign-personnel/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["FP-2"],
                "person_name": ["Chen Wei"],
                "home_country": ["China"],
                "role": ["segment erector specialist"],
                "visa_number": ["RV-200"],
                "visa_expiry": ["2028-01-01"],
                "permit_state": ["applied"],
                "permit_number": [""],
                "permit_issued": [""],
                "permit_expiry": [""],
                "permit_applied": ["2027-01-08"],
            },
            {
                "reference": ["FP-3"],
                "person_name": ["Olga Smirnova"],
                "home_country": ["Kazakhstan"],
                "role": ["geotechnical engineer"],
                "visa_state": ["not_yet"],
                "visa_number": [""],
                "visa_issued": [""],
                "visa_expiry": [""],
                "permit_state": ["not_yet"],
                "permit_number": [""],
                "permit_issued": [""],
                "permit_expiry": [""],
                "assistance_state": ["requested"],
                "assistance_requested": ["2027-01-09"],
            },
            {
                "reference": ["FP-4"],
                "person_name": ["Mateo Rossi"],
                "home_country": ["Italy"],
                "role": ["electrical commissioning lead"],
                "visa_number": ["RV-400"],
                "visa_expiry": ["2028-06-30"],
                "permit_number": ["WP-400"],
                "assistance_state": ["requested"],
                "assistance_requested": ["2026-12-20"],
                "assistance_given": ["2026-12-28"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures_and_totals(self):
        self.seed()
        totals = self.store.foreign_personnel_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["visa_issued"], 3)
        self.assertEqual(totals["visa_not_yet"], 1)
        self.assertEqual(totals["permit_issued"], 2)
        self.assertEqual(totals["permit_applied"], 1)
        self.assertEqual(totals["permit_not_yet"], 1)
        self.assertEqual(totals["both_in_place"], 2)
        self.assertEqual(totals["assistance_requested"], 2)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/foreign-personnel")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("residence visa and work permit in place", text)
        self.assertIn("work permit not yet issued", text)
        self.assertIn("GCC 9.4.3", text)
        self.assertNotIn("expired", text.split("FP-1")[1].split("FP-2")[0])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/foreign-personnel?as_of=2027-07-01")
        self.assertEqual(status, 200)
        self.assertIn("residence visa expired 2027-06-30", payload.decode())

    def test_cancel_restore_correct(self):
        self.seed()
        rows = {r["reference"]: r for r in self.store.list_foreign_personnel(self.cid)}
        status, _, payload, _ = self.act(rows["FP-4"]["id"], "cancel", reason="left the project")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.foreign_personnel_totals(self.cid)
        self.assertEqual((totals["standing"], totals["both_in_place"]), (3, 1))
        status, _, payload, _ = self.act(rows["FP-4"]["id"], "restore", reason="returned")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(
            rows["FP-2"]["id"],
            "correct",
            visa_state="issued",
            visa_number="RV-200",
            visa_issued="2027-01-02",
            visa_expiry="2028-01-01",
            visa_applied="",
            permit_state="issued",
            permit_number="WP-200",
            permit_issued="2027-02-01",
            permit_expiry="2028-01-31",
            permit_applied="",
            assistance_state="not_requested",
            assistance_requested="",
            assistance_given="",
            reason="work permit issued",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.foreign_personnel_totals(self.cid)
        self.assertEqual(totals["permit_issued"], 3)
        self.assertEqual(totals["permit_applied"], 0)
        self.assertEqual(totals["both_in_place"], 3)
        row = self.store.get_foreign_personnel(rows["FP-2"]["id"])
        self.assertIn("applied", row["history"])

    def test_refusals_store_nothing(self):
        self.seed()
        shapes = [
            {"reference": ["FP-9"], "person_name": ["New Person"], "necessity": [""]},
            {"reference": ["FP-9"], "person_name": ["New Person"], "law_reference": [""]},
            {"reference": [" fp-1 "], "person_name": ["Other Person"]},
            {"reference": ["FP-9"], "person_name": ["ivan  petrov"]},
            {"reference": ["FP-9"], "person_name": ["New Person"], "visa_state": [""]},
            {"reference": ["FP-9"], "person_name": ["New Person"], "visa_number": [""]},
            {"reference": ["FP-9"], "person_name": ["New Person"], "visa_expiry": ["2026-12-31"]},
            {
                "reference": ["FP-9"],
                "person_name": ["New Person"],
                "permit_state": ["applied"],
                "permit_applied": [""],
            },
            {
                "reference": ["FP-9"],
                "person_name": ["New Person"],
                "visa_state": ["not_yet"],
            },
            {
                "reference": ["FP-9"],
                "person_name": ["New Person"],
                "assistance_given": ["2027-01-01"],
            },
            {
                "reference": ["FP-9"],
                "person_name": ["New Person"],
                "assistance_state": ["requested"],
                "assistance_requested": ["2027-02-01"],
                "assistance_given": ["2027-01-01"],
            },
            {"reference": ["FP-9"], "person_name": ["New Person"], "end_date": ["2027-01-01"]},
        ]
        for shape in shapes:
            status, _, payload, _ = self.create(**shape)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.foreign_personnel_totals(self.cid)["standing"], 4)


if __name__ == "__main__":
    unittest.main()

"""Training of Contractor's Personnel register (SPD GCC 9.4.20).

Hand figures: TR-1 ES-aspects training provided, 24 attendees;
TR-2 SEA/SH supervisor training provided, 6 attendees; TR-3
training by Employer's Personnel (Specification basis) awaiting;
TR-4 ES-aspects awaiting; TR-5 SEA/SH supervisor training
provided, 4 attendees, cancelled then restored. Standing 5,
provided 3, awaiting 2, attendees 24+6+4 = 34, kinds ES 2,
SEA/SH supervisors 2, employer personnel 1. Correcting TR-3 to
provided with 10 attendees: provided 4, awaiting 1, attendees 44.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class PersonnelTraining2144Test(unittest.TestCase):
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
            "reference": ["TR-1"],
            "training_kind": ["es_aspects"],
            "audience": ["relevant_personnel"],
            "topic": ["ES aspects of the Contract, SEA/SH prohibition sensitization"],
            "trainer": ["Contractor ES officer"],
            "scheduled_date": ["2028-04-10"],
            "basis": [""],
            "basis_reference": [""],
            "provided_date": ["2028-04-10"],
            "attendees": ["24"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/personnel-training", form)

    def totals(self):
        return self.store.personnel_training_totals(self.cid)

    def test_hand_figures(self):
        for over in (
            {},
            {
                "reference": "TR-2",
                "training_kind": "sea_sh_supervisors",
                "audience": "supervises_others",
                "topic": "SEA and SH including its prevention, for supervisors",
                "attendees": "6",
            },
            {
                "reference": "TR-3",
                "training_kind": "employer_personnel",
                "topic": "ES aspects training by Employer's Personnel",
                "trainer": "Employer ES team",
                "basis": "specification",
                "basis_reference": "Specification section ES-4",
                "provided_date": "",
                "attendees": "",
            },
            {
                "reference": "TR-4",
                "topic": "Waste handling and spill response",
                "provided_date": "",
                "attendees": "",
            },
            {
                "reference": "TR-5",
                "training_kind": "sea_sh_supervisors",
                "audience": "supervises_others",
                "topic": "SEA/SH prevention refresher for foremen",
                "attendees": "4",
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_personnel_training(self.cid)
        tr5 = [r for r in rows if r["reference"] == "TR-5"][0]
        status, _, payload, _ = self.post(f"/personnel-training/{tr5['id']}/cancel", {"reason": ["entered twice"]})
        self.assertEqual(status, 303, payload.decode())
        t = self.totals()
        self.assertEqual((t["standing"], t["provided"], t["attendees"]), (4, 2, 30))
        status, _, payload, _ = self.post(f"/personnel-training/{tr5['id']}/restore", {"reason": ["not a duplicate"]})
        self.assertEqual(status, 303, payload.decode())
        t = self.totals()
        self.assertEqual(
            (
                t["standing"],
                t["provided"],
                t["awaiting"],
                t["attendees"],
                t["es_aspects"],
                t["sea_sh_supervisors"],
                t["employer_personnel"],
            ),
            (5, 3, 2, 34, 2, 2, 1),
        )
        tr3 = [r for r in rows if r["reference"] == "TR-3"][0]
        status, _, payload, _ = self.post(
            f"/personnel-training/{tr3['id']}/correct",
            {
                "provided_date": ["2028-04-12"],
                "attendees": ["10"],
                "reason": ["session held"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        t = self.totals()
        self.assertEqual((t["provided"], t["awaiting"], t["attendees"]), (4, 1, 44))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/personnel-training")
        self.assertEqual(status, 200)
        page = payload.decode()
        self.assertIn("GCC 9.4.20", page)
        self.assertIn("awaiting", page)

    def test_refusals_store_nothing(self):
        status, _, payload, _ = self.create()
        self.assertEqual(status, 303, payload.decode())
        bad = (
            {"reference": "TR-9", "training_kind": ""},
            {
                "reference": "TR-9",
                "training_kind": "sea_sh_supervisors",
                "audience": "relevant_personnel",
            },
            {
                "reference": "TR-9",
                "training_kind": "employer_personnel",
                "basis": "",
                "basis_reference": "",
            },
            {"reference": "TR-9", "basis": "specification", "basis_reference": "ES-4"},
            {"reference": "TR-9", "provided_date": "", "attendees": "5"},
            {"reference": "TR-9", "provided_date": "2028-04-09"},
            {"reference": " tr-1 "},
            {"reference": "TR-9", "topic": ""},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 1)


if __name__ == "__main__":
    unittest.main()

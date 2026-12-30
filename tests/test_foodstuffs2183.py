"""Supply of foodstuffs register (SPD GCC 9.4.8).

Hand figures: FS-1 arranged EGP 85.50 per meal, FS-2 arranged
USD 4.25 per meal, FS-3 not yet arranged, FS-4 arranged EGP 60
per meal. Standing 4, arranged 3, not yet 1. Cancel FS-4:
standing 3, arranged 2, not yet 1; restore back. Correct FS-3
to arranged EGP 70 per meal: arranged 4, not yet 0, history
keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Foodstuffs2183Test(unittest.TestCase):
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
            "reference": ["FS-1"],
            "specification_reference": ["Specification 4.2 site catering"],
            "food_description": ["hot lunch and drinking water at midday"],
            "personnel_group": ["all site personnel"],
            "place": ["site canteen"],
            "supplier": ["Delta Catering"],
            "start_date": ["2027-02-01"],
            "end_date": ["2027-12-31"],
            "supply_state": ["arranged"],
            "arranged_date": ["2027-01-25"],
            "unit": ["meal"],
            "price_amount": ["85.50"],
            "currency": ["EGP"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/foodstuffs", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="FS-2",
                food_description="breakfast pack",
                supplier="Nile Foods",
                price_amount="4.25",
                currency="USD",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="FS-3",
                food_description="evening meal for night shift",
                supplier="Delta Catering",
                supply_state="not_yet",
                arranged_date="",
                unit="",
                price_amount="",
                currency="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="FS-4", food_description="tea and snacks", price_amount="60")[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/foodstuffs")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.foodstuffs_totals(self.cid)
        self.assertEqual((totals["standing"], totals["arranged"], totals["not_yet"]), (4, 3, 1))
        body = self.page()
        self.assertIn("85.5", body)
        self.assertIn("not yet arranged", body)
        rows = {r["reference"]: r for r in self.store.list_foodstuffs(self.cid)}
        status, *_ = self.post(f"/foodstuffs/{rows['FS-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.foodstuffs_totals(self.cid)
        self.assertEqual((totals["standing"], totals["arranged"], totals["not_yet"]), (3, 2, 1))
        status, *_ = self.post(f"/foodstuffs/{rows['FS-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/foodstuffs/{rows['FS-3']['id']}/correct",
            {
                "supply_state": ["arranged"],
                "arranged_date": ["2027-02-10"],
                "unit": ["meal"],
                "price_amount": ["70"],
                "currency": ["EGP"],
                "reason": ["caterer confirmed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.foodstuffs_totals(self.cid)
        self.assertEqual((totals["standing"], totals["arranged"], totals["not_yet"]), (4, 4, 0))
        row = self.store.get_foodstuffs(rows["FS-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "FS-9", "specification_reference": ""},
            {"reference": "FS-9", "food_description": ""},
            {"reference": "FS-9", "supply_state": ""},
            {"reference": "FS-9", "arranged_date": ""},
            {"reference": "FS-9", "price_amount": ""},
            {"reference": "FS-9", "unit": ""},
            {"reference": "FS-9", "currency": ""},
            {"reference": "FS-9", "price_amount": "0"},
            {"reference": "FS-9", "price_amount": "-5"},
            {"reference": " fs-1 "},
            {"reference": "FS-9", "end_date": "2027-01-01"},
            {
                "reference": "FS-9",
                "supply_state": "not_yet",
                "arranged_date": "",
                "unit": "",
                "price_amount": "10",
                "currency": "",
            },
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.foodstuffs_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/foodstuffs",
            {"reference": ["FS-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.store.foodstuffs_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()

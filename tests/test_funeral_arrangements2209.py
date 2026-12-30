"""Funeral arrangements register (SPD GCC 9.4.13).

Hand figures: FA-1 required made EGP 15000, FA-2 required
not_yet, FA-3 not_required made USD 2000, FA-4 required made
EGP 9500.50, FA-5 not_required not_yet. Standing 5, made 3,
not_yet 2, required_not_yet 1, cost EGP 24500.50 / USD 2000.
Cancel FA-4: standing 4, made 2, EGP 15000; restore back.
Correct FA-2 to made EGP 12000: made 4, not_yet 1,
required_not_yet 0, EGP 36500.50, history keeps not_yet.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class FuneralArrangements2209Test(unittest.TestCase):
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
            "reference": ["FA-1"],
            "employee_name": ["Mahmoud Adel"],
            "personnel_group": ["concrete crew"],
            "death_date": ["2027-03-10"],
            "death_place": ["site clinic"],
            "local_regulations": ["Municipal burial permit rules checked 2027-03-11"],
            "requirement_state": ["required"],
            "arrangement_state": ["made"],
            "arrangement_date": ["2027-03-12"],
            "arranger": ["Delta Funeral Services"],
            "arrangement_place": ["family village cemetery"],
            "cost_amount": ["15000"],
            "currency": ["EGP"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/funeral-arrangements", form)

    def not_yet(self, **over):
        base = {
            "arrangement_state": "not_yet",
            "arrangement_date": "",
            "arranger": "",
            "arrangement_place": "",
            "cost_amount": "",
            "currency": "",
        }
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.not_yet(reference="FA-2", employee_name="Sayed Omar", death_date="2027-04-02")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="FA-3",
                employee_name="Karim Nabil",
                death_date="2027-04-20",
                requirement_state="not_required",
                arrangement_date="2027-04-22",
                cost_amount="2000",
                currency="USD",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="FA-4",
                employee_name="Hassan Ali",
                death_date="2027-05-06",
                arrangement_date="2027-05-08",
                cost_amount="9500.50",
            )[0],
            303,
        )
        self.assertEqual(
            self.not_yet(
                reference="FA-5",
                employee_name="Tarek Samy",
                death_date="2027-05-19",
                requirement_state="not_required",
            )[0],
            303,
        )

    def rows(self):
        return {r["reference"]: r for r in self.store.list_funeral_arrangements(self.cid)}

    def test_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.funeral_arrangements_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["made"], totals["not_yet"], totals["required_not_yet"]),
            (5, 3, 2, 1),
        )
        self.assertEqual(totals["costs"], {"EGP": Decimal("24500.50"), "USD": Decimal("2000")})
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/funeral-arrangements")
        self.assertEqual(status, 200)
        self.assertIn("GCC 9.4.13", payload.decode())

        fa4 = self.rows()["FA-4"]["id"]
        status, _, payload, _ = self.post(
            f"/funeral-arrangements/{fa4}/cancel", {"reason": ["recorded twice in error"]}
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.funeral_arrangements_totals(self.cid)
        self.assertEqual((totals["standing"], totals["made"]), (4, 2))
        self.assertEqual(totals["costs"]["EGP"], Decimal("15000"))
        status, _, payload, _ = self.post(
            f"/funeral-arrangements/{fa4}/restore", {"reason": ["cancellation was the error"]}
        )
        self.assertEqual(status, 303, payload.decode())

        fa2 = self.rows()["FA-2"]["id"]
        status, _, payload, _ = self.post(
            f"/funeral-arrangements/{fa2}/correct",
            {
                "arrangement_state": ["made"],
                "arrangement_date": ["2027-04-05"],
                "arranger": ["Delta Funeral Services"],
                "arrangement_place": ["family village cemetery"],
                "cost_amount": ["12000"],
                "currency": ["EGP"],
                "reason": ["arrangements completed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.funeral_arrangements_totals(self.cid)
        self.assertEqual((totals["made"], totals["not_yet"], totals["required_not_yet"]), (4, 1, 0))
        self.assertEqual(totals["costs"]["EGP"], Decimal("36500.50"))
        self.assertIn("not_yet", self.rows()["FA-2"]["history"])

    def test_refusals_store_nothing(self):
        self.seed()
        cases = [
            {"reference": "FA-6", "employee_name": "New Person", "requirement_state": ""},
            {"reference": "FA-6", "employee_name": "New Person", "arrangement_state": ""},
            {"reference": " fa-1 ", "employee_name": "Other Person"},
            # same employee + death date as FA-1, new reference
            {"reference": "FA-6"},
            {"reference": "FA-6", "employee_name": ""},
            {"reference": "FA-6", "employee_name": "New Person", "local_regulations": ""},
            {"reference": "FA-6", "employee_name": "New Person", "arrangement_date": "2027-03-09"},
            {"reference": "FA-6", "employee_name": "New Person", "arranger": ""},
            {"reference": "FA-6", "employee_name": "New Person", "currency": ""},
            {"reference": "FA-6", "employee_name": "New Person", "cost_amount": "-5"},
            {"reference": "FA-6", "employee_name": "New Person", "death_date": "2027-02-30"},
        ]
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        status, _, payload, _ = self.not_yet(
            reference="FA-6", employee_name="New Person", cost_amount="100", currency="EGP"
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.funeral_arrangements_totals(self.cid)["standing"], 5)

    def test_no_token_refused(self):
        form = {"reference": ["FA-9"]}
        status, _, _, _ = self.app.handle("POST", f"/contracts/{self.cid}/funeral-arrangements", form, None)
        self.assertEqual(status, 403)
        self.assertEqual(self.store.funeral_arrangements_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()

"""Rate cost breakdown register (SPD GCC 41.2).

Hand figures: RB-1 EGP 100 provided 40+35+15+10; RB-2 EGP 250
not_yet; RB-3 USD 80 provided 30+30+10+10; RB-4 EGP 60 not_yet;
RB-5 USD 45 provided 20+15+5+5. Standing 5, provided 3, not yet
2, EGP rates 410, USD rates 125. Cancel RB-4: standing 4, not
yet 1, EGP 350; restore back. Correct RB-2 to provided
100+90+40+20=250: provided 4, not yet 1, history keeps not_yet.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class RateBreakdowns2280Test(unittest.TestCase):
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
            "reference": ["RB-1"],
            "boq_item": ["3.2 reinforced concrete"],
            "rate_amount": ["100"],
            "currency": ["EGP"],
            "request_date": ["2027-02-01"],
            "breakdown_state": ["provided"],
            "provided_date": ["2027-02-10"],
            "labor_amount": ["40"],
            "materials_amount": ["35"],
            "equipment_amount": ["15"],
            "other_amount": ["10"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/rate-breakdowns", form)

    def not_yet(self, **over):
        base = {
            "breakdown_state": "not_yet",
            "provided_date": "",
            "labor_amount": "",
            "materials_amount": "",
            "equipment_amount": "",
            "other_amount": "",
        }
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.not_yet(reference="RB-2", rate_amount="250")[0], 303)
        self.assertEqual(
            self.create(
                reference="RB-3",
                rate_amount="80",
                currency="USD",
                labor_amount="30",
                materials_amount="30",
                equipment_amount="10",
                other_amount="10",
            )[0],
            303,
        )
        self.assertEqual(self.not_yet(reference="RB-4", rate_amount="60")[0], 303)
        self.assertEqual(
            self.create(
                reference="RB-5",
                rate_amount="45",
                currency="USD",
                labor_amount="20",
                materials_amount="15",
                equipment_amount="5",
                other_amount="5",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/rate-breakdowns")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.rate_breakdowns_totals(self.cid)
        self.assertEqual((totals["standing"], totals["provided"], totals["not_yet"]), (5, 3, 2))
        self.assertEqual(totals["rates_by_currency"], {"EGP": Decimal("410"), "USD": Decimal("125")})
        body = self.page()
        self.assertIn("not yet provided", body)
        self.assertIn("GCC 41.2", body)
        rows = {r["reference"]: r for r in self.store.list_rate_breakdowns(self.cid)}
        status, *_ = self.post(f"/rate-breakdowns/{rows['RB-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.rate_breakdowns_totals(self.cid)
        self.assertEqual((totals["standing"], totals["not_yet"]), (4, 1))
        self.assertEqual(totals["rates_by_currency"]["EGP"], Decimal("350"))
        status, *_ = self.post(f"/rate-breakdowns/{rows['RB-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/rate-breakdowns/{rows['RB-2']['id']}/correct",
            {
                "breakdown_state": ["provided"],
                "provided_date": ["2027-03-05"],
                "labor_amount": ["100"],
                "materials_amount": ["90"],
                "equipment_amount": ["40"],
                "other_amount": ["20"],
                "reason": ["breakdown provided"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.rate_breakdowns_totals(self.cid)
        self.assertEqual((totals["provided"], totals["not_yet"]), (4, 1))
        row = self.store.get_rate_breakdowns(rows["RB-2"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "RB-9", "boq_item": ""},
            {"reference": "RB-9", "rate_amount": ""},
            {"reference": "RB-9", "rate_amount": "0"},
            {"reference": "RB-9", "rate_amount": "-100"},
            {"reference": "RB-9", "rate_amount": "abc"},
            {"reference": "RB-9", "currency": ""},
            {"reference": "RB-9", "breakdown_state": ""},
            {"reference": "RB-9", "provided_date": ""},
            {"reference": "RB-9", "provided_date": "2027-01-01"},
            {"reference": "RB-9", "labor_amount": ""},
            {"reference": "RB-9", "labor_amount": "-40", "materials_amount": "75"},
            # components add to 99, not the 100 rate
            {"reference": "RB-9", "other_amount": "9"},
            # components add to 101, not the 100 rate
            {"reference": "RB-9", "other_amount": "11"},
            {"reference": " rb-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        # not_yet carrying a component is refused too
        status, _, payload, _ = self.not_yet(reference="RB-9", labor_amount="40")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.rate_breakdowns_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/rate-breakdowns",
            {"reference": ["RB-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.store.rate_breakdowns_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()

"""Unpriced items register (SPD GCC 45.4).

Hand figures: UI-1 EGP 40000 no_rate; UI-2 EGP 25000
rate_entered; UI-3 USD 3000 no_rate; UI-4 EGP 10000 no_rate;
UI-5 USD 2000 rate_entered. Standing 5, no_rate 3,
rate_entered 2; EGP claimed 75000 not-paid 50000; USD claimed
5000 not-paid 3000. Cancel UI-4: standing 4, no_rate 2, EGP
claimed 65000 not-paid 40000; restore. Correct UI-3 to
rate_entered: no_rate 2, rate_entered 3, USD not-paid 0,
history keeps no_rate.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class UnpricedItems2353Test(unittest.TestCase):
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
            "reference": ["UI-1"],
            "item": ["Temporary fencing, no rate entered"],
            "claimed_amount": ["40000"],
            "currency": ["EGP"],
            "claim_date": ["2027-02-01"],
            "rate_state": ["no_rate"],
            "rate_reference": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/unpriced-items", form)

    def entered(self, **over):
        base = {"rate_state": "rate_entered", "rate_reference": "BOQ 7.03"}
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.entered(reference="UI-2", claimed_amount="25000")[0], 303)
        self.assertEqual(self.create(reference="UI-3", claimed_amount="3000", currency="USD")[0], 303)
        self.assertEqual(self.create(reference="UI-4", claimed_amount="10000")[0], 303)
        self.assertEqual(self.entered(reference="UI-5", claimed_amount="2000", currency="USD")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/unpriced-items")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.unpriced_items_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["no_rate"], totals["rate_entered"]),
            (5, 3, 2),
        )
        self.assertEqual(totals["claimed_by_currency"], {"EGP": Decimal("75000"), "USD": Decimal("5000")})
        self.assertEqual(totals["not_paid_by_currency"], {"EGP": Decimal("50000"), "USD": Decimal("3000")})
        body = self.page()
        self.assertIn("shall not be paid", body)
        self.assertIn("GCC 45.4", body)
        rows = {r["reference"]: r for r in self.store.list_unpriced_items(self.cid)}
        status, *_ = self.post(f"/unpriced-items/{rows['UI-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.unpriced_items_totals(self.cid)
        self.assertEqual((totals["standing"], totals["no_rate"]), (4, 2))
        self.assertEqual(totals["claimed_by_currency"]["EGP"], Decimal("65000"))
        self.assertEqual(totals["not_paid_by_currency"]["EGP"], Decimal("40000"))
        status, *_ = self.post(f"/unpriced-items/{rows['UI-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/unpriced-items/{rows['UI-3']['id']}/correct",
            {
                "rate_state": ["rate_entered"],
                "rate_reference": ["VO-9 rate"],
                "reason": ["rate entered in the variation"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.unpriced_items_totals(self.cid)
        self.assertEqual((totals["no_rate"], totals["rate_entered"]), (2, 3))
        self.assertEqual(totals["not_paid_by_currency"].get("USD", Decimal(0)), Decimal(0))
        row = self.store.get_unpriced_items(rows["UI-3"]["id"])
        self.assertIn("no_rate", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "UI-9", "item": ""},
            {"reference": "UI-9", "claimed_amount": ""},
            {"reference": "UI-9", "claimed_amount": "0"},
            {"reference": "UI-9", "claimed_amount": "-5"},
            {"reference": "UI-9", "claimed_amount": "abc"},
            {"reference": "UI-9", "currency": ""},
            {"reference": "UI-9", "claim_date": ""},
            {"reference": "UI-9", "claim_date": "01/02/2027"},
            {"reference": "UI-9", "rate_state": ""},
            {"reference": "UI-9", "rate_state": "maybe"},
            {"reference": "UI-9", "rate_reference": "BOQ 1.01"},
            {"reference": " ui-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        status, _, payload, _ = self.entered(reference="UI-9", rate_reference="")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.unpriced_items_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle("POST", f"/contracts/{self.cid}/unpriced-items", {"reference": ["UI-1"]}, None)
        self.assertEqual(status, 403)
        self.assertEqual(self.store.unpriced_items_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()

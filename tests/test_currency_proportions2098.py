"""Currency proportions register (SPD GCC 45.3).

Hand figures: EGP 60 + USD 40 (both proportions of currencies
comprising the Contract Price) = total 100, remaining 0, complete.
Split of 250000 = EGP 150000 + USD 100000. Cancel USD: total 60,
remaining 40 unallocated, split = EGP 150000 + unallocated 100000.
EUR 10 otherwise-stated refused while total is 100; after USD is
cancelled it is accepted: total 70, otherwise-stated 1.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class CurrencyProportions2098Test(unittest.TestCase):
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
            "reference": ["CP-1"],
            "currency": ["EGP"],
            "percent": ["60"],
            "basis": ["contract_price"],
            "stated_reference": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/currency-proportions", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/currency-proportions/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        status, _, payload, _ = self.create()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(reference=["CP-2"], currency=["USD"], percent=["40"])
        self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.build()
        totals = self.store.currency_proportion_totals(self.cid)
        self.assertEqual(totals["standing"], 2)
        self.assertEqual(totals["total_percent"], Decimal("100"))
        self.assertEqual(totals["remaining_percent"], Decimal("0"))
        self.assertTrue(totals["complete"])
        self.assertEqual(totals["otherwise_stated"], 0)
        split = self.store.split_currency_proportions(self.cid, "250000")
        self.assertEqual(
            [(s["currency"], s["share"]) for s in split["shares"]],
            [("EGP", Decimal("150000")), ("USD", Decimal("100000"))],
        )
        self.assertEqual(split["unallocated"], Decimal("0"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/currency-proportions?split_amount=250000")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 45.3", text)
        self.assertIn("150000", text)
        rows = self.store.list_currency_proportions(self.cid)
        usd = next(r for r in rows if r["currency"] == "USD")
        # EUR otherwise-stated refused while total is 100
        status, _, payload, _ = self.create(
            reference=["CP-3"],
            currency=["EUR"],
            percent=["10"],
            basis=["otherwise_stated"],
            stated_reference=["PCC 45.3 note"],
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("GCC 45.3", payload.decode())
        status, _, payload, _ = self.act(usd["id"], "cancel", reason="USD part removed")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.currency_proportion_totals(self.cid)
        self.assertEqual(totals["total_percent"], Decimal("60"))
        self.assertEqual(totals["remaining_percent"], Decimal("40"))
        self.assertFalse(totals["complete"])
        split = self.store.split_currency_proportions(self.cid, "250000")
        self.assertEqual(split["unallocated"], Decimal("100000"))
        status, _, payload, _ = self.create(
            reference=["CP-3"],
            currency=["EUR"],
            percent=["10"],
            basis=["otherwise_stated"],
            stated_reference=["PCC 45.3 note"],
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.currency_proportion_totals(self.cid)
        self.assertEqual(totals["total_percent"], Decimal("70"))
        self.assertEqual(totals["otherwise_stated"], 1)
        # restoring USD now would exceed 100: refused, nothing changed
        status, _, payload, _ = self.act(usd["id"], "restore", reason="USD back")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(
            self.store.currency_proportion_totals(self.cid)["total_percent"],
            Decimal("70"),
        )

    def test_refusals_store_nothing(self):
        self.build()
        cases = (
            {"reference": ["cp-1\u2060"]},  # invisible duplicate
            {"reference": ["CP-9"], "currency": [" egp "]},  # same currency
            {"reference": ["CP-9"], "currency": ["EUR"], "percent": ["0"]},
            {"reference": ["CP-9"], "currency": ["EUR"], "percent": ["-5"]},
            {"reference": ["CP-9"], "currency": ["EUR"], "percent": ["101"]},
            {"reference": ["CP-9"], "currency": ["EUR"], "percent": ["abc"]},
            {"reference": ["CP-9"], "currency": [""]},
            {"reference": ["CP-9"], "currency": ["EUR"], "basis": [""]},
            {  # otherwise stated without naming where
                "reference": ["CP-9"],
                "currency": ["EUR"],
                "percent": ["1"],
                "basis": ["otherwise_stated"],
            },
            {  # stated reference on contract-price basis
                "reference": ["CP-9"],
                "currency": ["EUR"],
                "percent": ["1"],
                "stated_reference": ["PCC note"],
            },
        )
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
            self.assertEqual(self.store.currency_proportion_totals(self.cid)["standing"], 2)


if __name__ == "__main__":
    unittest.main()

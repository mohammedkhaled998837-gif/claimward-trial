"""Bid exchange rates register (SPD GCC 48.1).

Hand figures: USD 48.5 EGP per USD (employer_per_payment):
1000 USD -> 48500 EGP. EUR 52.25: 200 EUR -> 10450 EGP.
GBP 0.015 GBP per EGP (payment_per_employer):
150 GBP -> 10000 EGP. Standing 3. Cancel EUR: standing 2
and EUR conversion refused named.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class BidExchangeRates1948Test(unittest.TestCase):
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
            "reference": ["FX-1948"],
            "payment_currency": ["USD"],
            "employer_currency": ["EGP"],
            "rate": ["48.5"],
            "rate_basis": ["employer_per_payment"],
            "bid_reference": ["BID-1948 schedule of rates"],
            "bid_date": ["2026-12-01"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/bid-exchange-rates", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/bid-exchange-rates/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        for over in (
            {},
            {
                "reference": ["FX-1948B"],
                "payment_currency": ["EUR"],
                "rate": ["52.25"],
            },
            {
                "reference": ["FX-1948C"],
                "payment_currency": ["GBP"],
                "rate": ["0.015"],
                "rate_basis": ["payment_per_employer"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures_and_conversion(self):
        self.build()
        totals = self.store.bid_exchange_rate_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["currencies"], ["EUR", "GBP", "USD"])
        usd = self.store.convert_bid_exchange(self.cid, "USD", Decimal("1000"))
        self.assertEqual(usd["converted"], "48500.0")
        self.assertEqual(usd["employer_currency"], "EGP")
        self.assertIn("GCC 48.1", usd["standing"])
        eur = self.store.convert_bid_exchange(self.cid, "EUR", Decimal("200"))
        self.assertEqual(Decimal(eur["converted"]), Decimal("10450"))
        gbp = self.store.convert_bid_exchange(self.cid, "GBP", Decimal("150"))
        self.assertEqual(Decimal(gbp["converted"]), Decimal("10000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/bid-exchange-rates")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 48.1", text)
        self.assertIn("48.5", text)

    def test_refusals_store_nothing(self):
        self.build()
        for over in (
            {"reference": ["FX-1948D"], "payment_currency": ["usd "]},
            {"reference": ["FX-1948E"], "payment_currency": ["EGP"]},
            {"reference": ["FX-1948F"], "payment_currency": ["CHF"], "rate": ["0"]},
            {"reference": ["FX-1948G"], "payment_currency": ["CHF"], "rate": ["-1"]},
            {"reference": ["FX-1948H"], "payment_currency": ["CHF"], "rate_basis": [""]},
            {"reference": ["FX-1948I"], "payment_currency": [""], "rate": ["1"]},
            {"reference": ["FX-1948J"], "payment_currency": ["CHF"], "bid_reference": [""]},
            {"reference": ["FX-1948\u2060"], "payment_currency": ["CHF"], "rate": ["1"]},
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.bid_exchange_rate_totals(self.cid)["standing"], 3)
        with self.assertRaises(ValueError):
            self.store.convert_bid_exchange(self.cid, "CHF", Decimal("10"))

    def test_correct_cancel_restore(self):
        self.build()
        rows = self.store.list_bid_exchange_rates(self.cid)
        eur = next(r for r in rows if r["payment_currency"] == "EUR")
        status, _, payload, _ = self.act(eur["id"], "correct", rate="53", reason="bid schedule re-read")
        self.assertEqual(status, 303, payload.decode())
        got = self.store.convert_bid_exchange(self.cid, "EUR", Decimal("200"))
        self.assertEqual(Decimal(got["converted"]), Decimal("10600"))
        status, _, payload, _ = self.act(eur["id"], "cancel", reason="currency dropped")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.bid_exchange_rate_totals(self.cid)["standing"], 2)
        with self.assertRaises(ValueError):
            self.store.convert_bid_exchange(self.cid, "EUR", Decimal("200"))
        status, _, payload, _ = self.act(eur["id"], "restore", reason="currency back")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.bid_exchange_rate_totals(self.cid)["standing"], 3)


if __name__ == "__main__":
    unittest.main()

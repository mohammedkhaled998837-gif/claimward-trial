"""Contract exchange rates for forecast conversion (SPD GCC 43.1).

Hand figures: contract currency is جنيه مصري EGP. Forecast USD
2027-03=1000, 2027-04=500 (total 1500). CER-1 USD->EGP at
to_per_from 50 converts to 50000 + 25000 = 75000 EGP. CER-2
EUR->EGP at from_per_to 0.02 converts 100 EUR to 5000 EGP.
Cancel CER-1: forecast unconverted again. Restore: 75000.
Correct CER-1 to 51: 76500, history keeps 50.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

# Arabic stays: this is user-entered currency data, not program text.
EGP = "جنيه مصري EGP"


class ContractExchangeRates2409Test(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["CER-1"],
            "from_currency": ["USD"],
            "to_currency": [EGP],
            "rate": ["50"],
            "rate_basis": ["to_per_from"],
            "source_reference": ["Contract PCC exchange table"],
            "rate_date": ["2027-01-15"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/contract-exchange-rates", form)

    def forecast(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/cash-flow-forecasts",
            {
                "reference": ["FC-1"],
                "forecast_date": ["2027-02-01"],
                "currency": ["USD"],
                "lines": ["2027-03 = 1000\n2027-04 = 500"],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def forecast_page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cash-flow-forecasts")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_convert_cancel_restore_correct(self):
        self.forecast()
        self.assertIn("not converted", self.forecast_page())
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="CER-2",
                from_currency="EUR",
                rate="0.02",
                rate_basis="from_per_to",
            )[0],
            303,
        )
        totals = self.store.contract_exchange_rate_totals(self.cid)
        self.assertEqual(totals["standing"], 2)
        converted = self.store.convert_contract_exchange(self.cid, "USD", EGP, Decimal("1500"))
        self.assertEqual(Decimal(converted["converted"]), Decimal("75000"))
        converted_eur = self.store.convert_contract_exchange(self.cid, "EUR", EGP, Decimal("100"))
        self.assertEqual(Decimal(converted_eur["converted"]), Decimal("5000"))
        body = self.forecast_page()
        self.assertIn("75,000.00", body)
        self.assertIn("CER-1", body)
        self.assertIn("GCC 43.1", body)
        rows = {r["reference"]: r for r in self.store.list_contract_exchange_rates(self.cid)}
        status, *_ = self.post(f"/contract-exchange-rates/{rows['CER-1']['id']}/cancel", {"reason": ["rate withdrawn"]})
        self.assertEqual(status, 303)
        self.assertIn("not converted", self.forecast_page())
        status, *_ = self.post(f"/contract-exchange-rates/{rows['CER-1']['id']}/restore", {"reason": ["rate stands"]})
        self.assertEqual(status, 303)
        self.assertIn("75,000.00", self.forecast_page())
        status, _, payload, _ = self.post(
            f"/contract-exchange-rates/{rows['CER-1']['id']}/correct",
            {"rate": ["51"], "reason": ["PCC table corrected"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertIn("76,500.00", self.forecast_page())
        row = self.store.get_contract_exchange_rate(rows["CER-1"]["id"])
        self.assertIn("50", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "CER-9", "from_currency": ""},
            {"reference": "CER-9", "to_currency": "usd"},
            {"reference": "CER-9", "from_currency": "GBP", "rate": "0"},
            {"reference": "CER-9", "from_currency": "GBP", "rate": "-2"},
            {"reference": "CER-9", "from_currency": "GBP", "rate": ""},
            {"reference": "CER-9", "from_currency": "GBP", "rate_basis": ""},
            {"reference": "CER-9", "from_currency": "GBP", "rate_basis": "guessed"},
            {"reference": "CER-9", "from_currency": "GBP", "source_reference": ""},
            {"reference": "CER-9", "from_currency": "GBP", "rate_date": "15/01/2027"},
            {"reference": " cer-1 ", "from_currency": "GBP"},
            {"reference": "CER-9", "from_currency": " usd "},
            {"reference": "CER-9", "from_currency": EGP, "to_currency": "USD"},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.contract_exchange_rate_totals(self.cid)["standing"], 1)

    def test_no_token_and_archived_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/contract-exchange-rates",
            {"reference": ["CER-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.create()[0], 303)
        row = self.store.list_contract_exchange_rates(self.cid)[0]
        status, *_ = self.post(f"/contracts/{self.cid}/archive", {"archived": ["1"], "reason": ["contract closed"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.create(reference="CER-2", from_currency="EUR")[0], 400)
        self.assertEqual(
            self.post(f"/contract-exchange-rates/{row['id']}/correct", {"rate": ["51"], "reason": ["x"]})[0],
            400,
        )
        self.assertEqual(
            self.post(f"/contract-exchange-rates/{row['id']}/cancel", {"reason": ["x"]})[0],
            400,
        )
        self.assertEqual(self.store.contract_exchange_rate_totals(self.cid)["standing"], 1)


if __name__ == "__main__":
    unittest.main()

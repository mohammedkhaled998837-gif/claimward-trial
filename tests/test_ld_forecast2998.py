"""Delay damages exposure forecast: user-entered forecast completion.

Hand calculation (contract amount 300000, completion 2027-12-31,
delay damages 1000 per day, cap 10% of original = 30000):
- F-1 forecast 2028-01-20: delay 20 days, exposure 20000,
  cap headroom 10000.
- F-2 forecast 2028-02-15: delay 46 days, raw 46000, exposure
  capped at 30000, headroom 0.
- F-3 forecast 2027-12-20: 11 days early, delay 0, exposure 0.
Correcting F-1 to 2028-01-10: delay 10, exposure 10000.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class LdForecastTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> Any:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def add(self, reference: str, forecast: str, basis: str = "programme rev 4") -> None:
        self.ok(
            f"/contracts/{self.cid}/ld-forecast",
            {"reference": [reference], "forecast_date": [forecast], "basis": [basis]},
        )

    def row(self, reference: str) -> dict[str, Any]:
        return next(r for r in self.store.list_ld_forecast(self.cid) if r["reference"] == reference)

    def test_ld_forecast_hand_calc(self) -> None:
        self.add("F-1", "2028-01-20")
        self.add("F-2", "2028-02-15")
        self.add("F-3", "2027-12-20")
        f1 = self.row("F-1")
        self.assertEqual(f1["delay_days"], 20)
        self.assertEqual(f1["exposure"], D("20000"))
        self.assertEqual(f1["cap_headroom"], D("10000"))
        self.assertFalse(f1["cap_reached"])
        f2 = self.row("F-2")
        self.assertEqual(f2["delay_days"], 46)
        self.assertEqual(f2["raw_exposure"], D("46000"))
        self.assertEqual(f2["exposure"], D("30000"))
        self.assertEqual(f2["cap_headroom"], D("0"))
        self.assertTrue(f2["cap_reached"])
        f3 = self.row("F-3")
        self.assertEqual(f3["delay_days"], 0)
        self.assertEqual(f3["early_days"], 11)
        self.assertEqual(f3["exposure"], D("0"))
        totals = self.store.ld_forecast_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["revised_completion_date"], "2027-12-31")
        self.assertEqual(totals["rate_per_day"], D("1000"))
        self.assertEqual(totals["cap"], D("30000"))
        self.assertEqual(totals["worst_exposure"], D("30000"))
        # Correct F-1: delay 10, exposure 10000.
        self.ok(
            f"/ld-forecast/{f1['id']}/correct",
            {"forecast_date": ["2028-01-10"], "reason": ["recovery programme"]},
        )
        f1 = self.row("F-1")
        self.assertEqual((f1["delay_days"], f1["exposure"]), (10, D("10000")))
        # Cancel F-2: worst falls to F-1; restore brings it back.
        self.ok(f"/ld-forecast/{f2['id']}/cancel", {"reason": ["superseded"]})
        self.assertEqual(self.store.ld_forecast_totals(self.cid)["worst_exposure"], D("10000"))
        self.ok(f"/ld-forecast/{f2['id']}/restore", {"reason": ["still possible"]})
        self.assertEqual(self.store.ld_forecast_totals(self.cid)["worst_exposure"], D("30000"))
        # Screen and CSV carry the same numbers.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/ld-forecast", {}, None)
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("F-2", text)
        self.assertIn("30000", text)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/ld-forecast.csv", {}, None)
        self.assertEqual(status, 200)
        csv_text = payload.decode()
        self.assertIn("F-1,2028-01-10", csv_text)
        self.assertIn("10000", csv_text)

    def test_ld_forecast_refusals_store_nothing(self) -> None:
        self.add("F-1", "2028-01-20")
        cases = [
            ({"reference": [""], "forecast_date": ["2028-01-20"], "basis": ["x"]}, "reference"),
            ({"reference": ["F-9"], "forecast_date": [""], "basis": ["x"]}, "forecast_date"),
            ({"reference": ["F-9"], "forecast_date": ["20/13/2028"], "basis": ["x"]}, "forecast_date"),
            ({"reference": ["f-1"], "forecast_date": ["2028-03-01"], "basis": ["x"]}, "F-1"),
        ]
        for form, named in cases:
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/ld-forecast", form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(named, payload.decode())
        self.assertEqual(len(self.store.list_ld_forecast(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

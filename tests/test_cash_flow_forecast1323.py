"""Cash flow forecast register (SPD GCC 43.1).

Hand figures: BOQ A 100x1000 + B 200x500 + C 50x2000 = 300,000 EGP,
retention 5%, advance recovery 10% of gross.
Forecast CF-1323 dated 2026-01-05: 2026-01 = 30,000,
2026-02 = 50,000; total 80,000.
Claim 1 (period ending 2026-01-31) A current 40: gross 40,000,
retention 2,000, advance recovery 4,000, net certified 34,000.
Difference Jan = 34,000 - 30,000 = +4,000.
Claim 2 (period ending 2026-02-28) B current 40: gross 20,000,
retention 1,000, advance recovery 2,000, net certified 17,000.
Difference Feb = 17,000 - 50,000 = -33,000.
Actual total 51,000 against forecast total 80,000.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class CashFlowForecast1323Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        if path.endswith("/submit"):
            form.setdefault("submitted_date", ["2026-02-01"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2026-02-05"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def record_forecast(self, **over):
        form = {
            "reference": ["CF-1323"],
            "forecast_date": ["2026-01-05"],
            # Arabic currency text is user-entered data, kept to prove it is stored and shown as written.
            "currency": ["جنيه مصري EGP"],
            "lines": ["2026-01 = 30000\n2026-02 = 50000"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/cash-flow-forecasts", form)

    def certify_claim(self, period_from, period_to, code, qty):
        status, _, payload, headers = self.post(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": [period_from],
                "period_to": [period_to],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                "delay_days": ["0"],
                **{f"current_{item_id}": ["0"] for item_id in self.ids.values()},
                f"current_{self.ids[code]}": [qty],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        for action in ("submit", "certify"):
            status, _, payload, _ = self.post(f"/claims/{claim_id}/{action}", {})
            self.assertEqual(status, 303, payload.decode())
        return claim_id

    def test_forecast_vs_actual_certified(self):
        status, _, payload, _ = self.record_forecast()
        self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_cash_flow_forecasts(self.cid)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["reference"], "CF-1323")
        self.assertEqual(
            [(line["month"], line["amount"]) for line in rows[0]["lines"]],
            [("2026-01", "30000"), ("2026-02", "50000")],
        )
        self.certify_claim("2026-01-01", "2026-01-31", "A", "40")
        self.certify_claim("2026-02-01", "2026-02-28", "B", "40")
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cash-flow-forecasts")
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        for needle in (
            "30,000.00",
            "34,000.00",
            "4,000.00",
            "50,000.00",
            "17,000.00",
            "-33,000.00",
            "80,000.00",
            "51,000.00",
        ):
            self.assertIn(needle, text)

    def test_refusals_store_nothing(self):
        status, _, payload, _ = self.record_forecast()
        self.assertEqual(status, 303, payload.decode())
        cases = [
            ({"reference": [" cf-1323 "]}, "CF-1323"),
            ({"reference": ["CF-2"], "lines": ["2026-01 = 1\n2026-01 = 2"]}, "2026-01"),
            ({"reference": ["CF-3"], "lines": ["2026-13 = 1"]}, "2026-13"),
            ({"reference": ["CF-4"], "lines": ["2026-01 = -5"]}, "-5"),
            ({"reference": ["CF-5"], "lines": [""]}, "lines"),
            ({"reference": ["CF-6"], "currency": [""]}, "currency"),
            ({"reference": [""], "lines": ["2026-01 = 1"]}, "reference"),
        ]
        for over, needle in cases:
            status, _, payload, _ = self.record_forecast(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_cash_flow_forecasts(self.cid)), 1)

    def test_cancel_restore_and_current_version(self):
        self.record_forecast()
        status, _, payload, _ = self.record_forecast(
            reference=["CF-1323-B"],
            forecast_date=["2026-02-03"],
            lines=["2026-02 = 20000\n2026-03 = 10000"],
        )
        self.assertEqual(status, 303, payload.decode())
        current = self.store.current_cash_flow_forecast(self.cid)
        self.assertEqual(current["reference"], "CF-1323-B")
        status, _, payload, _ = self.post(
            f"/cash-flow-forecasts/{current['id']}/cancel", {"reason": ["program reissued"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.current_cash_flow_forecast(self.cid)["reference"], "CF-1323")
        status, _, payload, _ = self.post(f"/cash-flow-forecasts/{current['id']}/cancel", {"reason": ["again"]})
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(f"/cash-flow-forecasts/{current['id']}/restore", {"reason": [""]})
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(
            f"/cash-flow-forecasts/{current['id']}/restore", {"reason": ["back in force"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.current_cash_flow_forecast(self.cid)["reference"], "CF-1323-B")
        history = self.store.list_cash_flow_forecasts(self.cid)[1]["history"]
        self.assertIn("program reissued", history)
        self.assertIn("back in force", history)

    def test_other_currency_not_converted_or_compared(self):
        status, _, payload, _ = self.record_forecast(currency=["USD"], lines=["2026-01 = 1000"])
        self.assertEqual(status, 303, payload.decode())
        self.certify_claim("2026-01-01", "2026-01-31", "A", "40")
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cash-flow-forecasts")
        text = payload.decode()
        self.assertIn("USD", text)
        self.assertIn("not converted", text)
        self.assertNotIn("-33,000.00", text)


if __name__ == "__main__":
    unittest.main()

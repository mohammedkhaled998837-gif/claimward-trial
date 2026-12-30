"""Advance balance recovery forecast from future gross the user writes.

Hand calculation: contract 300,000, advance 10% = 30,000, recovery
10% of gross. Claim 1 certified gross 110,000, recovery 11,000,
balance 19,000. AF-1 future gross 100,000 -> recovery 10,000, balance
9,000. AF-2 gross 120,000 -> raw 12,000 capped at 9,000, balance 0,
fully recovered at AF-2. AF-3 gross 50,000 -> recovery 0. Totals
gross 270,000, recovery 19,000, remaining 0. Correcting AF-1 gross to
50,000 -> recovery 5,000, AF-2 recovery 12,000 balance 2,000, AF-3
recovery capped 2,000 balance 0. Cancelling AF-2 -> AF-1 5,000 and
AF-3 5,000, remaining 9,000; restoring returns remaining 0.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class AdvanceForecastTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        headers = self.ok(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": ["2027-01-04"],
                "period_to": ["2027-01-05"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        claim1 = int(headers["Location"].rsplit("/", 1)[1])
        meas = (
            b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
            b"1,A,40,2027-01-05,axis-a,excavation\n"
            b"1,B,100,2027-01-05,axis-b,concrete\n"
            b"1,C,10,2027-01-05,axis-c,brickwork\n"
        )
        self.ok(
            f"/claims/{claim1}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", meas)},
        )
        self.ok(f"/claims/{claim1}/submit", {"submitted_date": ["2027-01-05"]})
        self.ok(f"/claims/{claim1}/certify", {"certificate_date": ["2027-01-06"]})

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None, files: Any = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path: str, form: dict[str, Any] | None = None, files: Any = None) -> Any:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def add(self, ref: str, **over: str) -> None:
        form = {
            "reference": [ref],
            "label": ["expected February claim"],
            "expected_date": ["2027-02-28"],
            "expected_gross": ["100000"],
            "manual_recovery": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/advance-forecast", form)

    def row(self, ref: str) -> dict[str, Any]:
        return next(r for r in self.store.list_advance_forecast(self.cid) if r["reference"] == ref)

    def test_advance_forecast_hand_calc(self) -> None:
        self.add("AF-1")
        self.add("AF-2", label="=SUM(A1) March claim", expected_date="2027-03-31", expected_gross="120000")
        self.add("AF-3", label="April claim", expected_date="2027-04-30", expected_gross="50000")
        totals = self.store.advance_forecast_totals(self.cid)
        self.assertEqual(totals["balance_now"], D("19000.00"))
        self.assertTrue(totals["balance_recorded"])
        self.assertEqual(totals["method"], "percent_of_gross")
        lines = {line["reference"]: line for line in totals["lines"]}
        self.assertEqual(lines["AF-1"]["recovery"], D("10000.00"))
        self.assertEqual(lines["AF-1"]["balance_after"], D("9000.00"))
        self.assertEqual(lines["AF-2"]["recovery"], D("9000.00"))
        self.assertEqual(lines["AF-2"]["balance_after"], D("0.00"))
        self.assertEqual(lines["AF-3"]["recovery"], D("0.00"))
        self.assertEqual(totals["future_gross"], D("270000"))
        self.assertEqual(totals["future_recovery"], D("19000.00"))
        self.assertEqual(totals["remaining"], D("0.00"))
        self.assertEqual(totals["fully_recovered_at"], "AF-2")

        af1 = self.row("AF-1")
        self.ok(
            f"/advance-forecast/{af1['id']}/correct",
            {
                "expected_date": ["2027-02-28"],
                "expected_gross": ["50000"],
                "manual_recovery": [""],
                "reason": ["February work slipped"],
            },
        )
        totals = self.store.advance_forecast_totals(self.cid)
        lines = {line["reference"]: line for line in totals["lines"]}
        self.assertEqual(lines["AF-1"]["recovery"], D("5000.00"))
        self.assertEqual(lines["AF-2"]["recovery"], D("12000.00"))
        self.assertEqual(lines["AF-2"]["balance_after"], D("2000.00"))
        self.assertEqual(lines["AF-3"]["recovery"], D("2000.00"))
        self.assertEqual(totals["remaining"], D("0.00"))
        self.assertEqual(totals["fully_recovered_at"], "AF-3")
        self.assertIn("100000 -> 50000", self.row("AF-1")["history"])

        af2 = self.row("AF-2")
        self.ok(f"/advance-forecast/{af2['id']}/cancel", {"reason": ["March claim merged into April"]})
        totals = self.store.advance_forecast_totals(self.cid)
        self.assertEqual(totals["future_recovery"], D("10000.00"))
        self.assertEqual(totals["remaining"], D("9000.00"))
        self.assertEqual(totals["fully_recovered_at"], "")
        self.assertEqual(totals["cancelled"], 1)
        self.ok(f"/advance-forecast/{af2['id']}/restore", {"reason": ["March claim stands"]})
        totals = self.store.advance_forecast_totals(self.cid)
        self.assertEqual(totals["remaining"], D("0.00"))
        self.assertEqual(totals["fully_recovered_at"], "AF-3")

        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/advance-forecast", {}, None)
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("AF-1", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/advance-forecast.csv", {}, None)
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode("utf-8-sig")
        self.assertIn("AF-2", text)
        self.assertIn("'=SUM(A1) March claim", text)

    def test_advance_forecast_refusals_store_nothing(self) -> None:
        self.add("AF-1")
        cases = [
            ({"reference": [" af-1 "]}, "AF-1"),
            ({"reference": ["AF-9"], "label": [""]}, "label"),
            ({"reference": ["AF-9"], "expected_date": [""]}, "expected_date"),
            ({"reference": ["AF-9"], "expected_date": ["28/02/2027"]}, "expected_date"),
            ({"reference": ["AF-9"], "expected_gross": [""]}, "expected_gross"),
            ({"reference": ["AF-9"], "expected_gross": ["0"]}, "expected_gross"),
            ({"reference": ["AF-9"], "expected_gross": ["-5"]}, "expected_gross"),
            ({"reference": ["AF-9"], "manual_recovery": ["1000"]}, "manual_recovery"),
        ]
        for over, named in cases:
            form = {
                "reference": ["AF-9"],
                "label": ["expected claim"],
                "expected_date": ["2027-02-28"],
                "expected_gross": ["100000"],
                "manual_recovery": [""],
            }
            form.update({k: v for k, v in over.items()})
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/advance-forecast", form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(named, payload.decode())
        self.assertEqual(len(self.store.list_advance_forecast(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

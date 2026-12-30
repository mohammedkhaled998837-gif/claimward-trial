"""Retention release forecast: held now against expected releases
the user writes; the program invents no date or amount.

Hand calculation: claim 1 certified gross 110,000, retention 5%
withheld 5,500, held 5,500. RF-1 first half 2,750 expected
2027-12-31; RF-2 second half 2,000 expected 2028-12-31. Planned
4,750, unplanned 750. As of 2028-01-15 overdue is RF-1 2,750 and
upcoming 2,000. Correcting RF-2 to 2,750 makes planned 5,500 and
unplanned 0. RF-3 1,000 expected 2029-06-30 makes planned 6,500,
over-planned 1,000 named; cancelling it returns planned to 5,500.
Cancelling RF-1 leaves planned 2,750, unplanned 2,750, overdue 0.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class RetentionForecastTest(unittest.TestCase):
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
            "label": ["first half at completion"],
            "expected_date": ["2027-12-31"],
            "amount": ["2750"],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/retention-forecast", form)

    def row(self, ref: str) -> dict[str, Any]:
        return next(r for r in self.store.list_retention_forecast(self.cid) if r["reference"] == ref)

    def test_retention_forecast_hand_calc(self) -> None:
        self.add("RF-1")
        self.add("RF-2", label="second half after defects", expected_date="2028-12-31", amount="2000")
        totals = self.store.retention_forecast_totals(self.cid, as_of="2028-01-15")
        self.assertEqual(totals["held"], D("5500.00"))
        self.assertTrue(totals["held_recorded"])
        self.assertEqual(totals["planned"], D("4750"))
        self.assertEqual(totals["unplanned"], D("750.00"))
        self.assertEqual(totals["over_planned"], D("0"))
        self.assertEqual(totals["overdue_count"], 1)
        self.assertEqual(totals["overdue_amount"], D("2750"))
        self.assertEqual(totals["overdue_refs"], ["RF-1"])
        self.assertEqual(totals["upcoming_amount"], D("2000"))
        self.assertEqual(totals["by_month"], {"2027-12": D("2750"), "2028-12": D("2000")})

        # No as-of written: nothing is judged overdue.
        unjudged = self.store.retention_forecast_totals(self.cid)
        self.assertEqual(unjudged["overdue_count"], 0)
        self.assertFalse(unjudged["as_of"])

        rf2 = self.row("RF-2")
        self.ok(
            f"/retention-forecast/{rf2['id']}/correct",
            {"expected_date": ["2028-12-31"], "amount": ["2750"], "reason": ["half of held"]},
        )
        totals = self.store.retention_forecast_totals(self.cid, as_of="2028-01-15")
        self.assertEqual(totals["planned"], D("5500"))
        self.assertEqual(totals["unplanned"], D("0.00"))
        self.assertIn("2000 -> 2750", self.row("RF-2")["history"])

        self.add("RF-3", label="=SUM(A1) extra", expected_date="2029-06-30", amount="1000")
        totals = self.store.retention_forecast_totals(self.cid, as_of="2028-01-15")
        self.assertEqual(totals["planned"], D("6500"))
        self.assertEqual(totals["over_planned"], D("1000.00"))
        rf3 = self.row("RF-3")
        self.ok(f"/retention-forecast/{rf3['id']}/cancel", {"reason": ["not expected"]})
        totals = self.store.retention_forecast_totals(self.cid, as_of="2028-01-15")
        self.assertEqual(totals["planned"], D("5500"))
        self.assertEqual(totals["cancelled"], 1)

        rf1 = self.row("RF-1")
        self.ok(f"/retention-forecast/{rf1['id']}/cancel", {"reason": ["released early"]})
        totals = self.store.retention_forecast_totals(self.cid, as_of="2028-01-15")
        self.assertEqual(totals["planned"], D("2750"))
        self.assertEqual(totals["unplanned"], D("2750.00"))
        self.assertEqual(totals["overdue_count"], 0)
        self.ok(f"/retention-forecast/{rf1['id']}/restore", {"reason": ["still held"]})
        totals = self.store.retention_forecast_totals(self.cid, as_of="2028-01-15")
        self.assertEqual(totals["planned"], D("5500"))
        self.assertEqual(totals["overdue_refs"], ["RF-1"])

        status, _, payload, _ = self.app.handle(
            "GET", f"/contracts/{self.cid}/retention-forecast?as_of=2028-01-15", {}, None
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("RF-1", payload.decode())
        status, _, payload, _ = self.app.handle(
            "GET", f"/contracts/{self.cid}/retention-forecast.csv?as_of=2028-01-15", {}, None
        )
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode("utf-8-sig")
        self.assertIn("RF-1", text)
        self.assertIn("'=SUM(A1) extra", text)
        # A basic-format as-of date is the same day written another
        # way: it must judge the same tranches overdue, not more.
        basic = self.store.retention_forecast_totals(self.cid, as_of="20280115")
        self.assertEqual(basic["as_of"], "2028-01-15")
        self.assertEqual(basic["overdue_refs"], ["RF-1"])
        status, _, payload, _ = self.app.handle(
            "GET", f"/contracts/{self.cid}/retention-forecast.csv?as_of=20280115", {}, None
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("as_of,2028-01-15", payload.decode("utf-8-sig"))
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/retention-forecast.csv", {}, None)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("as_of", payload.decode())

    def test_retention_forecast_refusals_store_nothing(self) -> None:
        self.add("RF-1")
        cases = [
            ({"reference": [" rf-1 "]}, "RF-1"),
            ({"reference": ["RF-9"], "label": [""]}, "label"),
            ({"reference": ["RF-9"], "expected_date": [""]}, "expected_date"),
            ({"reference": ["RF-9"], "expected_date": ["31/12/2027"]}, "expected_date"),
            ({"reference": ["RF-9"], "amount": [""]}, "amount"),
            ({"reference": ["RF-9"], "amount": ["0"]}, "amount"),
            ({"reference": ["RF-9"], "amount": ["-5"]}, "amount"),
        ]
        for over, named in cases:
            form = {
                "reference": ["RF-9"],
                "label": ["half"],
                "expected_date": ["2027-12-31"],
                "amount": ["100"],
            }
            form.update({k: v for k, v in over.items()})
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/retention-forecast", form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(named, payload.decode())
        self.assertEqual(len(self.store.list_retention_forecast(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

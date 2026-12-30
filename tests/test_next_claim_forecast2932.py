"""Next-claim forecast from measured work and materials.

Hand calculation: BOQ A 100x1000, B 200x500, C 50x2000.
Claim 1 A40 B100 C10 certified: gross 110,000.
Materials 10 delivered, 0 installed, unit 1000, contract 50%
-> on-site claim position 5,000; certified materials 0.
Before any draft the forecast gross is 5,000 and at the
user-entered 80% the expected certified gross is 4,000.
Draft claim 2 cumulative A60 B120 C10 measures 140,000, so
measured-but-uncertified work is 30,000; forecast gross
35,000; expected at 80% is 28,000; remaining 7,000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class NextClaimForecastTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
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
        self.ok(
            f"/contracts/{self.cid}/materials",
            {
                "reference": ["MAT-1"],
                "name": ["طوب Bricks"],
                "boq_code": ["C"],
                "unit": ["m2"],
                "delivered_qty": ["10"],
                "installed_qty": ["0"],
                "unit_value": ["1000"],
                "contract_pct": ["50"],
                "recorded_on": ["2027-01-07"],
            },
        )

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def test_forecast_from_measured_work_and_materials(self):
        # No draft yet: only the materials position is forecast.
        forecast = self.store.next_claim_forecast(self.cid, "80")
        self.assertEqual(forecast["certified_work_cum"], D("110000.00"))
        self.assertEqual(forecast["uncertified_work"], D("0.00"))
        self.assertEqual(forecast["materials_delta"], D("5000.00"))
        self.assertEqual(forecast["forecast_gross"], D("5000.00"))
        self.assertEqual(forecast["expected_certified_gross"], D("4000.00"))

        # Draft claim 2 measures cumulative A60 B120 C10 = 140,000.
        headers = self.ok(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": ["2027-01-06"],
                "period_to": ["2027-01-12"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        claim2 = int(headers["Location"].rsplit("/", 1)[1])
        meas2 = (
            b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
            b"2,A,20,2027-01-10,axis-a,more excavation\n"
            b"2,B,20,2027-01-10,axis-b,more concrete\n"
        )
        self.ok(
            f"/claims/{claim2}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas2.csv", meas2)},
        )
        forecast = self.store.next_claim_forecast(self.cid, "80")
        self.assertEqual(forecast["measured_work_cum"], D("140000.00"))
        self.assertEqual(forecast["uncertified_work"], D("30000.00"))
        self.assertEqual(forecast["forecast_gross"], D("35000.00"))
        self.assertEqual(forecast["expected_certified_gross"], D("28000.00"))
        self.assertEqual(forecast["remaining_after_expected"], D("7000.00"))
        lines = {line["code"]: line for line in forecast["lines"]}
        self.assertEqual(lines["A"]["uncertified_amount"], D("20000.00"))
        self.assertEqual(lines["B"]["uncertified_amount"], D("10000.00"))
        self.assertEqual(lines["C"]["uncertified_amount"], D("0.00"))

        # Screen asks for the percentage, shows it when entered.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/next-claim-forecast")
        self.assertEqual(status, 200)
        self.assertIn("expected_pct", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/next-claim-forecast?expected_pct=80")
        self.assertEqual(status, 200)
        self.assertIn("35,000.00", payload.decode())
        self.assertIn("28,000.00", payload.decode())

        # CSV carries the declared percentage and the same figures;
        # without it the export refuses instead of assuming one.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/next-claim-forecast.csv?expected_pct=80")
        self.assertEqual(status, 200)
        text = payload.decode("utf-8-sig")
        self.assertIn("expected_pct,80", text)
        self.assertIn("forecast_gross,35000.00", text)
        self.assertIn("expected_certified_gross,28000.00", text)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/next-claim-forecast.csv")
        self.assertEqual(status, 400)

        # Blank, zero, over-100 and non-numeric percentages are
        # refused by name; nothing is assumed.
        for bad in ("", "0", "101", "-5", "eighty"):
            with self.assertRaises(ValueError) as ctx:
                self.store.next_claim_forecast(self.cid, bad)
            self.assertIn("expected_pct", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

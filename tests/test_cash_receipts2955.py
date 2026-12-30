"""Forecast vs actual receipts by month, on the cash-flow page.

Hand figures: forecast 2027-01 = 30,000, 2027-02 = 50,000,
2027-03 = 10,000 (total 90,000). Claim 1 net certified 34,000,
claim 2 net certified 17,000. Payments: 20,000 on 2027-02-10 and
14,000 on 2027-02-20 to claim 1; 5,000 on 2027-02-21 to claim 2
then reversed (counts nowhere); 10,000 on 2027-03-05 to claim 2.
Receipts: Jan 0, Feb 34,000, Mar 10,000, total 44,000.
Variance receipts - forecast: Jan -30,000, Feb -16,000, Mar 0,
total -46,000. Cumulative variance: Jan -30,000, Feb -46,000,
Mar -46,000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class CashReceiptsTest(unittest.TestCase):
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
            form.setdefault("submitted_date", ["2027-02-01"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2027-02-05"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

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

    def pay(self, reference, date_paid, amount, claim_id):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments",
            {
                "reference": [reference],
                "date_paid": [date_paid],
                "amount": [amount],
                f"alloc_{claim_id}": [amount],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def test_forecast_vs_actual_receipts(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/cash-flow-forecasts",
            {
                "reference": ["CF-2955"],
                "forecast_date": ["2027-01-05"],
                "currency": ["جنيه مصري EGP"],
                "lines": ["2027-01 = 30000\n2027-02 = 50000\n2027-03 = 10000"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim1 = self.certify_claim("2027-01-01", "2027-01-31", "A", "40")
        claim2 = self.certify_claim("2027-02-01", "2027-02-28", "B", "40")
        self.pay("PAY-2955-1", "2027-02-10", "20000", claim1)
        self.pay("PAY-2955-2", "2027-02-20", "14000", claim1)
        self.pay("PAY-2955-X", "2027-02-21", "5000", claim2)
        reversed_pay = next(p for p in self.store.list_payments(self.cid) if p["reference"] == "PAY-2955-X")
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments/{reversed_pay['id']}/reverse",
            {"reason": ["paid to the wrong account"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.pay("PAY-2955-3", "2027-03-05", "10000", claim2)

        self.assertEqual(
            self.store.receipts_by_month(self.cid),
            {"2027-02": D("34000"), "2027-03": D("10000")},
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cash-flow-forecasts")
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        for needle in (
            "Forecast vs actual receipts",
            "34,000.00",
            "-30,000.00",
            "-16,000.00",
            "44,000.00",
            "-46,000.00",
            "cash-receipts.csv",
        ):
            self.assertIn(needle, text)

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cash-receipts.csv")
        self.assertEqual(status, 200, payload.decode())
        lines = payload.decode().strip().splitlines()
        self.assertEqual(
            lines[0],
            "month,forecast,actual_receipts,variance,"
            "cumulative_forecast,cumulative_actual_receipts,"
            "cumulative_variance,currency,forecast_reference",
        )
        self.assertIn("2027-01,30000,0,-30000,30000,0,-30000", lines[1])
        self.assertIn("2027-02,50000,34000,-16000,80000,34000,-46000", lines[2])
        self.assertIn("2027-03,10000,10000,0,90000,44000,-46000", lines[3])
        self.assertIn("TOTAL,90000,44000,-46000", lines[4])
        self.assertIn("CF-2955", lines[1])

    def test_csv_refuses_without_current_forecast(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cash-receipts.csv")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("no current cash flow forecast", payload.decode())

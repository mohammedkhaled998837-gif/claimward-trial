"""BOQ tender rate vs the actual unit cost the engineer writes.

Hand calculation (sheet 2972): BOQ A rate 1000, B rate 500, C rate
2000. Claim 1 measures A40 B100 cumulative; C has no claim line.
A actual cost 850: variance +150/unit, margin 15.00%, tender value
on measured 40,000, actual cost 34,000, margin 6,000.
B actual cost 560: variance -60/unit, margin -12.00%, tender 50,000,
actual 56,000, margin -6,000, named a losing item.
C: actual cost not recorded, never zero.
Totals: recorded 2, not recorded 1, losing [B], tender measured
90,000, actual measured 90,000, margin measured 0.
Correcting B actual to 480: variance +20, margin 4.00%, margin on
measured +2,000, totals margin 8,000, losing [].
Cancelling A: recorded 1, margin measured 2,000; restoring: 8,000.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal

MEAS = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,40,2027-01-05,axis-a,excavation\n"
    b"1,B,100,2027-01-05,axis-b,concrete\n"
)


class RateVarianceTest(unittest.TestCase):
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
        status, _, payload, _ = self.post(
            f"/claims/{claim1}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("m.csv", MEAS)},
        )
        self.assertEqual(status, 303, payload.decode())

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None, files: Any = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> Any:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def add(self, code: str, actual: str, **over: str) -> None:
        form = {
            "boq_code": [code],
            "actual_unit_cost": [actual],
            "as_of": ["2027-01-06"],
            "note": ["cost records January"],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/rate-variance", form)

    def rows(self) -> dict[str, dict[str, Any]]:
        return {r["code"]: r for r in self.store.rate_variance(self.cid)}

    def test_hand_calc(self) -> None:
        self.add("A", "850")
        self.add("B", "560")
        rows = self.rows()
        a, b, c = rows["A"], rows["B"], rows["C"]
        self.assertEqual(a["tender_rate"], D("1000"))
        self.assertEqual(a["actual_unit_cost"], D("850"))
        self.assertEqual(a["variance_per_unit"], D("150"))
        self.assertEqual(a["margin_percent"], D("15.00"))
        self.assertEqual(a["measured_qty"], D("40"))
        self.assertEqual(a["tender_value_measured"], D("40000"))
        self.assertEqual(a["actual_cost_measured"], D("34000"))
        self.assertEqual(a["margin_measured"], D("6000"))
        self.assertEqual(b["variance_per_unit"], D("-60"))
        self.assertEqual(b["margin_percent"], D("-12.00"))
        self.assertEqual(b["margin_measured"], D("-6000"))
        self.assertIsNone(c["actual_unit_cost"])
        self.assertIsNone(c["variance_per_unit"])
        self.assertIsNone(c["measured_qty"])

        totals = self.store.rate_variance_totals(self.cid)
        self.assertEqual(totals["recorded"], 2)
        self.assertEqual(totals["not_recorded"], 1)
        self.assertEqual(totals["losing"], ["B"])
        self.assertEqual(totals["tender_value_measured"], D("90000"))
        self.assertEqual(totals["actual_cost_measured"], D("90000"))
        self.assertEqual(totals["margin_measured"], D("0"))

        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/rate-variance")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("B", text)
        self.assertIn("not recorded", text)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/rate-variance.csv")
        self.assertEqual(status, 200)
        csv_text = payload.decode()
        self.assertIn("A", csv_text)
        self.assertIn("850", csv_text)
        self.assertIn("-6000", csv_text)

        # Correct B actual cost 560 -> 480 with a reason.
        self.ok(
            f"/rate-variance/{b['record_id']}/correct",
            {"actual_unit_cost": ["480"], "reason": ["plant cost was double counted"]},
        )
        rows = self.rows()
        self.assertEqual(rows["B"]["variance_per_unit"], D("20"))
        self.assertEqual(rows["B"]["margin_percent"], D("4.00"))
        self.assertEqual(rows["B"]["margin_measured"], D("2000"))
        totals = self.store.rate_variance_totals(self.cid)
        self.assertEqual(totals["margin_measured"], D("8000"))
        self.assertEqual(totals["losing"], [])

        # Cancel A, then restore it.
        self.ok(f"/rate-variance/{a['record_id']}/cancel", {"reason": ["wrong cost centre"]})
        totals = self.store.rate_variance_totals(self.cid)
        self.assertEqual(totals["recorded"], 1)
        self.assertEqual(totals["margin_measured"], D("2000"))
        self.assertIsNone(self.rows()["A"]["actual_unit_cost"])
        self.ok(f"/rate-variance/{a['record_id']}/restore", {"reason": ["cost centre confirmed"]})
        totals = self.store.rate_variance_totals(self.cid)
        self.assertEqual(totals["recorded"], 2)
        self.assertEqual(totals["margin_measured"], D("8000"))

    def test_refusals_named_nothing_stored(self) -> None:
        self.add("A", "850")
        bad = [
            {"boq_code": ["B"], "actual_unit_cost": [""], "as_of": ["2027-01-06"], "note": [""]},
            {"boq_code": ["B"], "actual_unit_cost": ["-5"], "as_of": ["2027-01-06"], "note": [""]},
            {"boq_code": ["ZZ"], "actual_unit_cost": ["10"], "as_of": ["2027-01-06"], "note": [""]},
            {"boq_code": ["a"], "actual_unit_cost": ["900"], "as_of": ["2027-01-06"], "note": [""]},
            {"boq_code": ["B"], "actual_unit_cost": ["10"], "as_of": [""], "note": [""]},
        ]
        for form in bad:
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/rate-variance", form)
            self.assertEqual(status, 400, payload.decode())
        totals = self.store.rate_variance_totals(self.cid)
        self.assertEqual(totals["recorded"], 1)
        self.assertIsNone(self.rows()["B"]["actual_unit_cost"])


if __name__ == "__main__":
    unittest.main()

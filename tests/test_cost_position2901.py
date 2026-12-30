"""Cost position on the cash-flow page: actual + to-complete + commitments.

Hand calculation: contract 300,000; claim A40+B100+C10 gross certified
40,000+50,000+20,000=110,000; remaining value 190,000.
Position CP-1: actual 95,000 + cost to complete 180,000 = forecast
final cost 275,000; margin vs revised 300,000 = 25,000. Commitments
60,000+45,000+5,000=110,000, already inside cost to complete as
entered (never added twice); headroom vs remaining = 80,000.
CP-2 commitments 200,000 => headroom -10,000, named over-committed.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class CostPosition2901Test(unittest.TestCase):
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

    def certify(self):
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["2027-01-31"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "delay_days": ["0"],
            f"current_{self.ids['A']}": ["40"],
            f"current_{self.ids['B']}": ["100"],
            f"current_{self.ids['C']}": ["10"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        for action in ("submit", "certify"):
            status, _, payload, _ = self.post(f"/claims/{claim_id}/{action}", {})
            self.assertEqual(status, 303, payload.decode())

    def record(self, **over):
        form = {
            "reference": ["CP-1"],
            "as_of_date": ["2027-02-01"],
            "currency": ["جنيه مصري EGP"],
            "actual_cost": ["95000"],
            "cost_to_complete": ["180000"],
            "commitments_subcontract": ["60000"],
            "commitments_purchase": ["45000"],
            "commitments_other": ["5000"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/cost-positions", form)

    def test_position_vs_remaining_value(self):
        self.certify()
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        summary = self.store.cost_position_summary(self.cid)
        self.assertEqual(summary["revised_value"], Decimal("300000"))
        self.assertEqual(summary["certified_gross"], Decimal("110000"))
        self.assertEqual(summary["remaining_value"], Decimal("190000"))
        self.assertEqual(summary["forecast_final_cost"], Decimal("275000"))
        self.assertEqual(summary["margin"], Decimal("25000"))
        self.assertEqual(summary["commitments_total"], Decimal("110000"))
        self.assertEqual(summary["commitments_headroom"], Decimal("80000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cash-flow-forecasts")
        text = payload.decode()
        for needle in ("275,000.00", "25,000.00", "110,000.00", "80,000.00", "190,000.00"):
            self.assertIn(needle, text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cost-position.csv")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("commitments_headroom,80000", payload.decode())

    def test_over_committed_named_and_refusals(self):
        self.certify()
        status, _, payload, _ = self.record(
            reference=["CP-2"],
            commitments_subcontract=["200000"],
            commitments_purchase=["0"],
            commitments_other=["0"],
        )
        self.assertEqual(status, 303, payload.decode())
        summary = self.store.cost_position_summary(self.cid)
        self.assertEqual(summary["commitments_headroom"], Decimal("-10000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cash-flow-forecasts")
        self.assertIn("over-committed", payload.decode())
        for over, needle in [
            ({"reference": [" cp-2 "]}, "CP-2"),
            ({"reference": ["CP-3"], "actual_cost": ["-1"]}, "actual_cost"),
            ({"reference": ["CP-4"], "currency": [""]}, "currency"),
            ({"reference": ["CP-5"], "cost_to_complete": [""]}, "cost_to_complete"),
        ]:
            status, _, payload, _ = self.record(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_cost_positions(self.cid)), 1)
        # Cancel with reason: no current position, summary names it.
        row = self.store.list_cost_positions(self.cid)[0]
        status, _, payload, _ = self.post(f"/cost-positions/{row['id']}/cancel", {"reason": ["superseded figures"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertIsNone(self.store.cost_position_summary(self.cid)["current"])

    def test_unconverted_csv_labels_each_currency(self):
        # Contract-value rows stay in contract currency; position rows
        # carry the position currency. Neither is relabelled.
        self.certify()
        status, _, payload, _ = self.record(reference=["CP-USD"], currency=["USD"])
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cost-position.csv")
        text = payload.decode()
        self.assertIn("revised_value,300000,جنيه مصري EGP", text)
        self.assertIn("remaining_value,190000.00,جنيه مصري EGP", text)
        # Amounts carry the contract rounding rule's scale (sheet 3059).
        self.assertIn("actual_cost,95000.00,USD", text)
        self.assertIn("margin,,جنيه مصري EGP", text)

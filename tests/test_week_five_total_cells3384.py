"""Agreed five in one week: total cells are marked as totals.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
60, installed 25, unit 300, contract 75% -> on site 35, claim cum
35x300x75% = 7,875.00. Diary labor 10x8 idle 8 = 80/72, equipment
2x8 idle 2 = 16/14, stopped 1. Register standing 2, approved 1,
awaiting PM 1, overdue 1 at 2027-01-07, blocks B. Cost actual
70,000 + to complete 170,000 = 240,000 forecast, margin 60,000,
commitments 9,000+11,000+5,000 = 25,000, remaining 300,000,
headroom 275,000. Purchase 40x500 = 20,000; 25 received and
invoiced at 500 -> payable 12,500, not payable 12,500-12,500 = 0.00, due
2027-01-10 + 15 entered days = 2027-01-25.

The totals row on materials / diary / register is plain data-cell
markup, and the cost derived totals and purchase summary totals
carry no total mark either, although a bold shaded total style
exists: a total reads as just another entered figure on screen
and in print. Every totals value on the five must carry the
total class, and no entered/data cell may carry it.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFiveTotalCellsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self, path: str, form: dict[str, list[str]] | None = None, files: Any = None
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)  # type: ignore[return-value]

    def ok(self, path: str, form: dict[str, list[str]] | None = None, files: Any = None) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_five_screens_mark_total_cells(self) -> None:
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-TOT"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["60"],
                "installed_qty": ["25"],
                "unit_value": ["300"],
                "contract_pct": ["75"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["1"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|10|8|8\nequipment|crane|2|8|2"],
            },
        )
        for ref, kind, blocked in (("RFI-TOT", "rfi", "B"), ("SUB-TOT", "submittal", "C")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-01-04"],
                    "due_date": ["2027-01-06"],
                    "revision": [""],
                    "description": ["beam depth"],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-TOT")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-TOT"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["170000"],
                "commitments_subcontract": ["9000"],
                "commitments_purchase": ["11000"],
                "commitments_other": ["5000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/cash-flow-forecasts",
            {
                "reference": ["FC-TOT"],
                "forecast_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "lines": ["2027-02 = 100000\n2027-03 = 140000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-TOT"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["15"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["40"], "unit_price": ["500"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-TOT"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["25"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-TOT"],
                "invoiced_on": ["2027-01-10"],
                f"qty_{line_id}": ["25"],
                f"price_{line_id}": ["500"],
            },
        )

        # path -> (total-marked values in order, exact total count)
        screens = {
            # Quantities render with 3 decimals (item 4): 60/25/35
            # entered and derived now read 60.000/25.000/35.000.
            f"/contracts/{cid}/materials": (["1", "60.000", "25.000", "35.000", "7,875.00"], 5),
            f"/contracts/{cid}/site-diary": (["1", "1", "80", "72", "8", "16", "14", "2"], 8),
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": (["2", "1", "0", "1", "0", "1"], 6),
            # Forecast/receipts total rows already convert to total
            # cells (240,000 forecast, 0 certified/received, -240,000
            # difference, twice); the four cost totals follow.
            f"/contracts/{cid}/cash-flow-forecasts": (
                [
                    "240,000.00",
                    "0.00",
                    "-240,000.00",
                    "240,000.00",
                    "0.00",
                    "-240,000.00",
                    "240,000.00",
                    "60,000.00",
                    "25,000.00",
                    "275,000.00",
                ],
                10,
            ),
            f"/contracts/{cid}/purchase-orders": (
                ["20,000.00", "12,500.00", "12,500.00", "0.00"],
                4,
            ),
        }
        for path, (values, count) in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                marked = re.findall(r"class='num total'>([^<]+)<", html)
                self.assertEqual(marked, values)
                self.assertEqual(html.count("class='num total'"), count)

        purchase = self.get(f"/contracts/{cid}/purchase-orders")
        self.assertIn("2027-01-25", purchase)
        register = self.get(f"/contracts/{cid}/temporary-works?as_of=2027-01-07")
        self.assertIn("RFI-TOT", register)
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])


if __name__ == "__main__":
    unittest.main()

"""Agreed five in one week: help texts say how to enter the numbers.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
40, installed 10, unit 300, contract 75% -> on site 30, claim cum
30x300x75% = 6,750.00. Diary labor 12x8 with idle total 6 = 96/90,
equipment 3x8 with idle total 4 = 24/20. RFI blocks B while it
stands undecided; the approved submittal blocks nothing. Cost
actual 70,000 + to complete 190,000 = forecast 260,000, margin
40,000, commitments 45,000, remaining 300,000, headroom 255,000.
Purchase 50x400 = 20,000; 30 delivered and invoiced at 400 ->
payable 12,000, still to deliver 20, due invoice 2027-01-08 + 14
entered days = 2027-01-22.

Each screen's help must state the entry rule that makes those
numbers come out: percentage written as 75 not 0.75, idle hours as
the total for the whole line, blocked items only while undecided,
the cost formulas, and a blank purchase quantity line meaning the
line is not in that delivery/invoice. Date fields show their
format where the engineer types.
"""

import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFiveHelpTest(unittest.TestCase):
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

    def test_five_help_texts_match_hand_calculation(self) -> None:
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
                "reference": ["MAT-HLP"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["40"],
                "installed_qty": ["10"],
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
                "stopped_hours": ["2"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|12|8|6\nequipment|crane|3|8|4"],
            },
        )
        for ref, kind, blocked in (("RFI-HLP", "rfi", "B"), ("SUB-HLP", "submittal", "C")):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-HLP")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-HLP"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["190000"],
                "commitments_subcontract": ["25000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["5000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-HLP"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["50"], "unit_price": ["400"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-HLP"], "delivered_on": ["2027-01-07"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-HLP"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{line_id}": ["30"],
                f"price_{line_id}": ["400"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": (
                ["6,750.00"],
                [
                    "Write the percentage itself",
                    "if the contract says 75%, not 0.75",
                    "write 75",
                    "not 0.75",
                    "name='recorded_on' placeholder='YYYY-MM-DD",
                ],
            ),
            f"/contracts/{cid}/site-diary": (
                [">96<", ">90<", ">24<", ">20<"],
                ["not per person: 12 workers × 8 hours with idle 6 means", "total idle for the whole line"],
            ),
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": (
                ["RFI-HLP", "Blocked BOQ items now: <strong class='num'>B</strong>"],
                [
                    "awaiting PM approval and must not be used",
                    "standing with no decision",
                    "(Blocked BOQ items count only while standing with no decision;",
                ],
            ),
            f"/contracts/{cid}/cash-flow-forecasts": (
                ["260,000.00", "40,000.00", "45,000.00", "255,000.00"],
                [
                    "Remaining = revised value − certified cumulative",
                    "Forecast final = actual + cost to complete",
                    "revised value − forecast final; commitments headroom =",
                    "remaining value − commitments",
                ],
            ),
            f"/contracts/{cid}/purchase-orders": (
                ["20,000.00", "12,000.00", "2027-01-22"],
                [
                    "quantity line means that line is not in this document",
                    "blank quantity line",
                    "name='ordered_on' required placeholder='YYYY-MM-DD",
                    "name='delivered_on' required placeholder='YYYY-MM-DD",
                    "name='invoiced_on' required placeholder='YYYY-MM-DD",
                ],
            ),
        }
        for path, (totals, help_needles) in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)
                for needle in help_needles:
                    self.assertIn(needle, html)


if __name__ == "__main__":
    unittest.main()

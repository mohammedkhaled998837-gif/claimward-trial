"""Agreed five in one week: printed screens carry totals, not forms.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
30, installed 6, unit 250, contract 80% -> on site 24, claim cum
24x250x80% = 4,800.00. Diary labor 10x8 idle 5 = 80/75, equipment
2x8 idle 2 = 16/14. RFI blocks B; the submittal is approved and
blocks nothing. Cost actual 60,000 + to complete 200,000 = 260,000
forecast, margin 40,000, commitments 50,000, remaining 300,000,
headroom 250,000. Purchase 40x500 = 20,000; 25 received and
invoiced at 500 -> payable 12,500, still to deliver 15, due
invoice 2027-01-08 + 10 entered days = 2027-01-18.

Printing any of the five screens must show those totals and must
not print the empty entry/import/correction forms; the screen
itself keeps every form so correct/cancel/restore stay reachable.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFivePrintTest(unittest.TestCase):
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

    def test_five_printed_screens_carry_totals_not_forms(self) -> None:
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
                "reference": ["MAT-PRN"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["30"],
                "installed_qty": ["6"],
                "unit_value": ["250"],
                "contract_pct": ["80"],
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
                "resources": ["labor|crew|10|8|5\nequipment|crane|2|8|2"],
            },
        )
        for ref, kind, blocked in (("RFI-PRN", "rfi", "B"), ("SUB-PRN", "submittal", "C")):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-PRN")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-PRN"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["200000"],
                "commitments_subcontract": ["30000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["5000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-PRN"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["10"],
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
            {"reference": ["DN-PRN"], "delivered_on": ["2027-01-07"], f"qty_{line_id}": ["25"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-PRN"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{line_id}": ["25"],
                f"price_{line_id}": ["500"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": (["4,800.00"], ["New material", "Import"]),
            f"/contracts/{cid}/site-diary": ([">80<", ">75<", ">16<", ">14<"], ["New diary day", "Import CSV"]),
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": (
                ["RFI-PRN", "Blocked BOQ items now: <strong class='num'>B</strong>"],
                ["New submittal", "Import register CSV"],
            ),
            f"/contracts/{cid}/cash-flow-forecasts": (
                ["260,000.00", "40,000.00", "50,000.00", "250,000.00"],
                ["New forecast"],
            ),
            f"/contracts/{cid}/purchase-orders": (
                ["20,000.00", "12,500.00", "2027-01-18"],
                ["New purchase order"],
            ),
        }
        for path, (totals, entry_cards) in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)
                # Screen keeps its forms: correct/cancel/restore and
                # entry stay reachable without touching the database.
                self.assertIn("<form", html)
                # Print stylesheet hides every form, so correction and
                # cancel/restore controls never reach paper.
                self.assertRegex(html, r"@media print\{.*?form\{display:none\}")
                # Entry/import cards are marked noprint whole, so their
                # headings do not print as empty boxes either.
                for heading in entry_cards:
                    self.assertRegex(
                        html,
                        r"class='card noprint'><h2>[^<]*" + re.escape(heading),
                        f"entry card {heading!r} not noprint on {path}",
                    )


if __name__ == "__main__":
    unittest.main()

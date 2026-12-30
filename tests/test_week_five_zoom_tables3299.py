"""Agreed five in one week, tables at 200% browser zoom.

Hand calculation first (Decimal): materials delivered 55, installed
25, unit 320, contract 80% -> on site 30, claim cum 30x320x80% =
7,680.00. Diary labor 12x8 idle 8 = 96/88, equipment 3x8 idle 4 =
24/20. RFI blocks B; the submittal is approved and blocks nothing.
Cost actual 110,000 + to complete 170,000 = 280,000 forecast,
margin 20,000, commitments 50,000, headroom 250,000. Purchase
50x600 = 30,000; 30 received and invoiced at 600 -> payable 18,000,
due invoice 2027-03-01 + 14 entered days = 2027-03-15.

At 200% zoom the effective CSS width on a desktop is roughly
700-900px. Each screen must carry those totals and forms, and the
shared CSS must keep tables honest there: money figures never
split mid-number, wide tables scroll sideways at zoom widths (not
only under 640px) with a minimum width so columns do not crush,
the header row stays visible scrolling a long register, cells
align to the top of wrapped rows, and print undoes the
scroll/sticky/min-width so no column is clipped on paper.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFiveZoomTablesTest(unittest.TestCase):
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

    def test_five_screens_zoomed_tables(self) -> None:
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
                "reference": ["MAT-ZOOM"],
                "name": ["cable"],
                "boq_code": ["B"],
                "unit": ["m"],
                "delivered_qty": ["55"],
                "installed_qty": ["25"],
                "unit_value": ["320"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-01-20"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-20"],
                "weather": ["clear"],
                "stopped_hours": ["1"],
                "work_done": ["cabling"],
                "resources": ["labor|crew|12|8|8\nequipment|winch|3|8|4"],
            },
        )
        for ref, kind, blocked in (("RFI-ZOOM", "rfi", "B"), ("SUB-ZOOM", "submittal", "C")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-01-18"],
                    "due_date": ["2027-01-25"],
                    "revision": [""],
                    "description": ["cable route"],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-ZOOM")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-20"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-ZOOM"],
                "as_of_date": ["2027-01-21"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["110000"],
                "cost_to_complete": ["170000"],
                "commitments_subcontract": ["25000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["10000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-ZOOM"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-21"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["cable"], "unit": ["m"], "qty_ordered": ["50"], "unit_price": ["600"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-ZOOM"], "delivered_on": ["2027-01-30"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-ZOOM"],
                "invoiced_on": ["2027-03-01"],
                f"qty_{line_id}": ["30"],
                f"price_{line_id}": ["600"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["7,680.00"],
            f"/contracts/{cid}/site-diary": [">96<", ">88<", ">24<", ">20<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-22": [
                "RFI-ZOOM",
                "Blocked BOQ items now: <strong class='num'>B</strong>",
            ],
            f"/contracts/{cid}/cash-flow-forecasts": ["280,000.00", "20,000.00", "50,000.00", "250,000.00"],
            f"/contracts/{cid}/purchase-orders": ["30,000.00", "18,000.00", "2027-03-15"],
        }
        for path, totals in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)
                self.assertIn("<form", html)
                css = re.search(r"<style>(.*?)</style>", html, re.S)
                self.assertIsNotNone(css, "no shared CSS")
                assert css is not None
                style = css.group(1)
                # Money figures never split mid-number at zoom.
                self.assertRegex(
                    style,
                    r"\.num\{[^}]*white-space:nowrap",
                    "number cells can split mid-figure",
                )
                # Wide tables scroll at zoom widths, not only <=640px.
                self.assertRegex(
                    style,
                    r"@media \(max-width:(7[0-9][0-9]|8[0-9][0-9]|9[0-9][0-9])px\)"
                    r"\{[^}]*table\{[^}]*overflow-x:auto",
                    "no table scroll at zoom width",
                )
                # Columns keep a readable minimum inside the scroll.
                self.assertRegex(
                    style,
                    r"table\{[^}]*min-width:[0-9]+rem",
                    "table columns crush inside scroll region",
                )
                # Header row stays while scrolling a long register.
                self.assertRegex(style, r"th\{[^}]*position:sticky", "header row not sticky")
                # Wrapped rows: numbers align with their label line.
                self.assertRegex(
                    style,
                    r"th,td\{[^}]*vertical-align:top",
                    "cells not top-aligned",
                )
                # Print lays the table out: no scroll clip on paper.
                self.assertRegex(
                    style,
                    r"(?s)@media print\{.*?table\{[^}]*overflow:visible",
                    "print does not undo table scroll",
                )


if __name__ == "__main__":
    unittest.main()

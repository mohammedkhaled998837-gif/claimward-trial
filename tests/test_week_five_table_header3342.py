"""Agreed five in one week: printed table headers repeat per page.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
80, installed 30, unit 250, contract 75% -> on site 50, claim cum
50x250x75% = 9,375.00. Diary labor 10x8 idle 6 = 80/74, equipment
2x8 idle 2 = 16/14. RFI blocks B; the submittal is approved and
blocks nothing. Cost actual 60,000 + to complete 190,000 = 250,000
forecast, margin 50,000, commitments 30,000, remaining 300,000,
headroom 270,000. Purchase 40x500 = 20,000; 25 received and invoiced
at 500 -> payable 12,500, due 2027-01-09 + 10 entered days =
2027-01-19.

The contractor prints a long register (forecast months, purchase
lines, diary resources) for the consultant and it runs over two
pages. Browsers repeat only a <thead> header group on each printed
page; a header row served as a plain first body row prints on page
one only, so page two is figures with no named column. Every table
whose first row is all header cells must serve that row inside
<thead>, and the print CSS must name the header group. A label/value
table (header cell beside a value cell, as on the cost screen) is
not a column header and must stay as it is, and user-entered text
that merely looks like table markup stays escaped, never converted.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFiveTableHeaderTest(unittest.TestCase):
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

    def test_five_screens_repeat_table_headers_in_print(self) -> None:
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
                "reference": ["MAT-HDR"],
                "name": ["<table><tr><th>fake</th></tr></table>"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["80"],
                "installed_qty": ["30"],
                "unit_value": ["250"],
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
                "resources": ["labor|crew|10|8|6\nequipment|crane|2|8|2"],
            },
        )
        for ref, kind, blocked in (("RFI-HDR", "rfi", "B"), ("SUB-HDR", "submittal", "C")):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-HDR")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-HDR"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["190000"],
                "commitments_subcontract": ["10000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["5000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/cash-flow-forecasts",
            {
                "reference": ["FC-HDR"],
                "forecast_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "lines": ["2027-02 = 100000\n2027-03 = 150000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-HDR"],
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
            {"reference": ["DN-HDR"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["25"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-HDR"],
                "invoiced_on": ["2027-01-09"],
                f"qty_{line_id}": ["25"],
                f"price_{line_id}": ["500"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["9,375.00"],
            f"/contracts/{cid}/site-diary": [">80<", ">74<", ">16<", ">14<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": ["RFI-HDR"],
            f"/contracts/{cid}/cash-flow-forecasts": [
                "250,000.00",
                "50,000.00",
                "30,000.00",
                "270,000.00",
            ],
            f"/contracts/{cid}/purchase-orders": ["20,000.00", "12,500.00", "2027-01-19"],
        }
        for path, totals in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)

                # Print CSS names the repeating header group.
                printed = re.search(r"@media print\{(.*?)\n@page", html, re.S)
                self.assertIsNotNone(printed, "no @media print block served")
                assert printed is not None
                self.assertIn(
                    "thead{display:table-header-group}",
                    printed.group(1).replace(" ", ""),
                    "print CSS does not repeat the table header group",
                )

                # Every table whose first row is all header cells
                # serves that row inside <thead>...</thead>, so the
                # browser repeats it on each printed page.
                header_tables = 0
                for table in re.finditer(r"<table>(.*?)</table>", html, re.S):
                    inner = table.group(1)
                    first_row = re.search(r"<tr>(.*?)</tr>", inner, re.S)
                    if first_row is None:
                        continue
                    cells = first_row.group(1)
                    if "<th" in cells and "<td" not in cells:
                        header_tables += 1
                        self.assertTrue(
                            inner.startswith("<thead><tr>"),
                            f"header row not in <thead>: {inner[:120]!r}",
                        )
                        self.assertIn(
                            "</tr></thead>",
                            inner,
                            "header row not closed with </thead>",
                        )
                self.assertGreaterEqual(header_tables, 1, "screen served no column-header table")

        # The cost label/value table is not a column header: its
        # first row pairs a label with a value and stays unconverted.
        cost = self.get(f"/contracts/{cid}/cash-flow-forecasts")
        self.assertIn("<tr><th scope='row'>Revised contract value", cost)
        self.assertNotIn("<thead><tr><th scope='col'>Revised contract value", cost)

        # User-entered text that looks like table markup is data:
        # escaped on the materials screen, never a real header.
        materials = self.get(f"/contracts/{cid}/materials")
        self.assertIn("&lt;table&gt;&lt;tr&gt;&lt;th&gt;fake", materials)
        self.assertNotIn("<th>fake</th>", materials)


if __name__ == "__main__":
    unittest.main()

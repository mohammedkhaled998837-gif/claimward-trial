"""Agreed five in one week: table header cells name their scope.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
90, installed 40, unit 200, contract 80% -> on site 50, claim cum
50x200x80% = 8,000.00. Diary labor 12x8 idle 10 = 96/86, equipment
3x8 idle 4 = 24/20. RFI blocks B; the submittal is approved and
blocks nothing. Cost actual 65,000 + to complete 175,000 = 240,000
forecast, margin 60,000, commitments 25,000, remaining 300,000,
headroom 275,000. Purchase 50x400 = 20,000; 30 received and invoiced
at 400 -> payable 12,000, due 2027-01-10 + 15 entered days =
2027-01-25.

No header cell anywhere carries scope, so a screen reader cannot
tell a column header in the repeated header row from a row label
beside a value: a figure in a wide register is announced without
the column or row it belongs to. Every header cell inside <thead>
must carry scope='col', every header cell opening a row outside
it scope='row',
and user-entered text that merely looks like table markup stays
escaped, never converted.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFiveThScopeTest(unittest.TestCase):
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

    def test_five_screens_name_header_scope(self) -> None:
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
                "reference": ["MAT-SCP"],
                "name": ["<table><tr><th>fake</th></tr></table>"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["90"],
                "installed_qty": ["40"],
                "unit_value": ["200"],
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
                "resources": ["labor|crew|12|8|10\nequipment|crane|3|8|4"],
            },
        )
        for ref, kind, blocked in (("RFI-SCP", "rfi", "B"), ("SUB-SCP", "submittal", "C")):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-SCP")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-SCP"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["65000"],
                "cost_to_complete": ["175000"],
                "commitments_subcontract": ["8000"],
                "commitments_purchase": ["12000"],
                "commitments_other": ["5000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/cash-flow-forecasts",
            {
                "reference": ["FC-SCP"],
                "forecast_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "lines": ["2027-02 = 100000\n2027-03 = 140000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-SCP"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["15"],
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
            {"reference": ["DN-SCP"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-SCP"],
                "invoiced_on": ["2027-01-10"],
                f"qty_{line_id}": ["30"],
                f"price_{line_id}": ["400"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["8,000.00"],
            f"/contracts/{cid}/site-diary": [">96<", ">86<", ">24<", ">20<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": ["RFI-SCP"],
            f"/contracts/{cid}/cash-flow-forecasts": [
                "240,000.00",
                "60,000.00",
                "25,000.00",
                "275,000.00",
            ],
            f"/contracts/{cid}/purchase-orders": ["20,000.00", "12,000.00", "2027-01-25"],
        }
        for path, totals in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)

                # Column headers live in <thead> and name scope col;
                # row labels outside it name scope row; no header
                # cell is left bare.
                col_headers = 0
                for thead in re.finditer(r"<thead>(.*?)</thead>", html, re.S):
                    for cell in re.finditer(r"<th(\s[^>]*)?>", thead.group(1)):
                        col_headers += 1
                        self.assertIn(
                            "scope='col'",
                            cell.group(0),
                            f"column header without scope: {cell.group(0)!r}",
                        )
                self.assertGreaterEqual(col_headers, 1, "screen served no column headers")
                outside = re.sub(r"<thead>.*?</thead>", "", html, flags=re.S)
                for cell in re.finditer(r"<th(?:\s[^>]*)?>", outside):
                    self.assertIn(
                        "scope='row'",
                        cell.group(0),
                        f"header cell outside thead without row scope: {cell.group(0)!r}",
                    )

        # The cost label/value labels are row headers, not columns.
        cost = self.get(f"/contracts/{cid}/cash-flow-forecasts")
        self.assertIn("<tr><th scope='row'>Revised contract value", cost)
        self.assertNotIn("<thead><tr><th scope='col'>Revised contract value", cost)

        # User-entered text that looks like table markup is data:
        # escaped on the materials screen, never a real header.
        materials = self.get(f"/contracts/{cid}/materials")
        self.assertIn("&lt;table&gt;&lt;tr&gt;&lt;th&gt;fake", materials)
        self.assertNotIn("<th scope='col'>fake</th>", materials)
        self.assertNotIn("<th>fake</th>", materials)


if __name__ == "__main__":
    unittest.main()

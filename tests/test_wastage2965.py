"""Material wastage reconciliation: theoretical vs actual usage with
the allowance percent and unit price the user writes; nothing is
invented by the program.

Hand calculation (sheet 2965): W-1 cement A theoretical 1000 kg,
actual 1080, allowance 5%, price 4 -> allowed 1050, excess 30,
excess value 120, variance +80 = +8.00%, over allowance. W-2 steel
B 500/510, allowance 3%, price 60 -> allowed 515, excess 0, within.
W-3 sand A 200/190, allowance 5%, price 2 -> variance -10 = -5.00%,
excess 0. Totals standing 3, over 1 (W-1), excess value 120.
Correcting W-1 actual to 1040 -> excess 0, over 0.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WastageTest(unittest.TestCase):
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

    def add(self, ref: str, **over: str) -> None:
        form = {
            "reference": [ref],
            "material": ["cement"],
            "boq_code": ["A"],
            "unit": ["kg"],
            "period_from": ["2027-01-01"],
            "period_to": ["2027-01-31"],
            "theoretical_qty": ["1000"],
            "actual_qty": ["1080"],
            "allowance_pct": ["5"],
            "unit_price": ["4"],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/wastage", form)

    def row(self, ref: str) -> dict[str, Any]:
        return next(r for r in self.store.list_wastage(self.cid) if r["reference"] == ref)

    def test_wastage_hand_calc(self) -> None:
        self.add("W-1")
        self.add(
            "W-2",
            material="steel",
            boq_code="B",
            theoretical_qty="500",
            actual_qty="510",
            allowance_pct="3",
            unit_price="60",
        )
        self.add("W-3", material="sand", theoretical_qty="200", actual_qty="190", unit_price="2")
        w1 = self.row("W-1")
        self.assertEqual(w1["allowed_qty"], D("1050"))
        self.assertEqual(w1["excess_qty"], D("30"))
        self.assertEqual(w1["excess_value"], D("120"))
        self.assertEqual(w1["variance_qty"], D("80"))
        self.assertEqual(w1["variance_pct"], D("8.00"))
        self.assertEqual(w1["verdict"], "over")
        self.assertEqual(self.row("W-2")["excess_qty"], D("0"))
        self.assertEqual(self.row("W-2")["verdict"], "within")
        self.assertEqual(self.row("W-3")["variance_pct"], D("-5.00"))
        totals = self.store.wastage_totals(self.cid)
        self.assertEqual((totals["standing"], totals["over"]), (3, 1))
        self.assertEqual(totals["over_refs"], ["W-1"])
        self.assertEqual(totals["excess_value"], D("120"))
        self.assertEqual(totals["by_item"]["A"], {"standing": 2, "over": 1})
        # Screen and CSV carry the same numbers.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/wastage", {})
        self.assertEqual(status, 200)
        self.assertIn("W-1", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/wastage.csv", {})
        self.assertEqual(status, 200)
        lines = payload.decode("utf-8-sig").strip().splitlines()
        self.assertEqual(len(lines), 4)
        self.assertIn("W-1", lines[1])
        self.assertIn("120", lines[1])
        # Correct actual with a reason: excess disappears.
        self.ok(f"/wastage/{w1['id']}/correct", {"actual_qty": ["1040"], "reason": ["recount"]})
        self.assertEqual(self.row("W-1")["excess_qty"], D("0"))
        self.assertEqual(self.store.wastage_totals(self.cid)["over"], 0)
        # Cancel and restore.
        w2 = self.row("W-2")
        self.ok(f"/wastage/{w2['id']}/cancel", {"reason": ["wrong period"]})
        self.assertEqual(self.store.wastage_totals(self.cid)["standing"], 2)
        self.ok(f"/wastage/{w2['id']}/restore", {"reason": ["period confirmed"]})
        self.assertEqual(self.store.wastage_totals(self.cid)["standing"], 3)

    def test_tiny_theoretical_huge_actual_page_reads(self) -> None:
        # A tiny theoretical quantity against a huge actual one makes a
        # variance percent with more digits than the default Decimal
        # context; the record must still read back, not crash the page.
        self.add(
            "W-TINY",
            theoretical_qty="0.000000000000001",
            actual_qty="999999999999999",
        )
        row = self.row("W-TINY")
        self.assertEqual(row["verdict"], "over")
        self.assertGreater(row["variance_pct"], Decimal("100000000000000000000"))
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/wastage", {}, None)
        self.assertEqual(status, 200, payload.decode()[:200])

    def test_refusals_store_nothing(self) -> None:
        self.add("W-1")
        cases = [
            ({"reference": "W-9", "allowance_pct": ""}, "allowance_pct"),
            ({"reference": "w-1"}, "W-1"),
            ({"reference": "W-9", "boq_code": "ZZ"}, "ZZ"),
            ({"reference": "W-9", "theoretical_qty": "0"}, "theoretical_qty"),
            ({"reference": "W-9", "actual_qty": "-1"}, "actual_qty"),
            ({"reference": "W-9", "period_to": "2026-12-31"}, "period_to"),
            ({"reference": "W-9", "unit_price": ""}, "unit_price"),
        ]
        for over, needle in cases:
            form = {
                "reference": ["W-9"],
                "material": ["cement"],
                "boq_code": ["A"],
                "unit": ["kg"],
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-31"],
                "theoretical_qty": ["1000"],
                "actual_qty": ["1080"],
                "allowance_pct": ["5"],
                "unit_price": ["4"],
            }
            form.update({k: [v] for k, v in over.items()})
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/wastage", form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_wastage(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

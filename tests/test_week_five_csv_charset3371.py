"""Agreed five in one week: CSV charset the consultant can open.

Hand calculation first (Decimal): BOQ 300,000. Materials 50
delivered, 20 installed, unit 200, contract 60% -> on site 30,
claim cum 30x200x60% = 3,600.00. Diary labor 15x8 idle 10 =
120/110, equipment 4x8 idle 6 = 32/26. RFI blocks B; the
submittal is approved and blocks nothing. Cost actual 80,000 +
to complete 170,000 = 250,000 forecast, margin 50,000,
commitments 20,000+15,000+5,000 = 40,000, headroom 260,000.
Purchase 60x350 = 21,000; 35 received and invoiced at 350 ->
payable 12,250, due invoice 2027-01-08 + 10 entered days =
2027-01-18.

The contractor exports the five screens' CSV files for the
consultant, who opens them in Excel on Windows. Arabic entered
on every screen must arrive readable: each file starts with
the UTF-8 byte order mark Excel needs to tell UTF-8 from the
local code page, and the header says charset=utf-8. Without
the mark Excel mangles every Arabic name in the file, so all
five exports must carry it the same way.
"""

import unittest
from typing import Any

from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

SPEC: dict[str, Any] = {
    "delivered": "50",
    "installed": "20",
    "unit_value": "200",
    "contract_pct": "60",
    "resources": "labor|crew|15|8|10\nequipment|crane|4|8|6",
    "blocked": "B",
    "actual": "80000",
    "to_complete": "170000",
    "commit_sub": "20000",
    "commit_po": "15000",
    "commit_other": "5000",
    "po_qty": "60",
    "po_price": "350",
    "po_received": "35",
}

BOM = b"\xef\xbb\xbf"


class WeekFiveCsvCharsetTest(WeekFivePdfNameTest):
    def export(self, path: str) -> str:
        status, content_type, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode("utf-8-sig"))
        self.assertEqual(content_type, "text/csv; charset=utf-8", path)
        # Excel on Windows needs the mark to read the Arabic as
        # UTF-8; without it every Arabic name is mangled.
        self.assertTrue(payload.startswith(BOM), f"{path}: no UTF-8 BOM")
        return payload.decode("utf-8-sig")

    def test_five_csv_exports_carry_utf8_bom_and_arabic(self) -> None:
        cid = self.contract_week("عقد المحطة", "CHR", SPEC)
        totals = {
            "materials": ["3,600.00"],
            "site-diary": [">120<", ">110<", ">32<", ">26<"],
            "temporary-works?as_of=2027-01-07": [
                "RFI-CHR",
                "Blocked BOQ items now: <strong class='num'>B</strong>",
            ],
            "cash-flow-forecasts": ["250,000.00", "50,000.00", "260,000.00"],
            "purchase-orders": ["21,000.00", "12,250.00", "2027-01-18"],
        }
        for slug, needles in totals.items():
            html = self.get(f"/contracts/{cid}/{slug}")
            for needle in needles:
                self.assertIn(needle, html)

        # Arabic entered through the screen on each of the five,
        # after the totals above were checked.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-CHR-AR"],
                "name": ["حديد تسليح"],
                "boq_code": ["B"],
                "unit": ["طن"],
                "delivered_qty": ["2"],
                "installed_qty": ["0"],
                "unit_value": ["1000"],
                "contract_pct": ["50"],
                "recorded_on": ["2027-01-06"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-06"],
                "weather": ["مشمس"],
                "stopped_hours": ["0"],
                "work_done": ["صب خرسانة"],
                "resources": ["labor|نجارين|5|8|0"],
            },
        )
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-CHR-AR"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-06"],
                "due_date": ["2027-01-09"],
                "revision": [""],
                "description": ["عمق الكمرة"],
                "third_party": ["not_required"],
                "blocked_items": ["C"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-CHR-AR"],
                "supplier": ["شركة النور"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["10"],
            },
        )
        arabic_po = next(r for r in self.store.list_purchase_orders(cid) if r["reference"] == "PO-CHR-AR")
        self.ok(
            f"/purchase-orders/{arabic_po['id']}/lines",
            {
                "description": ["أسمنت"],
                "unit": ["طن"],
                "qty_ordered": ["10"],
                "unit_price": ["100"],
            },
        )
        first_po = next(r for r in self.store.list_purchase_orders(cid) if r["reference"] == "PO-CHR")

        exports = {
            "materials": (f"/contracts/{cid}/materials.csv", ["حديد تسليح", "3600"]),
            "site-diary": (f"/contracts/{cid}/site-diary.csv", ["مشمس", "صب خرسانة", "نجارين"]),
            "temporary-works": (
                f"/contracts/{cid}/temporary-works.csv",
                ["عمق الكمرة", "RFI-CHR"],
            ),
            "cost-position": (
                f"/contracts/{cid}/cost-position.csv",
                ["جنيه مصري EGP", "250000"],
            ),
            "purchase-match": (
                f"/purchase-orders/{arabic_po['id']}/match.csv",
                ["شركة النور", "أسمنت", "1000"],
            ),
        }
        for stem, (path, needles) in exports.items():
            with self.subTest(export=stem):
                body = self.export(path)
                for needle in needles:
                    self.assertIn(needle, body)
        # The week's own purchase order exports the same way,
        # with its hand-calculated payable.
        body = self.export(f"/purchase-orders/{first_po['id']}/match.csv")
        self.assertIn("12250", body)


if __name__ == "__main__":
    unittest.main()

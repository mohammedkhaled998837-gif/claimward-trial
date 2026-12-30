"""Agreed five in one week: Excel trailing empty column.

Hand calculation first (Decimal): same week as windows4_3484.
Materials on site 30x200x60% = 3,600.00, then +10 at 100 and
50% -> 4,100.00. Diary labor 120/110, equipment 32/26, then a
new day 5x8 -> labor gross 160. RFI blocks B, then a new RFI
blocks C beside B. Cost forecast 250,000, margin 50,000,
headroom 260,000. Purchase 60x350 = 21,000, payable 12,250 due
2027-01-18, then a 10x100 line -> PO total 22,000.00.

Excel on Windows saves a trailing empty column when cells
beyond the data are formatted, so every line ends with one
more delimiter. Trailing empty header cells are spreadsheet
padding (the BOQ importer already reads them so); the four
imports of the five must read the same file instead of
refusing it on the header. A value sitting in that unnamed
column is not padding: it is refused by name, 0 imported,
never dropped silently.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_charset2_3422 import BOM, DIARY_BOM, LINES_BOM, MAT_BOM, RFI_BOM
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest
from tests.test_week_five_windows2_3441 import multipart

D = Decimal


def trailing(data: bytes) -> bytes:
    """The same rows with Excel's trailing empty column."""
    text = data[len(BOM) :].decode()
    return BOM + "".join(line + ",\n" for line in text.splitlines()).encode()


def stray(data: bytes) -> bytes:
    """Trailing empty header, but a value in the unnamed column."""
    text = data[len(BOM) :].decode()
    lines = text.splitlines()
    lines[0] += ","
    lines[1] += ",STRAY3514"
    return BOM + ("\n".join(lines) + "\n").encode()


class WeekFiveWindows5Test(WeekFivePdfNameTest):
    def test_excel_trailing_empty_column_imports_on_all_five(self) -> None:
        cid = self.contract_week("عقد المحطة", "WIN5", SPEC)
        totals = {
            "materials": ["3,600.00"],
            "site-diary": [">120<", ">110<", ">32<", ">26<"],
            "temporary-works?as_of=2027-01-07": ["Blocked BOQ items now: <strong class='num'>B</strong>"],
            "cash-flow-forecasts": ["250,000.00", "50,000.00", "260,000.00"],
            "purchase-orders": ["21,000.00", "12,250.00", "2027-01-18"],
        }
        for slug, needles in totals.items():
            html = self.get(f"/contracts/{cid}/{slug}")
            for needle in needles:
                self.assertIn(needle, html)

        po = self.store.list_purchase_orders(cid)[0]
        imports = [
            (f"/contracts/{cid}/materials/import", "materials_file", MAT_BOM),
            (f"/contracts/{cid}/site-diary/import", "diary_file", DIARY_BOM),
            (f"/contracts/{cid}/temporary-works/import", "register_file", RFI_BOM),
            (f"/purchase-orders/{po['id']}/import-lines", "lines_file", LINES_BOM),
        ]

        # A value in the unnamed trailing column is refused by
        # name on all four, and nothing moves.
        for path, field, data in imports:
            with self.subTest(stray=path):
                status, _, payload, _ = self.post(
                    path,
                    {"encoding": ["utf-8"]},
                    files=multipart(field, "excel.csv", stray(data)),
                )
                body = payload.decode()
                self.assertIn(status, (200, 400), body)
                self.assertIn("STRAY3514", body)
                self.assertIn("no header", body)
                self.assertIn("0 imported", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("120"))
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B"])
        self.assertIn("21,000.00", self.get(f"/contracts/{cid}/purchase-orders"))

        # The trailing empty column itself is padding: all four
        # import and totals move to the hand calculation.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files=multipart("materials_file", "mat.csv", trailing(MAT_BOM)),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files=multipart("diary_file", "diary.csv", trailing(DIARY_BOM)),
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))

        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files=multipart("register_file", "rfi.csv", trailing(RFI_BOM)),
        )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])

        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files=multipart("lines_file", "lines.csv", trailing(LINES_BOM)),
        )
        self.assertIn("22,000.00", self.get(f"/contracts/{cid}/purchase-orders"))


if __name__ == "__main__":
    unittest.main()

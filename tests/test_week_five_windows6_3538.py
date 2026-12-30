"""Agreed five in one week: Excel formatted empty rows.

Hand calculation first (Decimal): same week as windows5_3514.
Materials on site 30x200x60% = 3,600.00, then +10 at 100 and
50% -> 4,100.00. Diary labor 120/110, equipment 32/26, then a
new day 5x8 -> labor gross 160. RFI blocks B, then a new RFI
blocks C beside B. Cost forecast 250,000, margin 50,000,
headroom 260,000. Purchase 60x350 = 21,000, payable 12,250 due
2027-01-18, then a 10x100 line -> PO total 22,000.00.

Excel on Windows saves formatted-but-empty rows below the data
as lines of delimiters only. The materials and purchase-line
imports already read an all-empty row as spreadsheet padding;
the diary and register imports must read the same file instead
of refusing it on the padding row. A row with one value and
the rest empty is a broken record, not padding: refused by its
true line, 0 imported, never filled in by the program.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_charset2_3422 import BOM, DIARY_BOM, LINES_BOM, MAT_BOM, RFI_BOM
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest
from tests.test_week_five_windows2_3441 import multipart

D = Decimal


def padded(data: bytes) -> bytes:
    """The same rows followed by two formatted empty rows."""
    text = data[len(BOM) :].decode()
    blank = "," * text.splitlines()[0].count(",")
    return BOM + (text + blank + "\n" + blank + "\n").encode()


def partial(data: bytes, first: str) -> bytes:
    """Header, a padding row (line 2), then a broken row (line 3)."""
    text = data[len(BOM) :].decode()
    header = text.splitlines()[0]
    blank = "," * header.count(",")
    broken = first + "," * header.count(",")
    return BOM + (header + "\n" + blank + "\n" + broken + "\n").encode()


class WeekFiveWindows6Test(WeekFivePdfNameTest):
    def test_excel_formatted_empty_rows_import_on_all_five(self) -> None:
        cid = self.contract_week("عقد المحطة", "WIN6", SPEC)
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

        # A partly-filled row after a padding row is refused by
        # its true line on diary and register; nothing moves.
        for path, field, data, first in [
            (f"/contracts/{cid}/site-diary/import", "diary_file", DIARY_BOM, "2027-01-08"),
            (f"/contracts/{cid}/temporary-works/import", "register_file", RFI_BOM, "RFI-PART3538"),
        ]:
            with self.subTest(partial=path):
                status, _, payload, _ = self.post(
                    path,
                    {"encoding": ["utf-8"]},
                    files=multipart(field, "excel.csv", partial(data, first)),
                )
                body = payload.decode()
                self.assertIn(status, (200, 400), body)
                self.assertIn("line 3", body)
                self.assertNotIn("line 2:", body)
                self.assertIn("0 imported", body)
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("120"))
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B"])

        # Formatted empty rows are padding: all four import and
        # totals move to the hand calculation.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files=multipart("materials_file", "mat.csv", padded(MAT_BOM)),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files=multipart("diary_file", "diary.csv", padded(DIARY_BOM)),
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))

        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files=multipart("register_file", "rfi.csv", padded(RFI_BOM)),
        )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])

        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files=multipart("lines_file", "lines.csv", padded(LINES_BOM)),
        )
        self.assertIn("22,000.00", self.get(f"/contracts/{cid}/purchase-orders"))


if __name__ == "__main__":
    unittest.main()

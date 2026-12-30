"""Agreed five in one week: Excel-on-Windows CSV artifacts.

Hand calculation first (Decimal): same week as charset2_3422.
Materials on site 30x200x60% = 3,600.00, then +10 delivered at
100 and 50% -> 4,100.00. Diary labor 120/110, equipment 32/26,
then a new day 5x8 -> labor gross 160. RFI blocks B, then a new
RFI blocks C beside B. Cost forecast 250,000, margin 50,000,
headroom 260,000. Purchase 60x350 = 21,000, payable 12,250 due
2027-01-18, then a 10x100 line -> PO total 22,000.00.

Excel on Windows writes a ``sep=;`` directive as the first line
when its list separator is not a comma, ends lines CRLF, and its
"CSV (Macintosh)" save ends lines with CR only. The imports must
read the file as Excel wrote it; a directive naming a separator
the file does not use is refused by name, 0 imported.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_charset2_3422 import BOM, DIARY_BOM, LINES_BOM, MAT_BOM, RFI_BOM
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest
from tests.test_week_five_windows2_3441 import multipart

D = Decimal


def excel_windows(data: bytes) -> bytes:
    """The same rows as Excel on Windows saves them: BOM, a sep=;
    directive, semicolon delimiter, CRLF line endings."""
    text = data[len(BOM) :].decode()
    body = text.replace(",", ";").replace("\n", "\r\n")
    return BOM + ("sep=;\r\n" + body).encode()


def cr_only(data: bytes) -> bytes:
    text = data[len(BOM) :].decode()
    return BOM + text.replace("\n", "\r").encode()


class WeekFiveWindows3Test(WeekFivePdfNameTest):
    def test_excel_sep_directive_and_cr_endings_import(self) -> None:
        cid = self.contract_week("عقد المحطة", "WIN3", SPEC)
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

        # A directive naming a separator the file does not use is
        # refused by name and nothing moves.
        lying = BOM + b"sep=;\r\n" + MAT_BOM[len(BOM) :].replace(b"\n", b"\r\n")
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files=multipart("materials_file", "mat.csv", lying),
        )
        body = payload.decode()
        self.assertIn(status, (200, 400), body)
        self.assertIn("sep=;", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))

        # The four imports read Excel's own writing.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files=multipart("materials_file", "mat.csv", excel_windows(MAT_BOM)),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files=multipart("diary_file", "diary.csv", excel_windows(DIARY_BOM)),
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))

        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files=multipart("register_file", "rfi.csv", excel_windows(RFI_BOM)),
        )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])

        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files=multipart("lines_file", "lines.csv", excel_windows(LINES_BOM)),
        )
        self.assertIn("22,000.00", self.get(f"/contracts/{cid}/purchase-orders"))

    def test_cr_only_endings_import_not_500(self) -> None:
        cid = self.contract_week("عقد المحطة", "WIN3CR", SPEC)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files=multipart("materials_file", "mat.csv", cr_only(MAT_BOM)),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))


if __name__ == "__main__":
    unittest.main()

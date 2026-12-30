"""Agreed five in one week: Excel-on-Windows dates DD/MM/YYYY.

Hand calculation first (Decimal): same week as windows3_3462.
Materials on site 30x200x60% = 3,600.00, then +10 delivered at
100 and 50% -> 4,100.00. Diary labor 120/110, equipment 32/26,
then a new day 5x8 -> labor gross 160. RFI blocks B, then a new
RFI blocks C beside B. Cost forecast 250,000, margin 50,000,
headroom 260,000. Purchase 60x350 = 21,000, payable 12,250 due
2027-01-18, then a 10x100 line -> PO total 22,000.00.

Excel on Windows (Arabic locale) writes dates DD/MM/YYYY. The
README rule accepts exactly YYYY-MM-DD or DD/MM/YYYY, and the
materials and register imports already read both; the site-diary
import must read the same Excel date instead of refusing it.
The same day written DD/MM/YYYY twice is the same date twice,
and an impossible date is refused by name with 0 imported.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_charset2_3422 import BOM, DIARY_BOM, LINES_BOM, MAT_BOM, RFI_BOM
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest
from tests.test_week_five_windows2_3441 import multipart

D = Decimal


def excel_dates(data: bytes) -> bytes:
    """The same rows with dates as Excel on Windows writes them."""
    text = data[len(BOM) :].decode()
    for iso, excel in (
        ("2027-01-06", "06/01/2027"),
        ("2027-01-07", "07/01/2027"),
        ("2027-01-09", "09/01/2027"),
    ):
        text = text.replace(iso, excel)
    return BOM + text.encode()


class WeekFiveWindows4Test(WeekFivePdfNameTest):
    def test_excel_windows_dates_import_on_all_five(self) -> None:
        cid = self.contract_week("عقد المحطة", "WIN4", SPEC)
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

        # An impossible Excel date is refused by name, 0 imported,
        # and the diary totals do not move.
        impossible = excel_dates(DIARY_BOM).replace(b"07/01/2027", b"32/01/2027")
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files=multipart("diary_file", "diary.csv", impossible),
        )
        body = payload.decode()
        self.assertIn(status, (200, 400), body)
        self.assertIn("32/01/2027", body)
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("120"))

        # The four imports read Excel's DD/MM/YYYY dates.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files=multipart("materials_file", "mat.csv", excel_dates(MAT_BOM)),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files=multipart("diary_file", "diary.csv", excel_dates(DIARY_BOM)),
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))

        # The same day again, still written DD/MM/YYYY, is the same
        # date twice: refused, and labor does not double.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files=multipart("diary_file", "diary.csv", excel_dates(DIARY_BOM)),
        )
        body = payload.decode()
        self.assertIn(status, (200, 400), body)
        self.assertIn("2027-01-07", body)
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))

        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files=multipart("register_file", "rfi.csv", excel_dates(RFI_BOM)),
        )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])

        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files=multipart("lines_file", "lines.csv", LINES_BOM),
        )
        self.assertIn("22,000.00", self.get(f"/contracts/{cid}/purchase-orders"))


if __name__ == "__main__":
    unittest.main()

"""Agreed five in one week: a row wider than its header.

Hand calculation first (Decimal): same week as charset2_3422.
Materials on site 30x200x60% = 3,600.00, then +10 delivered at
100 and 50% -> 4,100.00. Diary labor 120/110, equipment 32/26,
then a new day 5x8 -> labor gross 160. RFI blocks B, then a new
RFI blocks C beside B. Cost forecast 250,000, margin 50,000,
headroom 260,000. Purchase 60x350 = 21,000, payable 12,250 due
2027-01-18, then a 10x100 line -> PO total 22,000.00.

A data row carrying one field more than the header is a shifted
or extra Excel column: the extra value must never be silently
dropped. Every import of the five refuses it by name with the
line number, 0 imported, totals unmoved; the same file without
the extra field imports.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_charset2_3422 import DIARY_BOM, LINES_BOM, MAT_BOM, RFI_BOM
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal


def wider(data: bytes) -> bytes:
    """The same file with one extra trailing field on the data row."""
    assert data.endswith(b"\n")
    return data[:-1] + b",EXTRA3498\n"


class WeekFiveSplit2Test(WeekFivePdfNameTest):
    def test_row_wider_than_header_refused_by_name_then_clean_imports(self) -> None:
        cid = self.contract_week("عقد المحطة", "SPL2", SPEC)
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
        for path, field, data in imports:
            with self.subTest(wider_row=path):
                status, _, payload, _ = self.post(
                    path,
                    {"encoding": ["utf-8"]},
                    files={field: ("wide.csv", wider(data))},
                )
                body = payload.decode()
                self.assertIn(status, (200, 400), body)
                self.assertIn("0 imported", body)
                self.assertIn("more fields", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("120"))
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B"])
        self.assertIn("21,000.00", self.get(f"/contracts/{cid}/purchase-orders"))

        # Same files without the extra field: all import, by hand.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files={"materials_file": ("mat.csv", MAT_BOM)},
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files={"diary_file": ("diary.csv", DIARY_BOM)},
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))

        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("rfi.csv", RFI_BOM)},
        )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])

        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files={"lines_file": ("lines.csv", LINES_BOM)},
        )
        self.assertIn("22,000.00", self.get(f"/contracts/{cid}/purchase-orders"))


if __name__ == "__main__":
    unittest.main()

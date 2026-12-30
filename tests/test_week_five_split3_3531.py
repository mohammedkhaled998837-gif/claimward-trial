"""Agreed five in one week: import errors name the physical line.

Hand calculation first (Decimal): same week as charset2_3422.
Materials on site 30x200x60% = 3,600.00, then +10 delivered at
100 and 50% -> 4,100.00. Diary labor 120/110, equipment 32/26,
then a new day 5x8 -> labor gross 160. RFI blocks B, then a new
RFI blocks C beside B. Cost forecast 250,000, margin 50,000,
headroom 260,000. Purchase 60x350 = 21,000, payable 12,250 due
2027-01-18, then a 10x100 line -> PO total 22,000.00.

An Excel text cell with Alt+Enter spans two physical lines, so
the record after it sits on physical line 4 of the file the
engineer opens. Counting records instead calls that record
line 3 and sends the engineer to the wrong row. Every import
of the five must name line 4 for the bad record, import 0 and
leave the totals standing; the clean files then import.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_charset2_3422 import DIARY_BOM, LINES_BOM, MAT_BOM, RFI_BOM
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal

MAT_MULTILINE = (
    "reference,name,boq_code,unit,delivered_qty,installed_qty,"
    "unit_value,contract_pct,recorded_on\n"
    'MAT-ML,"أسمنت\nأبيض",C,طن,10,0,100,50,2027-01-06\n'
    "MAT-BAD,حديد,C,طن,XX,0,100,50,2027-01-06\n"
).encode()
DIARY_MULTILINE = (
    "diary_date,weather,stopped_hours,work_done,resource_kind,"
    "resource_name,count,hours_each,idle_hours\n"
    '2027-01-07,مشمس,0,"صب\nخرسانة",labor,نجارين,5,8,0\n'
    "2027-01-08,مشمس,0,صب,labor,نجارين,XX,8,0\n"
).encode()
RFI_MULTILINE = (
    "reference,kind,submitted_date,due_date,revision,description,"
    "third_party,blocked_items\n"
    'RFI-ML,rfi,2027-01-06,2027-01-09,,"عمق\nالكمرة",not_required,C\n'
    "RFI-BAD,bogus,2027-01-06,2027-01-09,,وصف,not_required,C\n"
).encode()
LINES_MULTILINE = 'description,unit,qty_ordered,unit_price\n"حديد\nتسليح",طن,10,100\nرمل,م3,XX,50\n'.encode()


class WeekFiveSplit3Test(WeekFivePdfNameTest):
    def test_error_names_physical_line_after_multiline_cell(self) -> None:
        cid = self.contract_week("عقد المحطة", "SPL3", SPEC)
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
            (f"/contracts/{cid}/materials/import", "materials_file", MAT_MULTILINE),
            (f"/contracts/{cid}/site-diary/import", "diary_file", DIARY_MULTILINE),
            (f"/contracts/{cid}/temporary-works/import", "register_file", RFI_MULTILINE),
            (f"/purchase-orders/{po['id']}/import-lines", "lines_file", LINES_MULTILINE),
        ]
        for path, field, data in imports:
            with self.subTest(multiline=path):
                status, _, payload, _ = self.post(
                    path,
                    {"encoding": ["utf-8"]},
                    files={field: ("multi.csv", data)},
                )
                body = payload.decode()
                self.assertIn(status, (200, 400), body)
                self.assertIn("0 imported", body)
                # The bad record is on physical line 4: the good
                # record's quoted text cell spans lines 2-3.
                self.assertIn("line 4:", body)
                self.assertNotIn("line 3:", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("120"))
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B"])
        self.assertIn("21,000.00", self.get(f"/contracts/{cid}/purchase-orders"))

        # The clean files import, by hand.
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

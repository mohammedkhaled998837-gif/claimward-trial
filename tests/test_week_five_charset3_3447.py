"""Agreed five in one week: Excel UTF-16 file refused by name.

Hand calculation first (Decimal): BOQ 300,000. Materials 50
delivered, 20 installed, unit 200, contract 60% -> on site 30,
claim cum 30x200x60% = 3,600.00. Diary labor 15x8 idle 10 =
120/110, equipment 4x8 idle 6 = 32/26. RFI blocks B. Cost
actual 80,000 + to complete 170,000 = 250,000 forecast, margin
50,000, headroom 260,000. Purchase 60x350 = 21,000; 35
received and invoiced at 350 -> payable 12,250, due
2027-01-08 + 10 entered days = 2027-01-18.

Excel "Unicode Text" saves UTF-16 with a byte order mark. That
mark is a signature: the file is UTF-16, neither UTF-8 nor
Windows-1256. Choosing windows-1256 must not decode it into
NUL-garbled text behind a confusing header error, and choosing
utf-8 must not send the user to windows-1256, which fails too.
Both are refused by name (UTF-16, save as CSV UTF-8 or
Windows-1256, 0 imported) on every import of the five. The
same rows saved UTF-8 import: materials +10 delivered, 0
installed, unit 100, 50% -> +500.00, claim cum 4,100.00; diary
a new day labor 5x8 idle 0 -> labor gross 120+40 = 160; a new
RFI blocks C beside B; a purchase line 10x100 -> PO total
21,000+1,000 = 22,000.00.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal

MAT = (
    "reference,name,boq_code,unit,delivered_qty,installed_qty,"
    "unit_value,contract_pct,recorded_on\n"
    "MAT-U16,أسمنت,C,طن,10,0,100,50,2027-01-06\n"
)
DIARY = (
    "diary_date,weather,stopped_hours,work_done,resource_kind,"
    "resource_name,count,hours_each,idle_hours\n"
    "2027-01-07,مشمس,0,صب خرسانة,labor,نجارين,5,8,0\n"
)
RFI = (
    "reference,kind,submitted_date,due_date,revision,description,"
    "third_party,blocked_items\n"
    "RFI-U16,rfi,2027-01-06,2027-01-09,,عمق الكمرة,not_required,C\n"
)
LINES = "description,unit,qty_ordered,unit_price\nحديد,طن,10,100\n"


class WeekFiveCharset3Test(WeekFivePdfNameTest):
    def test_utf16_refused_by_name_then_utf8_imports(self) -> None:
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

        po = self.store.list_purchase_orders(cid)[0]
        imports = [
            (f"/contracts/{cid}/materials/import", "materials_file", MAT),
            (f"/contracts/{cid}/site-diary/import", "diary_file", DIARY),
            (f"/contracts/{cid}/temporary-works/import", "register_file", RFI),
            (f"/purchase-orders/{po['id']}/import-lines", "lines_file", LINES),
        ]
        # UTF-16 (little- and big-endian marks) is neither choice:
        # refused by name whichever encoding was picked, and
        # nothing moves.
        for path, field, text in imports:
            for data in (text.encode("utf-16"), b"\xfe\xff" + text.encode("utf-16-be")):
                for encoding in ("utf-8", "windows-1256"):
                    with self.subTest(path=path, encoding=encoding, mark=data[:2].hex()):
                        status, _, payload, _ = self.post(
                            path,
                            {"encoding": [encoding]},
                            files={field: ("excel.csv", data)},
                        )
                        body = payload.decode()
                        self.assertIn(status, (200, 400), body)
                        self.assertIn("0 imported", body)
                        self.assertIn("UTF-16", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("120"))
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B"])
        self.assertIn("21,000.00", self.get(f"/contracts/{cid}/purchase-orders"))

        # Same rows saved UTF-8: all import, totals by hand.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files={"materials_file": ("mat.csv", MAT.encode())},
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files={"diary_file": ("diary.csv", DIARY.encode())},
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))

        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("rfi.csv", RFI.encode())},
        )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])

        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files={"lines_file": ("lines.csv", LINES.encode())},
        )
        self.assertIn("22,000.00", self.get(f"/contracts/{cid}/purchase-orders"))


if __name__ == "__main__":
    unittest.main()

"""Agreed five in one week: UTF-8 file read as Windows-1256.

Hand calculation first (Decimal): BOQ 300,000. Materials 50
delivered, 20 installed, unit 200, contract 60% -> on site 30,
claim cum 30x200x60% = 3,600.00. Diary labor 15x8 idle 10 =
120/110, equipment 4x8 idle 6 = 32/26. RFI blocks B. Cost
actual 80,000 + to complete 170,000 = 250,000 forecast, margin
50,000, headroom 260,000. Purchase 60x350 = 21,000; 35
received and invoiced at 350 -> payable 12,250, due
2027-01-08 + 10 entered days = 2027-01-18.

A UTF-8 Arabic CSV without the byte order mark decodes cleanly
as Windows-1256 into mojibake, so choosing windows-1256 by
mistake used to import garbled Arabic names silently. It must
be refused by name (file is UTF-8, choose UTF-8, 0 imported)
on every import of the five. The same rows chosen utf-8
import: materials +10 delivered, 0 installed, unit 100, 50%
-> +500.00, claim cum 4,100.00; diary a new day labor 5x8
idle 0 -> labor gross 120+40 = 160; a new RFI blocks C beside
B; a purchase line 10x100 -> PO total 21,000+1,000 =
22,000.00. And a diary row genuinely saved Windows-1256,
chosen windows-1256, still imports with its Arabic intact:
labor 5x8 idle 0 -> gross 160+40 = 200.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_charset3_3447 import DIARY, LINES, MAT, RFI
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal

DIARY_1256 = (
    "diary_date,weather,stopped_hours,work_done,resource_kind,"
    "resource_name,count,hours_each,idle_hours\n"
    "2027-01-08,مشمس,0,صب خرسانة,labor,حدادين,5,8,0\n"
)


class WeekFiveCharset4Test(WeekFivePdfNameTest):
    def test_utf8_as_1256_refused_then_both_encodings_import(self) -> None:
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
        # UTF-8 bytes, windows-1256 chosen: refused by name, and
        # no mojibake row lands anywhere.
        for path, field, text in imports:
            with self.subTest(path=path):
                status, _, payload, _ = self.post(
                    path,
                    {"encoding": ["windows-1256"]},
                    files={field: ("excel.csv", text.encode())},
                )
                body = payload.decode()
                self.assertIn(status, (200, 400), body)
                self.assertIn("0 imported", body)
                self.assertIn("UTF-8", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("120"))
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B"])
        self.assertIn("21,000.00", self.get(f"/contracts/{cid}/purchase-orders"))
        self.assertNotIn("ط£", self.get(f"/contracts/{cid}/materials"))

        # Same rows chosen utf-8: all import, totals by hand.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files={"materials_file": ("mat.csv", MAT.encode())},
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))
        self.assertIn("أسمنت", self.get(f"/contracts/{cid}/materials"))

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

        # Genuine Windows-1256 chosen windows-1256 still imports,
        # Arabic intact: labor gross 160+40 = 200.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["windows-1256"]},
            files={"diary_file": ("diary1256.csv", DIARY_1256.encode("cp1256"))},
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("200"))
        self.assertIn("حدادين", self.get(f"/contracts/{cid}/site-diary"))


if __name__ == "__main__":
    unittest.main()

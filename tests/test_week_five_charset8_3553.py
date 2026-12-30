"""Agreed five in one week: a photo picked as CSV.

Hand calculation first (Decimal): BOQ 300,000. Materials 50
delivered, 20 installed, unit 200, contract 60% -> on site 30,
claim cum 30x200x60% = 3,600.00. Diary labor 15x8 idle 10 =
120/110, equipment 4x8 idle 6 = 32/26. RFI blocks B. Cost
actual 80,000 + to complete 170,000 = 250,000 forecast, margin
50,000, headroom 260,000. Purchase 60x350 = 21,000; 35
received and invoiced at 350 -> payable 12,250, due
2027-01-08 + 10 entered days = 2027-01-18.

The file the engineer actually has is often a photo of a
delivery note or diary page (JPEG from the phone, PNG from a
screenshot), picked in the CSV import by mistake. Its binary
data contains NULs, so the UTF-16 guard refused it as "looks
UTF-16" — the wrong name, sending the user to hunt an encoding
instead of typing/exporting the rows as CSV. It must be
refused by its real name on every import of the five,
whichever encoding was picked: image, not CSV text, save the
rows as CSV UTF-8 or Windows-1256, 0 imported. The same rows chosen utf-8
import: materials +10 delivered, 0 installed, unit 100, 50%
-> +500.00, claim cum 4,100.00; diary a new day labor 5x8
idle 0 -> labor gross 120+40 = 160; a new RFI blocks C beside
B; a purchase line 10x100 -> PO total 21,000+1,000 =
22,000.00.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_charset3_3447 import DIARY, LINES, MAT, RFI
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal

# A JPEG photo and a PNG screenshot as cameras/tools emit
# them: signatures plus binary segments carrying NUL bytes.
JPEG_BYTES = (
    b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01"
    b"\x00\x01\x00\x00\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05"
    b"\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00"
    b"\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xfb\xd2\x8a\x28\x03"
    b"\xff\xd9"
)
PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01"
    b"\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)


class WeekFiveCharset8Test(WeekFivePdfNameTest):
    def test_photo_refused_by_name_then_utf8_imports(self) -> None:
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
        # The photo named .csv, either encoding chosen:
        # refused by its real name, nothing lands.
        for encoding in ("utf-8", "windows-1256"):
            for path, field, _text in imports:
                for photo in (JPEG_BYTES, PNG_BYTES):
                    with self.subTest(encoding=encoding, path=path, photo=photo[:4]):
                        status, _, payload, _ = self.post(
                            path,
                            {"encoding": [encoding]},
                            files={field: ("photo.csv", photo)},
                        )
                        body = payload.decode()
                        self.assertIn(status, (200, 400), body)
                        self.assertIn("0 imported", body)
                        self.assertIn("image", body)
                        self.assertNotIn("looks UTF-16", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("120"))
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B"])
        self.assertIn("21,000.00", self.get(f"/contracts/{cid}/purchase-orders"))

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


if __name__ == "__main__":
    unittest.main()

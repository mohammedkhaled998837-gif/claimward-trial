"""Agreed five in one week: Windows upload paths.

Hand calculation first (Decimal): same week as charset2_3422.
Materials on site 30x200x60% = 3,600.00, then +10 delivered at
100 and 50% -> 4,100.00. Diary labor 120/110, equipment 32/26,
then a new day 5x8 -> labor gross 160. RFI blocks B, then a new
RFI blocks C beside B. Cost forecast 250,000, margin 50,000,
headroom 260,000. Purchase 60x350 = 21,000, payable 12,250 due
2027-01-18, then a 10x100 line -> PO total 22,000.00.

A Windows browser can send the upload filename with its full
path (C:\\Users\\...\\file.csv). The program must keep only the
file name: refusals name the file, never the user's folders, and
the imports themselves work from such names.
"""

import unittest
from decimal import Decimal

from claimward.web import parse_body
from tests.test_week_five_charset2_3422 import DIARY_BOM, LINES_BOM, MAT_BOM, RFI_BOM
from tests.test_week_five_csv_charset3371 import SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal
WIN = "C:\\Users\\site-office\\Desktop\\week\\"


def multipart(field: str, filename: str, data: bytes) -> dict[str, tuple[str, bytes]]:
    boundary = "----claimward3441"
    body = (
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
            "Content-Type: text/csv\r\n\r\n"
        ).encode()
        + data
        + f"\r\n--{boundary}--\r\n".encode()
    )
    _form, files = parse_body(f"multipart/form-data; boundary={boundary}", body)
    return files


class WeekFiveWindows2Test(WeekFivePdfNameTest):
    def test_windows_path_filename_keeps_only_the_name(self) -> None:
        cid = self.contract_week("عقد المحطة", "WIN", SPEC)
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

        # The parser itself drops every folder, backslash or slash.
        files = multipart("materials_file", WIN + "mat.csv", MAT_BOM)
        self.assertEqual(files["materials_file"][0], "mat.csv")
        files = multipart("materials_file", "C:/Users/site/mat.csv", MAT_BOM)
        self.assertEqual(files["materials_file"][0], "mat.csv")
        # A path with no file at its end is no file chosen, not an
        # upload with an empty name.
        self.assertEqual(multipart("materials_file", WIN, MAT_BOM), {})

        # A refusal names the file only, never the user's folders,
        # and nothing moves.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files=multipart("materials_file", WIN + "mat.docx", MAT_BOM),
        )
        body = payload.decode()
        self.assertIn(status, (200, 400), body)
        self.assertIn("mat.docx", body)
        self.assertNotIn("site-office", body)
        self.assertNotIn("C:", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))

        # The four imports work from Windows-path names.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files=multipart("materials_file", WIN + "mat.csv", MAT_BOM),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files=multipart("diary_file", WIN + "diary.csv", DIARY_BOM),
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))

        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files=multipart("register_file", WIN + "rfi.csv", RFI_BOM),
        )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])

        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files=multipart("lines_file", WIN + "lines.csv", LINES_BOM),
        )
        self.assertIn("22,000.00", self.get(f"/contracts/{cid}/purchase-orders"))


if __name__ == "__main__":
    unittest.main()

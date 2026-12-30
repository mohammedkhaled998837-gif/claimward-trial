"""Agreed five in one week: the BOM guard, both directions.

Hand calculation first (Decimal): BOQ 300,000. Materials 50
delivered, 20 installed, unit 200, contract 60% -> on site 30,
claim cum 30x200x60% = 3,600.00. Diary labor 15x8 idle 10 =
120/110, equipment 4x8 idle 6 = 32/26. RFI blocks B. Cost
actual 80,000 + to complete 170,000 = 250,000 forecast, margin
50,000, headroom 260,000. Purchase 60x350 = 21,000; 35
received and invoiced at 350 -> payable 12,250, due
2027-01-08 + 10 entered days = 2027-01-18.

Every export carries exactly one UTF-8 byte order mark, the
mark Excel on Windows needs. The same mark comes back: a UTF-8
CSV saved by Excel starts with it, so choosing utf-8 on import
must read it on every screen that imports by file (materials,
site diary, RFI register), Arabic included, instead of
refusing the header. Then, by hand: materials +10 delivered,
0 installed, unit 100, 50% -> +500.00, claim cum 4,100.00;
diary a new day, labor 5x8 idle 0 -> labor gross 120+40=160;
a new RFI blocks C beside B. A double BOM is not swallowed in
silence: refused, 0 imported, totals unchanged.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_csv_charset3371 import BOM, SPEC
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal

MAT_BOM = (
    BOM
    + (
        "reference,name,boq_code,unit,delivered_qty,installed_qty,"
        "unit_value,contract_pct,recorded_on\n"
        "MAT-BOM,أسمنت,C,طن,10,0,100,50,2027-01-06\n"
    ).encode()
)
DIARY_BOM = (
    BOM
    + (
        "diary_date,weather,stopped_hours,work_done,resource_kind,"
        "resource_name,count,hours_each,idle_hours\n"
        "2027-01-07,مشمس,0,صب خرسانة,labor,نجارين,5,8,0\n"
    ).encode()
)
RFI_BOM = (
    BOM
    + (
        "reference,kind,submitted_date,due_date,revision,description,"
        "third_party,blocked_items\n"
        "RFI-BOM,rfi,2027-01-06,2027-01-09,,عمق الكمرة,not_required,C\n"
    ).encode()
)


class WeekFiveBomGuardTest(WeekFivePdfNameTest):
    def test_exports_one_bom_and_excel_bom_imports_back(self) -> None:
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
        exports = [
            f"/contracts/{cid}/materials.csv",
            f"/contracts/{cid}/site-diary.csv",
            f"/contracts/{cid}/temporary-works.csv",
            f"/contracts/{cid}/cost-position.csv",
            f"/purchase-orders/{po['id']}/match.csv",
        ]
        for path in exports:
            with self.subTest(export=path):
                status, content_type, payload, _ = self.app.handle("GET", path, {}, None)
                self.assertEqual(status, 200, path)
                self.assertEqual(content_type, "text/csv; charset=utf-8", path)
                # Exactly one mark: none mangles Arabic in Excel,
                # two would corrupt the first header name.
                self.assertTrue(payload.startswith(BOM), f"{path}: no BOM")
                self.assertFalse(payload.startswith(BOM + BOM), f"{path}: double BOM")
                self.assertNotIn("\ufeff", payload.decode("utf-8-sig"), path)

        # Excel-saved UTF-8 files (BOM first) import back when the
        # user chooses utf-8, Arabic and all.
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

        # A double BOM is refused by name, nothing imported, and
        # the hand-calculated totals stand.
        for path, field, data in (
            (f"/contracts/{cid}/materials/import", "materials_file", BOM + MAT_BOM),
            (f"/contracts/{cid}/site-diary/import", "diary_file", BOM + DIARY_BOM),
            (f"/contracts/{cid}/temporary-works/import", "register_file", BOM + RFI_BOM),
        ):
            with self.subTest(double_bom=path):
                status, _, payload, _ = self.post(
                    path,
                    {"encoding": ["utf-8"]},
                    files={field: ("double.csv", data)},
                )
                self.assertIn(status, (200, 400), payload.decode())
                self.assertIn("0 imported", payload.decode())
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4100.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("160"))
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])


if __name__ == "__main__":
    unittest.main()

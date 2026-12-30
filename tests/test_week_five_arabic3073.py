"""Agreed five: Arabic labels + cp1256 semicolon imports, screen.

Hand calculation: materials claim cum 12,000;
diary labor 80/72 equipment 8/6; RFI blocks B; purchase payable
8,000; cost forecast 250,000 margin 50,000 headroom 272,000.
Materials import without an encoding choice refuses, 0 imported.
"""

import unittest
from decimal import Decimal
from typing import cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


def cp1256(text: str) -> bytes:
    return text.encode("cp1256")


class WeekFiveArabicTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return cast(
            "tuple[int, str, bytes, dict[str, str]]",
            self.app.handle("POST", path, form, files),
        )

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def ok(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def test_five_arabic_cp1256_semicolon(self) -> None:
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})

        # English labels on all five screens; the Arabic entered
        # below is user data and stays exactly as written.
        for path, label in (
            (f"/contracts/{cid}/materials", "Materials on site"),
            (f"/contracts/{cid}/site-diary", "Site diary"),
            (f"/contracts/{cid}/temporary-works", "RFI, submittals, drawing revisions &amp; temporary works"),
            (f"/contracts/{cid}/cash-flow-forecasts", "Cost to complete"),
            (f"/contracts/{cid}/purchase-orders", "Purchase orders, deliveries, supplier invoices"),
        ):
            self.assertIn(label, self.get(path), path)

        # 1. Materials cp1256 semicolon, Arabic name kept.
        mat_file = cp1256(
            "reference;name;boq_code;unit;delivered_qty;installed_qty;"
            "unit_value;contract_pct;recorded_on\n"
            "MAT-AR;حديد تسليح;B;طن;40;10;500;80;2027-01-05\n"
        )
        # No encoding choice: refused by name, nothing imported.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/materials/import",
            {},
            files={"materials_file": ("mat.csv", mat_file)},
        )
        self.assertIn(status, (200, 400), payload.decode())
        self.assertIn("encoding", payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertEqual(self.store.list_materials(cid), [])
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["windows-1256"]},
            files={"materials_file": ("mat.csv", mat_file)},
        )
        rows = self.store.list_materials(cid)
        self.assertEqual(rows[0]["name"], "حديد تسليح")
        self.assertEqual(rows[0]["unit"], "طن")
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))
        self.assertIn("حديد تسليح", self.get(f"/contracts/{cid}/materials"))

        # 2. Diary cp1256 semicolon, Arabic weather/work/resources.
        diary_file = cp1256(
            "diary_date;weather;stopped_hours;work_done;resource_kind;"
            "resource_name;count;hours_each;idle_hours\n"
            "2027-01-05;مشمس;0;صب خرسانة;labor;نجارين;10;8;8\n"
            "2027-01-05;مشمس;0;صب خرسانة;equipment;ونش;1;8;2\n"
        )
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["windows-1256"]},
            files={"diary_file": ("diary.csv", diary_file)},
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("80"), D("72")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("8"), D("6")))
        self.assertIn("صب خرسانة", self.get(f"/contracts/{cid}/site-diary"))

        # 3. RFI cp1256 semicolon, Arabic description, blocks B.
        rfi_file = cp1256(
            "reference;kind;submitted_date;due_date;revision;description;"
            "third_party;blocked_items\n"
            "RFI-AR;rfi;2027-01-04;2027-01-06;;استفسار عن منسوب التأسيس;"
            "not_required;B\n"
        )
        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["windows-1256"]},
            files={"register_file": ("rfi.csv", rfi_file)},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.assertIn("استفسار عن منسوب التأسيس", self.get(f"/contracts/{cid}/temporary-works"))

        # 5. Purchase lines cp1256 semicolon, Arabic description/unit.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-AR"],
                "supplier": ["مورد الحديد"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        lines_file = cp1256("description;unit;qty_ordered;unit_price\nحديد قطر 16;طن;10;1000\n")
        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["windows-1256"]},
            files={"lines_file": ("lines.csv", lines_file)},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-AR"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["8"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-AR"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["9"],
                f"price_{line_id}": ["1100"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("10000"))
        self.assertEqual(match["payable_total"], D("8000"))
        self.assertIn("حديد قطر 16", self.get(f"/contracts/{cid}/purchase-orders"))

        # 4. Cost to complete from screen, English label, hand calc.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-AR"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["50000"],
                "cost_to_complete": ["200000"],
                "commitments_subcontract": ["20000"],
                "commitments_purchase": ["8000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("300000"))
        self.assertEqual(cost["forecast_final_cost"], D("250000"))
        self.assertEqual(cost["margin"], D("50000"))
        self.assertEqual(cost["commitments_headroom"], D("272000"))
        self.assertIn("Cost to complete", self.get(f"/contracts/{cid}/cash-flow-forecasts"))


if __name__ == "__main__":
    unittest.main()

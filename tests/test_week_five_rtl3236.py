"""Agreed five in Arabic RTL screens, mixed with Latin codes/dates.

Hand calculation first: materials delivered 40, installed 15, unit
600, contract 75% -> on site 25, claim cumulative 11,250. Diary
labor 12x8 idle 10 = 96/86, equipment 2x8 idle 4 = 16/12, stopped
1.5. RFI standing 1, awaiting 1, blocked B only. Cost actual
60,000 + to complete 190,000 = forecast 250,000, margin 50,000,
commitments 40,000, remaining 300,000, headroom 260,000. Purchase
20x1,000 = 20,000, delivered 16, invoiced 18 at 1,100 -> invoiced
19,800, payable 16,000, not payable 3,800, due 2027-01-24.

Every five screen is one Arabic RTL document, keeps the entered
Arabic exactly, and shows its headline figure inside an
LTR-isolated numeric element so surrounding Arabic cannot reorder
it (a negative figure above all).
"""

import re
import unittest
from decimal import Decimal
from typing import cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveRtlTest(unittest.TestCase):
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

    def ok(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> str:
        status, ctype, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("charset=utf-8", ctype)
        return payload.decode()

    def assert_rtl(self, html: str, path: str) -> None:
        # English program text in an LTR document; Arabic user data
        # in the week below stays Arabic and must render as entered.
        self.assertTrue(
            html.startswith("<!DOCTYPE html><html lang='en' dir='ltr'>"),
            f"{path} is not one English LTR document",
        )
        self.assertEqual(html.count("<html lang='en' dir='ltr'>"), 1, path)
        self.assertIn("unicode-bidi:isolate", html, f"{path} numeric CSS not isolated")

    def assert_num(self, html: str, figure: str, path: str) -> None:
        pattern = r"class='(?:[^']*\s)?num(?:\s[^']*)?'[^>]*>(?:<strong>)?" + re.escape(figure)
        self.assertRegex(html, pattern, f"{path} figure {figure} not in an isolated numeric element")

    def test_five_arabic_rtl_week(self) -> None:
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

        # 1. Materials, Arabic name/unit, Latin reference and code.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-RTL-1"],
                "name": ["حديد تسليح قطر 16"],
                "boq_code": ["B"],
                "unit": ["طن"],
                "delivered_qty": ["40"],
                "installed_qty": ["15"],
                "unit_value": ["600"],
                "contract_pct": ["75"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("11250.00"))

        # 2. Diary, Arabic weather/work/resources.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["مشمس"],
                "stopped_hours": ["1.5"],
                "work_done": ["صب خرسانة الأساسات"],
                "resources": ["labor|نجارين|12|8|10\nequipment|ونش برجي|2|8|4"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("86")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))

        # 3. RFI, Arabic description, blocks B.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-RTL-1"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-20"],
                "revision": [""],
                "description": ["استفسار عن منسوب التأسيس"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # 4. Cost to complete.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-RTL-1"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["190000"],
                "commitments_subcontract": ["25000"],
                "commitments_purchase": ["12000"],
                "commitments_other": ["3000"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("250000"))
        self.assertEqual(cost["margin"], D("50000"))
        self.assertEqual(cost["commitments_headroom"], D("260000"))

        # 5. Purchase order, Arabic supplier/line/unit.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-RTL-1"],
                "supplier": ["مورد الحديد"],
                "ordered_on": ["2027-01-03"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["حديد قطر 16"],
                "unit": ["طن"],
                "qty_ordered": ["20"],
                "unit_price": ["1000"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-RTL-1"], "delivered_on": ["2027-01-06"], f"qty_{line_id}": ["16"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-RTL-1"],
                "invoiced_on": ["2027-01-10"],
                f"qty_{line_id}": ["18"],
                f"price_{line_id}": ["1100"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("16000"))
        self.assertEqual(match["not_payable_total"], D("3800"))
        self.assertEqual(match["invoices"][0]["due_on"], "2027-01-24")

        # All five screens: English labels, entered Arabic kept
        # as user data, headline figure inside an isolated
        # numeric element.
        screens = (
            (f"/contracts/{cid}/materials", "Materials on site", "حديد تسليح قطر 16", "11,250.00"),
            (f"/contracts/{cid}/site-diary", "Site diary", "صب خرسانة الأساسات", "96"),
            (
                f"/contracts/{cid}/temporary-works",
                "RFI, submittals, drawing revisions &amp; temporary works",
                "استفسار عن منسوب التأسيس",
                "1",
            ),
            (f"/contracts/{cid}/cash-flow-forecasts", "Cost to complete", "جنيه مصري EGP", "250,000.00"),
            (
                f"/contracts/{cid}/purchase-orders",
                "Purchase orders, deliveries, supplier invoices",
                "حديد قطر 16",
                "16,000.00",
            ),
        )
        for path, label, entered, figure in screens:
            html = self.get(path)
            self.assert_rtl(html, path)
            self.assertIn(label, html, path)
            self.assertIn(entered, html, path)
            self.assert_num(html, figure, path)

        # The purchase headline figures and the materials in-claim
        # figure sit in Arabic paragraphs, not tables: they need
        # the same isolation as table figures.
        purchase = self.get(f"/contracts/{cid}/purchase-orders")
        for figure in ("20,000.00", "19,800.00", "16,000.00", "3,800.00"):
            self.assert_num(purchase, figure, "purchase headline")
        materials = self.get(f"/contracts/{cid}/materials")
        self.assert_num(materials, "11,250.00", "materials headline")


if __name__ == "__main__":
    unittest.main()

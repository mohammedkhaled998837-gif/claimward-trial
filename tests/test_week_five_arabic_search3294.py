"""Agreed five in one week, found by Arabic search as typed.

Hand calculation first (Decimal): BOQ 300,000. Each register holds
one Arabic needle plus one filler that must not match the search.
Materials needle 60 delivered / 0 installed x 250 x 80% = 12,000 in
claim; filler 10/10 on site 0. Diary needle labor 12x8 idle 16 =
96 gross / 80 productive, equipment 2x8 idle 4 = 16/12, stopped 2;
filler labor 1x8 idle 0, so totals labor 104/88. RFI needle blocks
B and awaits; filler approved: standing 2, awaiting 1, blocked B.
Cost needle actual 60,000 + to complete 210,000 = 270,000 forecast,
margin 30,000, commitments 60,000, remaining 300,000 (no claim yet),
headroom 240,000. Purchase needle 80 x 250 = 20,000, delivered 60,
invoiced 70 at 260 -> payable 15,000, due 2027-01-06 + 14 days =
2027-01-20.

Search is typed the phone-keyboard way: ة as ه, ى as ي, إ as ا,
diacritics and tatweel dropped, Arabic-Indic digits for Latin.
Totals must stay the whole register's while only the needle shows,
and the screen must say how many of how many are showing.
"""

import unittest
from decimal import Decimal
from typing import Any, cast
from urllib.parse import quote

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveArabicSearchTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self, path: str, form: dict[str, list[str]] | None = None, files: Any = None
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return cast(
            "tuple[int, str, bytes, dict[str, str]]",
            self.app.handle("POST", path, form, files),
        )

    def ok(self, path: str, form: dict[str, list[str]] | None = None) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def search(self, path: str, q: str) -> str:
        return self.get(f"{path}?q={quote(q)}")

    def test_arabic_search_finds_needle_on_all_five(self) -> None:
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

        # 1. Materials: needle + filler.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-١"],
                "name": ["إسمنت مقاوم للكبريتات"],
                "boq_code": ["B"],
                "unit": ["طن"],
                "delivered_qty": ["60"],
                "installed_qty": ["0"],
                "unit_value": ["250"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-2"],
                "name": ["رمل نظيف"],
                "boq_code": ["B"],
                "unit": ["متر"],
                "delivered_qty": ["10"],
                "installed_qty": ["10"],
                "unit_value": ["100"],
                "contract_pct": ["50"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))
        screen = self.search(f"/contracts/{cid}/materials", "اسمنت للكبريتات")
        self.assertIn("إسمنت مقاوم للكبريتات", screen)
        self.assertNotIn("رمل نظيف", screen)
        self.assertIn("12,000.00", screen)
        self.assertIn("1", screen.split("Showing")[1][:80] if "Showing" in screen else "")
        # Arabic-Indic digit in the reference found by Latin digit.
        screen = self.search(f"/contracts/{cid}/materials", "MAT-1")
        self.assertIn("إسمنت مقاوم للكبريتات", screen)
        self.assertNotIn("رمل نظيف", screen)

        # 2. Diary: needle + filler day.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["مشمس"],
                "stopped_hours": ["2"],
                "work_done": ["صبّة الأساسات"],
                "resources": ["labor|نجارين|12|8|16\nequipment|ونش|2|8|4"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-06"],
                "weather": ["غائم"],
                "stopped_hours": ["0"],
                "work_done": ["أعمال حفر"],
                "resources": ["labor|عمال|1|8|0"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("104"), D("88")))
        screen = self.search(f"/contracts/{cid}/site-diary", "صبه الاساسات")
        self.assertIn("صبّة الأساسات", screen)
        self.assertNotIn("أعمال حفر", screen)
        self.assertIn("104", screen)

        # 3. RFI register: needle awaiting blocks B, filler approved.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-١"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["اعتماد حديد التسليح"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["SUB-2"],
                "kind": ["submittal"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["عينة دهانات"],
                "third_party": ["not_required"],
                "blocked_items": ["C"],
            },
        )
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-2")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        screen = self.search(f"/contracts/{cid}/temporary-works", "حَديد التســليح")
        self.assertIn("اعتماد حديد التسليح", screen)
        self.assertNotIn("عينة دهانات", screen)

        # 4. Cost position: older filler, needle is current.
        for ref, as_of, actual in (
            ("موقف قديم", "2027-01-02", "1000"),
            ("موقف التكلفة النهائية", "2027-01-06", "60000"),
        ):
            self.ok(
                f"/contracts/{cid}/cost-positions",
                {
                    "reference": [ref],
                    "as_of_date": [as_of],
                    "currency": ["جنيه مصري EGP"],
                    "actual_cost": [actual],
                    "cost_to_complete": ["210000"],
                    "commitments_subcontract": ["45000"],
                    "commitments_purchase": ["15000"],
                    "commitments_other": ["0"],
                },
            )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["commitments_headroom"], D("240000"))
        screen = self.search(f"/contracts/{cid}/cash-flow-forecasts", "التكلفه النهائيه")
        self.assertIn("موقف التكلفة النهائية", screen)
        self.assertNotIn("موقف قديم", screen)
        self.assertIn("270,000", screen)

        # 5. Purchase: needle supplier + filler order.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-١"],
                "supplier": ["شركة النيل للمواد"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["رمل مغسول"], "unit": ["متر"], "qty_ordered": ["80"], "unit_price": ["250"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-1"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-1"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["260"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-2"],
                "supplier": ["مورد آخر"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["30"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["payable_total"], D("15000"))
        screen = self.search(f"/contracts/{cid}/purchase-orders", "شركه النيل")
        self.assertIn("شركة النيل للمواد", screen)
        self.assertIn("15,000", screen)
        self.assertNotIn("مورد آخر", screen)
        # Line description is searchable too.
        screen = self.search(f"/contracts/{cid}/purchase-orders", "رمل مغسول")
        self.assertIn("شركة النيل للمواد", screen)
        self.assertNotIn("مورد آخر", screen)

        # No match: named, totals still whole-register, clear link.
        screen = self.search(f"/contracts/{cid}/materials", "خشب")
        self.assertNotIn("إسمنت مقاوم للكبريتات", screen)
        self.assertIn("12,000.00", screen)
        self.assertIn(f"href='/contracts/{cid}/materials'", screen)
        # Unfiltered screens still show everything.
        screen = self.get(f"/contracts/{cid}/materials")
        self.assertIn("رمل نظيف", screen)
        self.assertIn("إسمنت مقاوم للكبريتات", screen)

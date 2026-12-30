"""Agreed five in one week: search counts reconcile with totals.

Hand calculation first (Decimal): each register holds a needle, a
filler and one cancelled record whose amounts would move the totals
if counted, and all three match the search word أسبوع (typed
اسبوع). Materials needle 60/0 x 250 x 80% = 12,000 in claim,
cancelled 100/0 x 1,000 x 100% would add 100,000: standing 2,
claim_cum 12,000. Diary needle labor 96/80, filler 8/8, cancelled
labor 80 gross: totals 104/88 over 2 days. RFI needle awaiting
blocks B, filler approved, cancelled awaiting blocks C: standing
2, awaiting 1, blocked B only. Cost needle 60,000 + 210,000 =
270,000 forecast, margin 30,000, headroom 240,000; cancelled
newest actual 999,999 must not become current. Purchase needle
payable 15,000 due 2027-01-20; cancelled order invoiced 10 x 1,000
pays 0. So every search shows 3 of 3 with 1 cancelled, while the
totals count the 2 standing — the count line must say so, or
"3 of 3" next to a totals record count of 2 does not reconcile.

A query of only diacritics/tatweel folds to no letters: it must
show 0 of 3 and say why, never the whole register silently.
"""

import unittest
from decimal import Decimal
from typing import Any, cast
from urllib.parse import quote

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveSearchCountsTest(unittest.TestCase):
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

    def assert_counts(self, screen: str) -> None:
        # 3 shown of 3 in the register, 1 of them cancelled, and the
        # totals count standing records only — said on the screen.
        self.assertIn("Showing 3 of 3", screen)
        self.assertIn("1 of the 3 are cancelled", screen)
        self.assertIn("standing records only", screen)

    def test_search_counts_reconcile_on_all_five(self) -> None:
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

        # 1. Materials: needle + filler + cancelled.
        for ref, name, delivered, installed, value, pct in (
            ("MAT-1", "أسبوع إسمنت مقاوم", "60", "0", "250", "80"),
            ("MAT-2", "أسبوع رمل نظيف", "10", "10", "100", "50"),
            ("MAT-3", "أسبوع حديد ملغي", "100", "0", "1000", "100"),
        ):
            self.ok(
                f"/contracts/{cid}/materials",
                {
                    "reference": [ref],
                    "name": [name],
                    "boq_code": ["B"],
                    "unit": ["طن"],
                    "delivered_qty": [delivered],
                    "installed_qty": [installed],
                    "unit_value": [value],
                    "contract_pct": [pct],
                    "recorded_on": ["2027-01-05"],
                },
            )
        mat = next(r for r in self.store.list_materials(cid) if r["reference"] == "MAT-3")
        self.ok(f"/materials/{mat['id']}/cancel", {"reason": ["دخل بالغلط"]})
        totals = self.store.materials_totals(cid)
        self.assertEqual((totals["standing"], totals["claim_cum"]), (2, D("12000.00")))
        screen = self.search(f"/contracts/{cid}/materials", "اسبوع")
        self.assert_counts(screen)
        self.assertIn("12,000.00", screen)
        self.assertIn("أسبوع حديد ملغي", screen)
        # Diacritics/tatweel only: no letters to match, 0 of 3 named.
        screen = self.search(f"/contracts/{cid}/materials", "ًـ")
        self.assertIn("Showing 0 of 3", screen)
        self.assertIn("no letters", screen)
        self.assertNotIn("أسبوع إسمنت مقاوم", screen)
        self.assertIn("12,000.00", screen)
        # Blank query still shows everything, no count line.
        screen = self.get(f"/contracts/{cid}/materials?q=%20%20")
        self.assertIn("أسبوع رمل نظيف", screen)
        self.assertNotIn("Showing", screen)

        # 2. Diary: needle + filler + cancelled day.
        for day, work, resources in (
            ("2027-01-05", "أسبوع صبة الأساسات", "labor|نجارين|12|8|16\nequipment|ونش|2|8|4"),
            ("2027-01-06", "أسبوع أعمال حفر", "labor|عمال|1|8|0"),
            ("2027-01-07", "أسبوع يوم ملغي", "labor|عمال|10|8|0"),
        ):
            self.ok(
                f"/contracts/{cid}/site-diary",
                {
                    "diary_date": [day],
                    "weather": ["مشمس"],
                    "stopped_hours": ["2" if day.endswith("05") else "0"],
                    "work_done": [work],
                    "resources": [resources],
                },
            )
        diary = next(r for r in self.store.list_site_diary(cid) if r["diary_date"] == "2027-01-07")
        self.ok(f"/site-diary/{diary['id']}/cancel", {"reason": ["يوم مكرر"]})
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(
            (totals["days"], totals["labor_gross"], totals["labor_productive"]),
            (2, D("104"), D("88")),
        )
        screen = self.search(f"/contracts/{cid}/site-diary", "اسبوع")
        self.assert_counts(screen)
        self.assertIn("104", screen)

        # 3. RFI register: needle awaiting, filler approved, cancelled.
        for ref, kind, desc, blocked in (
            ("RFI-1", "rfi", "أسبوع اعتماد حديد التسليح", "B"),
            ("SUB-2", "submittal", "أسبوع عينة دهانات", "C"),
            ("RFI-3", "rfi", "أسبوع استفسار ملغي", "C"),
        ):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-01-04"],
                    "due_date": ["2027-01-06"],
                    "revision": [""],
                    "description": [desc],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        rows = {r["reference"]: r for r in self.store.list_temporary_works(cid)}
        self.ok(
            f"/temporary-works/{rows['SUB-2']['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.ok(f"/temporary-works/{rows['RFI-3']['id']}/cancel", {"reason": ["اتسحب"]})
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        screen = self.search(f"/contracts/{cid}/temporary-works", "اسبوع")
        self.assert_counts(screen)

        # 4. Cost position: old filler, needle current, cancelled newest.
        for ref, as_of, actual in (
            ("أسبوع موقف قديم", "2027-01-02", "1000"),
            ("أسبوع موقف التكلفة النهائية", "2027-01-06", "60000"),
            ("أسبوع موقف ملغي", "2027-01-07", "999999"),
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
        cost_row = next(r for r in self.store.list_cost_positions(cid) if r["reference"] == "أسبوع موقف ملغي")
        self.ok(f"/cost-positions/{cost_row['id']}/cancel", {"reason": ["أرقام غلط"]})
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["commitments_headroom"], D("240000"))
        screen = self.search(f"/contracts/{cid}/cash-flow-forecasts", "اسبوع")
        self.assert_counts(screen)
        self.assertIn("270,000", screen)

        # 5. Purchase: needle, filler, cancelled invoiced order.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-1"],
                "supplier": ["أسبوع شركة النيل للمواد"],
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
                "supplier": ["أسبوع مورد آخر"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["30"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-3"],
                "supplier": ["أسبوع مورد ملغي"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        cancelled_po = next(o for o in self.store.list_purchase_orders(cid) if o["reference"] == "PO-3")
        self.ok(
            f"/purchase-orders/{cancelled_po['id']}/lines",
            {"description": ["حديد"], "unit": ["طن"], "qty_ordered": ["10"], "unit_price": ["1000"]},
        )
        cancelled_line = next(o for o in self.store.list_purchase_orders(cid) if o["reference"] == "PO-3")["lines"][0][
            "id"
        ]
        self.ok(
            f"/purchase-orders/{cancelled_po['id']}/deliveries",
            {"reference": ["DN-3"], "delivered_on": ["2027-01-05"], f"qty_{cancelled_line}": ["10"]},
        )
        self.ok(
            f"/purchase-orders/{cancelled_po['id']}/invoices",
            {
                "reference": ["INV-3"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{cancelled_line}": ["10"],
                f"price_{cancelled_line}": ["1000"],
            },
        )
        self.ok(f"/purchase-orders/{cancelled_po['id']}/cancel", {"reason": ["اتلغى الاتفاق"]})
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))
        self.assertEqual(self.store.purchase_match(cancelled_po["id"])["payable_total"], D("0"))
        screen = self.search(f"/contracts/{cid}/purchase-orders", "اسبوع")
        self.assert_counts(screen)
        self.assertIn("15,000", screen)

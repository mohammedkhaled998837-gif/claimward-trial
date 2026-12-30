"""Agreed five in one week: search finds the reason in history.

Hand calculation first (Decimal): each register holds one standing
record and one cancelled record whose cancel reason carries the
unique word علامة3436, typed by the engineer and shown in the
record history on the screen. Materials standing 40/10 x 300 x 50%
= 4,500 in claim; cancelled 90/0 x 1,000 x 100% would add 90,000.
Diary standing labor 10x8=80 gross, 8 idle, 72 productive;
cancelled day 10x8=80 more. RFI standing awaiting blocks B;
cancelled awaiting blocks C, so blocked is B only. Cost standing
actual 50,000 + to-complete 200,000 = 250,000 forecast on a
300,000 contract, margin 50,000, commitments 40,000, headroom
260,000; cancelled newest actual 888,888 must not become current.
Purchase standing payable min(80, 60, 70) x 250 = 15,000 due
2027-01-20 (invoiced 2027-01-06 + 14 days); cancelled order
invoiced 10 x 1,000 pays 0.

Searching علامة3436 must show exactly the cancelled record on
each of the five screens (Showing 1 of 2) while totals still
count the standing record only. The reason is visible in the
history, so a search that cannot find it is a defect.
"""

import unittest
from decimal import Decimal
from typing import Any, cast
from urllib.parse import quote

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
MARK = "علامة3436"


class WeekFiveSearchHistoryTest(unittest.TestCase):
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

    def assert_reason_found(self, path: str, cancelled: str, standing: str) -> None:
        screen = self.get(f"{path}?q={quote(MARK)}")
        self.assertIn("Showing 1 of 2", screen)
        self.assertIn(cancelled, screen)
        self.assertNotIn(standing, screen)

    def test_search_finds_cancel_reason_on_all_five(self) -> None:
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

        # 1. Materials.
        for ref, name, delivered, installed, value, pct in (
            ("MAT-3436A", "إسمنت واقف3436", "40", "10", "300", "50"),
            ("MAT-3436B", "حديد ملغي3436", "90", "0", "1000", "100"),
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
        mat = next(r for r in self.store.list_materials(cid) if r["reference"] == "MAT-3436B")
        self.ok(f"/materials/{mat['id']}/cancel", {"reason": [f"دخل بالغلط {MARK}"]})
        totals = self.store.materials_totals(cid)
        self.assertEqual((totals["standing"], totals["claim_cum"]), (1, D("4500.00")))
        self.assert_reason_found(f"/contracts/{cid}/materials", "حديد ملغي3436", "إسمنت واقف3436")

        # 2. Diary.
        for day, work in (("2027-01-05", "صبة واقفة3436"), ("2027-01-06", "يوم ملغي3436")):
            self.ok(
                f"/contracts/{cid}/site-diary",
                {
                    "diary_date": [day],
                    "weather": ["مشمس"],
                    "stopped_hours": ["0"],
                    "work_done": [work],
                    "resources": ["labor|نجارين|10|8|8"],
                },
            )
        diary = next(r for r in self.store.list_site_diary(cid) if r["diary_date"] == "2027-01-06")
        self.ok(f"/site-diary/{diary['id']}/cancel", {"reason": [f"يوم مكرر {MARK}"]})
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(
            (totals["days"], totals["labor_gross"], totals["labor_productive"]),
            (1, D("80"), D("72")),
        )
        self.assert_reason_found(f"/contracts/{cid}/site-diary", "يوم ملغي3436", "صبة واقفة3436")

        # 3. RFI register.
        for ref, desc, blocked in (
            ("RFI-3436A", "اعتماد واقف3436", "B"),
            ("RFI-3436B", "استفسار ملغي3436", "C"),
        ):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": ["rfi"],
                    "submitted_date": ["2027-01-04"],
                    "due_date": ["2027-01-06"],
                    "revision": [""],
                    "description": [desc],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        rows = {r["reference"]: r for r in self.store.list_temporary_works(cid)}
        self.ok(f"/temporary-works/{rows['RFI-3436B']['id']}/cancel", {"reason": [f"اتسحب {MARK}"]})
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.assert_reason_found(f"/contracts/{cid}/temporary-works", "استفسار ملغي3436", "اعتماد واقف3436")

        # 4. Cost position.
        for ref, as_of, actual in (
            ("موقف واقف3436", "2027-01-06", "50000"),
            ("موقف ملغي3436", "2027-01-07", "888888"),
        ):
            self.ok(
                f"/contracts/{cid}/cost-positions",
                {
                    "reference": [ref],
                    "as_of_date": [as_of],
                    "currency": ["جنيه مصري EGP"],
                    "actual_cost": [actual],
                    "cost_to_complete": ["200000"],
                    "commitments_subcontract": ["25000"],
                    "commitments_purchase": ["15000"],
                    "commitments_other": ["0"],
                },
            )
        cost_row = next(r for r in self.store.list_cost_positions(cid) if r["reference"] == "موقف ملغي3436")
        self.ok(f"/cost-positions/{cost_row['id']}/cancel", {"reason": [f"أرقام غلط {MARK}"]})
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("250000"))
        self.assertEqual(cost["margin"], D("50000"))
        self.assertEqual(cost["commitments_headroom"], D("260000"))
        self.assert_reason_found(f"/contracts/{cid}/cash-flow-forecasts", "موقف ملغي3436", "موقف واقف3436")

        # 5. Purchase.
        for ref, supplier in (("PO-3436A", "مورد واقف3436"), ("PO-3436B", "مورد ملغي3436")):
            self.ok(
                f"/contracts/{cid}/purchase-orders",
                {
                    "reference": [ref],
                    "supplier": [supplier],
                    "ordered_on": ["2027-01-04"],
                    "payment_terms_days": ["14"],
                },
            )
        orders = {o["reference"]: o for o in self.store.list_purchase_orders(cid)}
        for ref, qty, price, delivered, invoiced in (
            ("PO-3436A", "80", "250", "60", "70"),
            ("PO-3436B", "10", "1000", "10", "10"),
        ):
            po = orders[ref]
            self.ok(
                f"/purchase-orders/{po['id']}/lines",
                {"description": ["رمل"], "unit": ["متر"], "qty_ordered": [qty], "unit_price": [price]},
            )
            line_id = next(o for o in self.store.list_purchase_orders(cid) if o["reference"] == ref)["lines"][0]["id"]
            self.ok(
                f"/purchase-orders/{po['id']}/deliveries",
                {"reference": [f"DN-{ref}"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": [delivered]},
            )
            self.ok(
                f"/purchase-orders/{po['id']}/invoices",
                {
                    "reference": [f"INV-{ref}"],
                    "invoiced_on": ["2027-01-06"],
                    f"qty_{line_id}": [invoiced],
                    f"price_{line_id}": [price],
                },
            )
        self.ok(
            f"/purchase-orders/{orders['PO-3436B']['id']}/cancel",
            {"reason": [f"اتلغى الاتفاق {MARK}"]},
        )
        match = self.store.purchase_match(orders["PO-3436A"]["id"])
        self.assertEqual(match["payable_total"], D("15000"))
        self.assertEqual(match["invoices"][0]["due_on"], "2027-01-20")
        cancelled_match = self.store.purchase_match(orders["PO-3436B"]["id"])
        self.assertEqual(cancelled_match["payable_total"], D("0"))
        self.assert_reason_found(f"/contracts/{cid}/purchase-orders", "مورد ملغي3436", "مورد واقف3436")

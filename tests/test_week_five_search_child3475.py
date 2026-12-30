"""Agreed five in one week: search finds shown child identifiers.

Hand calculation first (Decimal): materials on site (50-20) x 400
x 60% = 7,200 in claim. Diary labor 12x8=96 gross, 16 idle, 80
productive; equipment 1x8=8 gross, 2 idle, 6 productive. RFI-A
approved frees B; RFI-B awaiting blocks C, so blocked is C only.
Cost actual 60,000 + to-complete 180,000 = 240,000 forecast on a
300,000 contract, margin 60,000, commitments 30,000, headroom
270,000. Purchase payable min(90, 70, 80) x 300 = 21,000 due
2027-03-03 (invoiced 2027-02-10 + 21 days).

The RFI decision word/date and the delivery/invoice references are
shown on their screens, so searching "approved", the decision date,
DN-3475X or INV-3475X must show exactly that one record of two,
while totals still count the whole register.
"""

import unittest
from decimal import Decimal
from typing import Any, cast
from urllib.parse import quote

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveSearchChildTest(unittest.TestCase):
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

    def assert_found(self, path: str, query: str, shown: str, hidden: str) -> None:
        screen = self.get(f"{path}?q={quote(query)}")
        self.assertIn("Showing 1 of 2", screen)
        self.assertIn(shown, screen)
        self.assertNotIn(hidden, screen)

    def test_search_finds_decision_and_child_references(self) -> None:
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
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3475"],
                "name": ["أسمنت3475"],
                "boq_code": ["B"],
                "unit": ["طن"],
                "delivered_qty": ["50"],
                "installed_qty": ["20"],
                "unit_value": ["400"],
                "contract_pct": ["60"],
                "recorded_on": ["2027-02-08"],
            },
        )
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["claim_cum"], D("7200.00"))

        # 2. Diary.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-02-08"],
                "weather": ["مشمس"],
                "stopped_hours": ["2"],
                "work_done": ["صبة3475"],
                "resources": ["labor|نجارين|12|8|16\nequipment|ونش|1|8|2"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(
            (totals["labor_gross"], totals["labor_productive"], totals["equipment_productive"]),
            (D("96"), D("80"), D("6")),
        )

        # 3. RFI register: one approved, one awaiting.
        for ref, desc, blocked in (
            ("RFI-3475A", "اعتماد3475", "B"),
            ("RFI-3475B", "انتظار3475", "C"),
        ):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": ["rfi"],
                    "submitted_date": ["2027-02-08"],
                    "due_date": ["2027-02-15"],
                    "revision": [""],
                    "description": [desc],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        rows = {r["reference"]: r for r in self.store.list_temporary_works(cid)}
        self.ok(
            f"/temporary-works/{rows['RFI-3475A']['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-02-12"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["C"])
        self.assert_found(f"/contracts/{cid}/temporary-works", "approved", "اعتماد3475", "انتظار3475")
        self.assert_found(f"/contracts/{cid}/temporary-works", "2027-02-12", "اعتماد3475", "انتظار3475")

        # 4. Cost position.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["موقف3475"],
                "as_of_date": ["2027-02-09"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["180000"],
                "commitments_subcontract": ["20000"],
                "commitments_purchase": ["10000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("240000"))
        self.assertEqual(cost["margin"], D("60000"))
        self.assertEqual(cost["commitments_headroom"], D("270000"))

        # 5. Purchase: child delivery/invoice references shown.
        for ref, supplier in (("PO-3475A", "مورد3475أ"), ("PO-3475B", "مورد3475ب")):
            self.ok(
                f"/contracts/{cid}/purchase-orders",
                {
                    "reference": [ref],
                    "supplier": [supplier],
                    "ordered_on": ["2027-02-08"],
                    "payment_terms_days": ["21"],
                },
            )
        orders = {o["reference"]: o for o in self.store.list_purchase_orders(cid)}
        po = orders["PO-3475A"]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["رمل"], "unit": ["متر"], "qty_ordered": ["90"], "unit_price": ["300"]},
        )
        line_id = next(o for o in self.store.list_purchase_orders(cid) if o["reference"] == "PO-3475A")["lines"][0][
            "id"
        ]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3475X"], "delivered_on": ["2027-02-09"], f"qty_{line_id}": ["70"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3475X"],
                "invoiced_on": ["2027-02-10"],
                f"qty_{line_id}": ["80"],
                f"price_{line_id}": ["300"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["payable_total"], D("21000"))
        self.assertEqual(match["invoices"][0]["due_on"], "2027-03-03")
        self.assert_found(f"/contracts/{cid}/purchase-orders", "INV-3475X", "مورد3475أ", "مورد3475ب")
        self.assert_found(f"/contracts/{cid}/purchase-orders", "DN-3475X", "مورد3475أ", "مورد3475ب")

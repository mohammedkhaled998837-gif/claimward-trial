"""Five customer feats in one engineer week, fresh database.

Hand calculation: BOQ A 100x1000, B 200x500, C 50x2000 (300,000).
Material MAT-X delivered 20 x 1000 at contract 75% = 15,000 on site,
recorded 2027-02-03. Claim 1 period ends 2027-01-31 and measures
C 10 = 20,000 work: February material must not enter the January
claim, so materials_current 0 and gross 20,000. Claim 2 (February,
C 10 more) then carries materials_current 15,000, gross 35,000,
cumulative gross 55,000 = work 40,000 + materials 15,000.
Diary 2027-01-05 labor 120/112/8, equipment 20/15/5.
RFI-1 due 2027-01-06 blocks A,B: overdue 1 as of 2027-01-07.
Cost after claim 1: remaining 280,000; actual 50,000 + to-complete
200,000 = 250,000 forecast, margin 50,000; commitments 50,000,
headroom 230,000.
Purchase: PO cement 100x250 terms 30d, delivered 60, invoice
80x260 = 20,800; payable 60x250 = 15,000, not payable 5,800,
due 2027-01-06 + 30d = 2027-02-05.
"""

import json
import unittest
from decimal import Decimal
from typing import Any

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class FiveFeatsWeekTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            {"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None, files: Any = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path: str, form: dict[str, Any] | None = None, files: Any = None) -> Any:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def claim(self, period_from: str, period_to: str, qty_c: str) -> dict[str, Any]:
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        headers = self.ok(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": [period_from],
                "period_to": [period_to],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                "delay_days": ["0"],
                f"current_{ids['A']}": ["0"],
                f"current_{ids['B']}": ["0"],
                f"current_{ids['C']}": [qty_c],
            },
        )
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": [period_to]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": [period_to]})
        summary: dict[str, Any] = from_jsonable(json.loads(self.store.get_claim(claim_id)["certified_snapshot_json"]))[
            "summary"
        ]
        return summary

    def test_five_feats_one_week(self) -> None:
        self.ok(
            f"/contracts/{self.cid}/materials",
            {
                "reference": ["MAT-X"],
                "name": ["Bricks"],
                "boq_code": ["C"],
                "unit": ["m2"],
                "delivered_qty": ["20"],
                "installed_qty": ["0"],
                "unit_value": ["1000"],
                "contract_pct": ["75"],
                "recorded_on": ["2027-02-03"],
            },
        )
        self.assertEqual(self.store.materials_totals(self.cid)["claim_cum"], D("15000.00"))
        self.ok(
            f"/contracts/{self.cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["brickwork"],
                "resources": [
                    "labor|carpenters|10|8|8\nlabor|steel fixers|5|8|0\nequipment|crane|1|8|2\nequipment|mixer|2|6|3"
                ],
            },
        )
        totals = self.store.site_diary_totals(self.cid)
        self.assertEqual(
            (totals["labor_gross"], totals["labor_productive"], totals["labor_idle"]),
            (D("120"), D("112"), D("8")),
        )
        self.assertEqual(
            (totals["equipment_gross"], totals["equipment_productive"], totals["equipment_idle"]),
            (D("20"), D("15"), D("5")),
        )
        self.ok(
            f"/contracts/{self.cid}/temporary-works",
            {
                "reference": ["RFI-1"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["Beam depth"],
                "third_party": ["not_required"],
                "blocked_items": ["A,B"],
            },
        )
        self.assertEqual(self.store.temporary_works_totals(self.cid, as_of="2027-01-07")["overdue"], 1)

        first = self.claim("2027-01-01", "2027-01-31", "10")
        self.assertEqual(first["materials_current"], D("0.00"))
        self.assertEqual(first["gross_current"], D("20000.00"))

        self.ok(
            f"/contracts/{self.cid}/cost-positions",
            {
                "reference": ["CP-1"],
                "as_of_date": ["2027-02-01"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["50000"],
                "cost_to_complete": ["200000"],
                "commitments_subcontract": ["30000"],
                "commitments_purchase": ["20000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(self.cid)
        self.assertEqual(cost["remaining_value"], D("280000"))
        self.assertEqual(cost["forecast_final_cost"], D("250000"))
        self.assertEqual(cost["margin"], D("50000"))
        self.assertEqual(cost["commitments_headroom"], D("230000"))

        self.ok(
            f"/contracts/{self.cid}/purchase-orders",
            {
                "reference": ["PO-1"],
                "supplier": ["Cement supplier"],
                "ordered_on": ["2027-01-02"],
                "payment_terms_days": ["30"],
            },
        )
        po = self.store.list_purchase_orders(self.cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["cement"], "unit": ["bag"], "qty_ordered": ["100"], "unit_price": ["250"]},
        )
        line_id = self.store.list_purchase_orders(self.cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-1"], "delivered_on": ["2027-01-04"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-1"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["80"],
                f"price_{line_id}": ["260"],
            },
        )
        invoice = self.store.purchase_match(po["id"])["invoices"][0]
        self.assertEqual(invoice["payable"], D("15000"))
        self.assertEqual(invoice["not_payable"], D("5800"))
        self.assertEqual(invoice["due_on"], "2027-02-05")

        second = self.claim("2027-02-01", "2027-02-28", "10")
        self.assertEqual(second["materials_current"], D("15000.00"))
        self.assertEqual(second["gross_current"], D("35000.00"))
        self.assertEqual(second["gross_cum"], D("55000.00"))

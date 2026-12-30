"""Agreed five in one week: empty first, then zero, then movement.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000; retention 5%, advance recovery 10% of gross. Empty: no
records, materials totals 0, blocked [], and the cost position is
absent (None, blank in the CSV) rather than zero, remaining 300,000.
Refused zeros, each naming the field and saving nothing: contract_pct
0, diary count 0, ordered quantity 0, delivered quantity 0 or blank.
Accepted zeros: materials 0 delivered/0 installed/0 value at the
contract 80% -> claim cum 0.00; diary labor 10x8 idle 80 -> 80/0 and
equipment 1x8 idle 8 -> 8/0; an RFI blocking nothing -> blocked [];
a cost position of entered zeros -> forecast 0, margin 300,000,
commitments 0, headroom 300,000; a purchase order on 0-day terms,
10 x 0 price, delivered and invoiced 10 at 0 -> payable 0, due on the
invoice date itself. Claim 1 measures A0/B0/C0 with materials cum 0
-> gross 0, retention 0, advance 0, net 0. The material is then
corrected to delivered 40, installed 10, unit 250, 80% -> on site 30,
claim cum 6,000; claim 2 work A20x1000 = 20,000 + 6,000 = gross
26,000, retention 1,300, advance 2,600, net 22,100; cost remaining
300,000-26,000 = 274,000 and headroom 274,000-0 = 274,000.
"""

import csv
import io
import json
import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
MEAS_ZERO = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,0,2027-01-05,axis-a,no work yet\n"
    b"1,B,0,2027-01-05,axis-b,no work yet\n"
    b"1,C,0,2027-01-05,axis-c,no work yet\n"
)
MEAS_TWO = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"2,A,20,2027-01-09,axis-a,excavation\n"
    b"2,B,0,2027-01-09,axis-b,none\n"
    b"2,C,0,2027-01-09,axis-c,none\n"
)
MAT_ZERO = {
    "reference": ["MAT-ZERO"],
    "name": ["rolls"],
    "boq_code": ["B"],
    "unit": ["roll"],
    "delivered_qty": ["0"],
    "installed_qty": ["0"],
    "unit_value": ["0"],
    "contract_pct": ["80"],
    "recorded_on": ["2027-01-05"],
}


class WeekFiveZeroTest(unittest.TestCase):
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

    def refused(self, path: str, form: dict[str, list[str]], needle: str) -> None:
        status, _, payload, _ = self.post(path, form)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(needle, payload.decode())

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return str(payload.decode("utf-8-sig"))

    def rows(self, path: str) -> list[dict[str, str]]:
        return list(csv.DictReader(io.StringIO(self.get(path))))

    def summary(self, claim_id: int) -> dict[str, Any]:
        claim = self.store.get_claim(claim_id)
        return cast(
            "dict[str, Any]",
            from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"],
        )

    def claim(self, cid: int, meas: bytes, period_from: str, period_to: str) -> int:
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": [period_from],
                "period_to": [period_to],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", meas)},
        )
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": [period_to]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": [period_to]})
        return claim_id

    def test_empty_then_zero_then_movement(self) -> None:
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

        # Empty: every screen opens, every export is header-only, and the
        # absent cost position reads as absent, never as entered zero.
        for path in (
            f"/contracts/{cid}/materials",
            f"/contracts/{cid}/site-diary",
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07",
            f"/contracts/{cid}/cash-flow-forecasts",
            f"/contracts/{cid}/purchase-orders",
        ):
            self.get(path)
        self.assertEqual(self.rows(f"/contracts/{cid}/materials.csv"), [])
        self.assertEqual(self.rows(f"/contracts/{cid}/site-diary.csv"), [])
        self.assertEqual(self.rows(f"/contracts/{cid}/temporary-works.csv"), [])
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["standing"], 0)
        self.assertEqual(totals["claim_cum"], D("0.00"))
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        self.assertEqual(self.store.list_purchase_orders(cid), [])
        cost = self.store.cost_position_summary(cid)
        self.assertIsNone(cost["current"])
        self.assertIsNone(cost["actual_cost"])
        self.assertIsNone(cost["forecast_final_cost"])
        self.assertIsNone(cost["margin"])
        self.assertIsNone(cost["commitments_total"])
        self.assertEqual(cost["remaining_value"], D("300000.00"))
        cost_csv = {r["field"]: r["amount"] for r in self.rows(f"/contracts/{cid}/cost-position.csv")}
        self.assertEqual(cost_csv["actual_cost"], "")
        self.assertEqual(D(cost_csv["remaining_value"]), D("300000.00"))

        # 1. Materials: contract_pct 0 refused by name, nothing saved;
        # the same reference then records at entered zeros, claim 0.00.
        self.refused(
            f"/contracts/{cid}/materials",
            dict(MAT_ZERO, contract_pct=["0"]),
            "contract_pct",
        )
        self.assertEqual(self.store.list_materials(cid), [])
        self.ok(f"/contracts/{cid}/materials", dict(MAT_ZERO))
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["on_site_qty"], D("0"))
        self.assertEqual(totals["claim_cum"], D("0.00"))

        # 2. Diary: count 0 refused, nothing saved; the same date then
        # records a fully idle day, productive zero on both kinds.
        diary = {
            "diary_date": ["2027-01-05"],
            "weather": ["rain"],
            "stopped_hours": ["8"],
            "work_done": ["stopped all day"],
            "resources": ["labor|crew|10|8|80\nequipment|crane|1|8|8"],
        }
        self.refused(
            f"/contracts/{cid}/site-diary",
            dict(diary, resources=["labor|crew|0|8|0"]),
            "count",
        )
        self.assertEqual(self.store.list_site_diary(cid), [])
        self.ok(f"/contracts/{cid}/site-diary", diary)
        diary_totals = self.store.site_diary_totals(cid)
        self.assertEqual(diary_totals["labor_gross"], D("80"))
        self.assertEqual(diary_totals["labor_productive"], D("0"))
        self.assertEqual(diary_totals["equipment_gross"], D("8"))
        self.assertEqual(diary_totals["equipment_productive"], D("0"))

        # 3. RFI blocking nothing: undecided past its due date, and the
        # blocked list stays empty rather than inventing an item.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-ZERO"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["general question"],
                "third_party": ["not_required"],
                "blocked_items": [""],
            },
        )
        self.assertIn("RFI-ZERO", self.get(f"/contracts/{cid}/temporary-works?as_of=2027-01-07"))
        self.assertEqual(self.store.blocked_boq_items(cid), [])

        # 4. Cost position of entered zeros: forecast 0 against the full
        # contract value, distinct from the absent position above.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-ZERO"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["0"],
                "cost_to_complete": ["0"],
                "commitments_subcontract": ["0"],
                "commitments_purchase": ["0"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("0.00"))
        self.assertEqual(cost["margin"], D("300000.00"))
        self.assertEqual(cost["commitments_total"], D("0.00"))
        self.assertEqual(cost["remaining_value"], D("300000.00"))
        self.assertEqual(cost["commitments_headroom"], D("300000.00"))

        # 5. Purchase on 0-day terms at price 0: ordered quantity 0 and
        # delivered quantity 0/blank refused by name, nothing saved;
        # delivered and invoiced 10 at 0 pays 0, due the same day.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-ZERO"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["0"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.refused(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["0"], "unit_price": ["0"]},
            "qty_ordered",
        )
        self.assertEqual(self.store.list_purchase_orders(cid)[0]["lines"], [])
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["10"], "unit_price": ["0"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        for qty in ("0", ""):
            self.refused(
                f"/purchase-orders/{po['id']}/deliveries",
                {"reference": ["DN-ZERO"], "delivered_on": ["2027-01-07"], f"qty_{line_id}": [qty]},
                "quantity",
            )
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-ZERO"], "delivered_on": ["2027-01-07"], f"qty_{line_id}": ["10"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-ZERO"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{line_id}": ["10"],
                f"price_{line_id}": ["0"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("0.00"))
        self.assertEqual(match["payable_total"], D("0.00"))
        invoice = match["invoices"][0]
        self.assertEqual(invoice["due_on"], "2027-01-08")
        self.assertEqual(invoice["payable"], D("0.00"))

        # Zero claim 1 certifies at gross 0 / net 0.
        claim1 = self.claim(cid, MEAS_ZERO, "2027-01-04", "2027-01-05")
        s1 = self.summary(claim1)
        self.assertEqual(s1["materials_current"], D("0.00"))
        self.assertEqual(s1["gross_current"], D("0.00"))
        self.assertEqual(s1["net_current"], D("0.00"))

        # The week moves: material corrected to real quantities, claim 2
        # carries work plus materials, cost remaining follows claim 2.
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(
                MAT_ZERO,
                delivered_qty=["40"],
                installed_qty=["10"],
                unit_value=["250"],
                reason=["first delivery recorded"],
            ),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        self.assertIn("6,000.00", self.get(f"/contracts/{cid}/materials"))
        claim2 = self.claim(cid, MEAS_TWO, "2027-01-06", "2027-01-09")
        s2 = self.summary(claim2)
        self.assertEqual(s2["materials_current"], D("6000.00"))
        self.assertEqual(s2["gross_current"], D("26000.00"))
        self.assertEqual(s2["gross_cum"], D("26000.00"))
        self.assertEqual(s2["net_current"], D("22100.00"))
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("274000.00"))
        self.assertEqual(cost["commitments_headroom"], D("274000.00"))
        self.assertEqual(cost["margin"], D("300000.00"))


if __name__ == "__main__":
    unittest.main()

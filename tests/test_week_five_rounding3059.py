"""Agreed five in one week under the contract's rounding choices.

Hand calculation first (Decimal), contract line_half_up_2, retention
5%, advance recovery 10% of gross; BOQ A100x1000+B200x500+C50x2000
= 300,000:
- Purchase: order 3 x 33.335 = 100.005 -> half-up 100.01; delivered
  3, invoiced 3 x 33.34 = 100.02; payable min(3,3,3) x 33.335 =
  100.01, not payable 0.01. Screen totals equal the match CSV.
- Materials: delivered 1, installed 0, unit 10.01, contract 50%:
  5.005 -> half-up 5.01 (never half-even 5.00 by accident).
- Claim 1: work A20x1000 + C10x2000 = 40,000 (B blocked by RFI),
  materials 5.01, gross 40,005.01, retention 5% = 2,000.2505 ->
  2,000.25, advance 10% = 4,000.501 -> 4,000.50, net 34,004.26.
- Diary: labor 12x8 idle 16 = 96/80; equipment 2x8 idle 4 = 16/12.
- Cost: actual 60,000.005 -> 60,000.01, to complete 210,000.02,
  forecast 270,000.03, margin 29,999.97; commitments 45,000.01 +
  100.01 = 45,100.02; remaining 300,000 - 40,005.01 = 259,994.99;
  headroom 214,894.97. Screen totals equal the cost CSV.
Other choices honoured: line_half_even_2 materials 5.005 -> 5.00;
total_half_up_0 materials -> 5 whole units, purchase 100.005 -> 100.
"""

import json
import unittest
from decimal import Decimal
from typing import cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five3049 import MEAS1

D = Decimal
MAT = {
    "reference": ["MAT-ROUND"],
    "name": ["rolls"],
    "boq_code": ["B"],
    "unit": ["roll"],
    "delivered_qty": ["1"],
    "installed_qty": ["0"],
    "unit_value": ["10.01"],
    "contract_pct": ["50"],
    "recorded_on": ["2027-01-05"],
}


class WeekFiveRoundingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self, path: str, form: dict[str, list[str]] | None = None, files: dict[str, tuple[str, bytes]] | None = None
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return cast("tuple[int, str, bytes, dict[str, str]]", self.app.handle("POST", path, form, files))

    def ok(
        self, path: str, form: dict[str, list[str]] | None = None, files: dict[str, tuple[str, bytes]] | None = None
    ) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get_text(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return cast("str", payload.decode())

    def contract(self, rounding: str) -> int:
        form = dict(CONTRACT_FORM, rounding_rule=[rounding], name=[f"عقد تقريب {rounding} — Rounding {rounding}"])
        headers = self.ok("/contracts", form)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        return cid

    def purchase(self, cid: int) -> int:
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-ROUND"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["3"], "unit_price": ["33.335"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-ROUND"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["3"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-ROUND"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["3"],
                f"price_{line_id}": ["33.34"],
            },
        )
        return int(po["id"])

    def test_five_together_half_up_odd_cents(self) -> None:
        cid = self.contract("line_half_up_2")
        # 3. RFI blocks B.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-ROUND"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["RFI-ROUND"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # 5. Purchase payable rounds by the contract rule; screen = CSV.
        po_id = self.purchase(cid)
        match = self.store.purchase_match(po_id)
        self.assertEqual(match["po_total"], D("100.01"))
        self.assertEqual(match["invoiced_total"], D("100.02"))
        self.assertEqual(match["payable_total"], D("100.01"))
        self.assertEqual(match["not_payable_total"], D("0.01"))
        screen = self.get_text(f"/contracts/{cid}/purchase-orders")
        self.assertIn("100.01", screen)
        self.assertNotIn("100.005", screen)
        csv_text = self.get_text(f"/purchase-orders/{po_id}/match.csv")
        self.assertIn("100.01", csv_text)
        self.assertNotIn("100.005", csv_text)

        # 1. Materials 5.005 -> 5.01 half-up on screen, CSV and claim.
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("5.01"))
        self.assertIn("5.01", self.get_text(f"/contracts/{cid}/materials"))
        mat_csv = self.get_text(f"/contracts/{cid}/materials.csv")
        self.assertIn(",5.01,", mat_csv)
        self.assertNotIn("5.005", mat_csv)

        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-04"],
                "period_to": ["2027-01-05"],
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
            files={"measurements_file": ("meas.csv", MEAS1)},
        )
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-01-05"]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-01-05"]})
        claim = self.store.get_claim(claim_id)
        summary = cast("dict[str, object]", from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"])
        self.assertEqual(summary["materials_current"], D("5.01"))
        self.assertEqual(summary["gross_current"], D("40005.01"))
        self.assertEqual(summary["net_current"], D("34004.26"))

        # 2. Diary totals exact.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["rain"],
                "stopped_hours": ["2"],
                "work_done": ["excavation and brickwork, concrete blocked"],
                "resources": ["labor|crew|12|8|16\nequipment|crane|2|8|4"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))

        # 4. Cost position rounds by the contract rule; screen = CSV.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-ROUND"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000.005"],
                "cost_to_complete": ["210000.02"],
                "commitments_subcontract": ["45000.01"],
                "commitments_purchase": ["100.01"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["actual_cost"], D("60000.01"))
        self.assertEqual(cost["forecast_final_cost"], D("270000.03"))
        self.assertEqual(cost["margin"], D("29999.97"))
        self.assertEqual(cost["commitments_total"], D("45100.02"))
        self.assertEqual(cost["remaining_value"], D("259994.99"))
        self.assertEqual(cost["commitments_headroom"], D("214894.97"))
        cost_csv = self.get_text(f"/contracts/{cid}/cost-position.csv")
        for figure in ("60000.01", "270000.03", "29999.97", "45100.02", "259994.99", "214894.97"):
            self.assertIn(figure, cost_csv)
        self.assertNotIn("60000.005", cost_csv)
        self.assertNotIn("270000.025", cost_csv)

    def test_other_rounding_choices_honoured(self) -> None:
        cid = self.contract("line_half_even_2")
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("5.00"))

        cid0 = self.contract("total_half_up_0")
        self.ok(f"/contracts/{cid0}/materials", dict(MAT))
        self.assertEqual(self.store.materials_totals(cid0)["claim_cum"], D("5"))
        po_id = self.purchase(cid0)
        match = self.store.purchase_match(po_id)
        self.assertEqual(match["po_total"], D("100"))
        self.assertEqual(match["payable_total"], D("100"))


if __name__ == "__main__":
    unittest.main()

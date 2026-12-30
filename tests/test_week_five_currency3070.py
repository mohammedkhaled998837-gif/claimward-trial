"""Agreed five on a USD contract, EGP cost converted at the
recorded contract exchange rate only (GCC 43.1), screen + exports.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
= 300,000 USD. Materials 60 delivered, 0 installed, unit 250, 80%
= 12,000. Claim 1 work A20x1000 + C10x2000 = 40,000 (B blocked by
RFI), gross 52,000, retention 5% 2,600, advance recovery 10% 5,200,
net 44,200. Purchase order 80x250, delivered 60, invoiced 70 at 260:
payable min(80,60,70) x 250 = 15,000. Diary labor 12x8 idle 16 =
96/80, equipment 2x8 idle 4 = 16/12.
Cost position in EGP: actual 3,000,000, to-complete 10,500,000,
commitments 2,250,000 + 750,000 + 0. With no rate recorded it stays
unconverted and margin/headroom are not computed. Rate EGP->USD
from_per_to 50: actual 60,000, to-complete 210,000, forecast final
270,000, remaining 248,000, margin 30,000, commitments 60,000,
headroom 188,000 USD. Cancelling the rate un-converts it again;
restoring converts again. No figure is ever mixed across currencies.
"""

import json
import unittest
from decimal import Decimal
from typing import cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
EGP = "جنيه مصري EGP"
MEAS1 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,20,2027-01-05,axis-a,excavation\n"
    b"1,B,0,2027-01-05,axis-b,blocked by RFI\n"
    b"1,C,10,2027-01-05,axis-c,brickwork\n"
)


class WeekFiveCurrencyTest(unittest.TestCase):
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

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_five_on_usd_contract_egp_cost(self) -> None:
        headers = self.ok("/contracts", dict(CONTRACT_FORM, currency=["USD"]))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})

        # 3. RFI blocks B.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-CUR"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["RFI-CUR"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.assertIn("RFI-CUR", self.get(f"/contracts/{cid}/temporary-works.csv"))

        # 5. Purchase three-way in USD: payable 15,000.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-CUR"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["80"], "unit_price": ["250"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-CUR"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-CUR"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["260"],
            },
        )
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))
        self.assertIn("15000", self.get(f"/purchase-orders/{po['id']}/match.csv"))

        # 1. Materials 12,000 USD into claim 1.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-CUR"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["60"],
                "installed_qty": ["0"],
                "unit_value": ["250"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))
        self.assertIn("12000", self.get(f"/contracts/{cid}/materials.csv"))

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
        summary = cast(
            "dict[str, object]",
            from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"],
        )
        self.assertEqual(summary["gross_current"], D("52000.00"))
        self.assertEqual(summary["net_current"], D("44200.00"))

        # 2. Diary labor/equipment.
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
        self.assertIn("2027-01-05", self.get(f"/contracts/{cid}/site-diary.csv"))

        # 4. Cost position in EGP, no rate yet: unconverted, no margin.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-CUR"],
                "as_of_date": ["2027-01-06"],
                "currency": [EGP],
                "actual_cost": ["3000000"],
                "cost_to_complete": ["10500000"],
                "commitments_subcontract": ["2250000"],
                "commitments_purchase": ["750000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("248000"))
        self.assertFalse(cost["converted"])
        self.assertEqual(cost["actual_cost"], D("3000000"))
        self.assertIsNone(cost["margin"])
        self.assertIsNone(cost["commitments_headroom"])
        csv_unconverted = self.get(f"/contracts/{cid}/cost-position.csv")
        self.assertIn(f"actual_cost,3000000.00,{EGP}", csv_unconverted)
        self.assertIn("margin,,USD", csv_unconverted)

        # Recorded contract rate converts EGP figures to USD.
        self.ok(
            f"/contracts/{cid}/contract-exchange-rates",
            {
                "reference": ["CER-CUR"],
                "from_currency": [EGP],
                "to_currency": ["USD"],
                "rate": ["50"],
                "rate_basis": ["from_per_to"],
                "source_reference": ["Contract PCC exchange table"],
                "rate_date": ["2027-01-15"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertTrue(cost["converted"])
        self.assertEqual(cost["actual_cost"], D("60000"))
        self.assertEqual(cost["cost_to_complete"], D("210000"))
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["commitments_total"], D("60000"))
        self.assertEqual(cost["commitments_headroom"], D("188000"))
        csv_converted = self.get(f"/contracts/{cid}/cost-position.csv")
        self.assertIn("actual_cost,60000.00,USD", csv_converted)
        self.assertIn("margin,30000.00,USD", csv_converted)
        self.assertIn(f"reference,CP-CUR,{EGP}", csv_converted)
        self.assertIn("conversion,CER-CUR,USD", csv_converted)
        self.assertIn("CER-CUR", self.get(f"/contracts/{cid}/cash-flow-forecasts"))

        # Cancelling the rate un-converts; restoring converts again.
        rate = self.store.list_contract_exchange_rates(cid)[0]
        self.ok(f"/contract-exchange-rates/{rate['id']}/cancel", {"reason": ["rate withdrawn"]})
        cost = self.store.cost_position_summary(cid)
        self.assertFalse(cost["converted"])
        self.assertIsNone(cost["margin"])
        self.ok(f"/contract-exchange-rates/{rate['id']}/restore", {"reason": ["rate stands"]})
        cost = self.store.cost_position_summary(cid)
        self.assertTrue(cost["converted"])
        self.assertEqual(cost["margin"], D("30000"))
        # Claim money never moved with the exchange rate.
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))


if __name__ == "__main__":
    unittest.main()

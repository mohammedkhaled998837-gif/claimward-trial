"""Agreed five in one contractor week, audit trail complete.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000; retention 5%, advance recovery 10% of gross.
Materials delivered 40x250x80% = 8,000 on site, corrected to 50
delivered = 10,000. Diary labor 12x8 idle 16 = 96 gross, 80
productive; equipment 2x8 idle 4 = 16/12; weather corrected, hours
unchanged. RFI blocks B, approved, B free. Cost actual 60,000 +
to-complete 210,000 = 270,000 forecast, margin 30,000, commitments
15,000 purchase + 45,000 subcontract = 60,000; first position
cancelled, second standing. Purchase order 80x250 = 20,000,
delivered 60, invoice 70 at 260 cancelled, invoice 60 at 250
payable 15,000, terms corrected 14 to 21 days. Claim work
A20x1000 + C10x2000 = 40,000 plus materials 10,000 gives gross
50,000, retention 2,500, advance 5,000, net 42,500.

Every accepted action in the week writes exactly one audit row, in
order; a refused duplicate material writes none. 22 rows expected.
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
MEAS = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,20,2027-01-05,axis-a,excavation\n"
    b"1,B,0,2027-01-05,axis-b,not started\n"
    b"1,C,10,2027-01-05,axis-c,brickwork\n"
)
MAT = {
    "reference": ["MAT-AUDIT"],
    "name": ["rolls"],
    "boq_code": ["B"],
    "unit": ["roll"],
    "delivered_qty": ["40"],
    "installed_qty": ["0"],
    "unit_value": ["250"],
    "contract_pct": ["80"],
    "recorded_on": ["2027-01-05"],
}
COST = {
    "reference": ["CP-AUDIT"],
    "as_of_date": ["2027-01-06"],
    "currency": ["جنيه مصري EGP"],
    "actual_cost": ["60000"],
    "cost_to_complete": ["210000"],
    "commitments_subcontract": ["45000"],
    "commitments_purchase": ["15000"],
    "commitments_other": ["0"],
}
EXPECTED_ACTIONS = [
    "contract_created",
    "boq_imported",
    "material",
    "material_correct",
    "site_diary",
    "site_diary_correct",
    "temporary_work",
    "temporary_work_decision",
    "cost_position",
    "cost_position_cancel",
    "cost_position",
    "purchase_order",
    "purchase_order_line",
    "purchase_delivery",
    "purchase_invoice",
    "purchase_invoice_cancel",
    "purchase_invoice",
    "purchase_order_correct",
    "claim_created",
    "measurements_imported",
    "claim_submitted",
    "claim_certified",
]


class WeekFiveAuditTest(unittest.TestCase):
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

    def actions(self, cid: int) -> list[str]:
        rows = self.store.list_audit(cid, limit=100)
        return [str(r["action"]) for r in reversed(rows)]

    def test_week_audit_trail_records_each_accepted_action_once(self) -> None:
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

        # 1. Materials, corrected; a duplicate reference is refused.
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("8000.00"))
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, delivered_qty=["50"], reason=["recounted 50 rolls on site"]),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("10000.00"))
        before = self.store.count_audit(cid)
        status, _, payload, _ = self.post(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.count_audit(cid), before)

        # 2. Diary, weather corrected, hours unchanged.
        diary_form = {
            "diary_date": ["2027-01-05"],
            "weather": ["rain"],
            "stopped_hours": ["2"],
            "work_done": ["excavation and brickwork"],
            "resources": ["labor|crew|12|8|16\nequipment|crane|2|8|4"],
        }
        self.ok(f"/contracts/{cid}/site-diary", dict(diary_form))
        diary = self.store.list_site_diary(cid)[0]
        self.ok(
            f"/site-diary/{diary['id']}/correct",
            dict(diary_form, weather=["wind"], reason=["wind stopped the crane, not rain"]),
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))

        # 3. RFI blocks B, then approved.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-AUDIT"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["concrete grade"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        rfi = self.store.list_temporary_works(cid)[0]
        self.ok(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [])

        # 4. Cost position cancelled and re-recorded standing.
        self.ok(f"/contracts/{cid}/cost-positions", dict(COST))
        first_cost = self.store.list_cost_positions(cid)[0]
        self.ok(f"/cost-positions/{first_cost['id']}/cancel", {"reason": ["superseded by CP-AUDIT-2"]})
        self.ok(f"/contracts/{cid}/cost-positions", dict(COST, reference=["CP-AUDIT-2"]))
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))

        # 5. Purchase: line, delivery, wrong invoice cancelled, right
        # invoice, terms corrected.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-AUDIT"],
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
            {"reference": ["DN-AUDIT"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-WRONG"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["260"],
            },
        )
        wrong = self.store.purchase_match(po["id"])["invoices"][0]
        self.ok(
            f"/supplier-invoices/{wrong['id']}/cancel",
            {"reason": ["supplier billed 70 at 260; 60 delivered at 250"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-AUDIT"],
                "invoiced_on": ["2027-01-07"],
                f"qty_{line_id}": ["60"],
                f"price_{line_id}": ["250"],
            },
        )
        self.ok(
            f"/purchase-orders/{po['id']}/correct",
            {"payment_terms_days": ["21"], "reason": ["agreed 21 days with supplier"]},
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("15000"))

        # Claim from the week's figures.
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-04"],
                "period_to": ["2027-01-08"],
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
            files={"measurements_file": ("meas.csv", MEAS)},
        )
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-01-08"]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-01-08"]})
        claim = self.store.get_claim(claim_id)
        summary = cast(
            "dict[str, object]",
            from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"],
        )
        self.assertEqual(summary["materials_current"], D("10000.00"))
        self.assertEqual(summary["gross_current"], D("50000.00"))
        self.assertEqual(summary["net_current"], D("42500.00"))

        # The trail: each accepted action once, in order, and the
        # contract screen shows it.
        self.assertEqual(self.actions(cid), EXPECTED_ACTIONS)
        self.assertEqual(self.store.count_audit(cid), len(EXPECTED_ACTIONS))
        page = self.app.handle("GET", f"/contracts/{cid}")[2].decode("utf-8")
        self.assertIn("Audit trail", page)
        self.assertIn("claim_certified", page)
        self.assertIn("purchase_invoice_cancel", page)


if __name__ == "__main__":
    unittest.main()

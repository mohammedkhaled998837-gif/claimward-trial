"""Agreed five in one contractor week, mistakes fixed from the screen.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000; retention 5%, advance recovery 10% of gross.
Materials first keyed delivered 80: 80x250x80% = 16,000 on site;
corrected to the 60 actually received: 60x250x80% = 12,000.
Diary first keyed labor crew 20x8 idle 16 = 160 gross; corrected to
crew 12: 96 gross, 80 productive; equipment 2x8 idle 4 = 16/12.
RFI blocks B; an approval recorded by mistake is withdrawn, so B is
blocked again, then approved for real and B is free.
Cost position keyed actual 999,999 is cancelled; the standing one is
actual 60,000 + to-complete 210,000 = 270,000 forecast, margin
30,000 against the 300,000 contract, commitments 15,000 purchase +
45,000 subcontract = 60,000, remaining after claim 248,000, headroom
188,000.
Purchase order 80x250 = 20,000, delivered 60; supplier invoice
70 at 260 is cancelled and reissued 60 at 250, so payable is
60x250 = 15,000 and the cancelled invoice pays nothing.
Claim work A20x1000 + C10x2000 = 40,000 plus materials 12,000 gives
gross 52,000, retention 2,600, advance 5,200, net 44,200. No wrong
first figure reaches the claim.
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
    "reference": ["MAT-WEEK"],
    "name": ["rolls"],
    "boq_code": ["B"],
    "unit": ["roll"],
    "delivered_qty": ["80"],
    "installed_qty": ["0"],
    "unit_value": ["250"],
    "contract_pct": ["80"],
    "recorded_on": ["2027-01-05"],
}
COST = {
    "reference": ["CP-WEEK"],
    "as_of_date": ["2027-01-06"],
    "currency": ["جنيه مصري EGP"],
    "actual_cost": ["999999"],
    "cost_to_complete": ["210000"],
    "commitments_subcontract": ["45000"],
    "commitments_purchase": ["15000"],
    "commitments_other": ["0"],
}


class WeekFiveCorrectionsTest(unittest.TestCase):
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

    def test_week_with_mistakes_corrected_from_screen(self) -> None:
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

        # 1. Materials: 80 keyed, corrected to 60 received.
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("16000.00"))
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, delivered_qty=["60"], reason=["counted 60 on the truck, not 80"]),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))

        # 2. Diary: crew 20 keyed, corrected to 12.
        diary_form = {
            "diary_date": ["2027-01-05"],
            "weather": ["rain"],
            "stopped_hours": ["2"],
            "work_done": ["excavation and brickwork"],
            "resources": ["labor|crew|20|8|16\nequipment|crane|2|8|4"],
        }
        self.ok(f"/contracts/{cid}/site-diary", dict(diary_form))
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(totals["labor_gross"], D("160"))
        diary = self.store.list_site_diary(cid)[0]
        self.ok(
            f"/site-diary/{diary['id']}/correct",
            dict(
                diary_form,
                resources=["labor|crew|12|8|16\nequipment|crane|2|8|4"],
                reason=["crew was 12, the other 8 were another site"],
            ),
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))

        # 3. RFI blocks B; mistaken approval withdrawn, then real approval.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-WEEK"],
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
        self.ok(
            f"/temporary-works/{rfi['id']}/withdraw-decision",
            {"reason": ["that approval belonged to another RFI"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.ok(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-07"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [])

        # 5. Purchase: wrong invoice cancelled, reissued at PO terms.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-WEEK"],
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
            {"reference": ["DN-WEEK"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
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
                "reference": ["INV-WEEK"],
                "invoiced_on": ["2027-01-07"],
                f"qty_{line_id}": ["60"],
                f"price_{line_id}": ["250"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("15000"))

        # Claim from the corrected figures only.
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
        self.assertEqual(summary["materials_current"], D("12000.00"))
        self.assertEqual(summary["gross_current"], D("52000.00"))
        self.assertEqual(summary["net_current"], D("44200.00"))

        # 4. Cost: wrong position cancelled, standing one forecasts.
        self.ok(f"/contracts/{cid}/cost-positions", dict(COST))
        wrong_cost = self.store.list_cost_positions(cid)[0]
        self.ok(
            f"/cost-positions/{wrong_cost['id']}/cancel",
            {"reason": ["actual cost keyed with an extra digit"]},
        )
        self.ok(
            f"/contracts/{cid}/cost-positions",
            dict(COST, reference=["CP-WEEK-2"], actual_cost=["60000"]),
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("248000"))
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["commitments_headroom"], D("188000"))
        # Supplier payable still never entered claim money.
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))

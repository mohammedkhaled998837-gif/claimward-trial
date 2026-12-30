"""Agreed five together in one week, through the screen.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000; retention 5%, advance recovery 10% of gross.
Purchase: order 80x250=20,000, delivered 60, invoiced 70 at 260;
payable = min(80,60,70) x PO price 250 = 15,000 (excess named, not
payable). Materials: delivered 60, installed 0, unit 250, contract
80% -> 12,000 on site. Claim 1 work A20x1000 + C10x2000 = 40,000
(B blocked by the RFI), gross 52,000, retention 2,600, advance
5,200, net 44,200. Then 30 installed and B30x500=15,000 measured:
materials cum (60-30)x250x80%=6,000, delta -6,000, claim 2 gross
9,000, cum 61,000 = work 55,000 + on-site 6,000 (no double count),
retention 450, advance 900, net 7,650.
Cost after claim 1: remaining 300,000-52,000=248,000; actual 60,000
+ to-complete 210,000 = 270,000 final, margin 30,000; commitments
15,000 purchase + 45,000 subcontract = 60,000, headroom 248,000-60,000=188,000.
Diary: labor 12x8 idle 16 = 96/80, equipment 2x8 idle 4 = 16/12.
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
MEAS1 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,20,2027-01-05,axis-a,excavation\n"
    b"1,B,0,2027-01-05,axis-b,blocked by RFI\n"
    b"1,C,10,2027-01-05,axis-c,brickwork\n"
)
MEAS2 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"2,A,0,2027-01-09,axis-a,no work\n"
    b"2,B,30,2027-01-09,axis-b,concrete with installed material\n"
    b"2,C,0,2027-01-09,axis-c,no work\n"
)
MAT = {
    "reference": ["MAT-FIVE"],
    "name": ["rolls"],
    "boq_code": ["B"],
    "unit": ["roll"],
    "delivered_qty": ["60"],
    "installed_qty": ["0"],
    "unit_value": ["250"],
    "contract_pct": ["80"],
    "recorded_on": ["2027-01-05"],
}


class WeekFiveTest(unittest.TestCase):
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

    def summary(self, claim_id: int) -> dict[str, object]:
        claim = self.store.get_claim(claim_id)
        return cast("dict[str, object]", from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"])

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

    def test_five_together_one_week(self) -> None:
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

        # 3. RFI blocks B; a submittal blocks C until approved.
        for ref, kind, blocked in (
            ("RFI-FIVE", "rfi", "B"),
            ("SUB-FIVE", "submittal", "C"),
        ):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-01-04"],
                    "due_date": ["2027-01-06"],
                    "revision": [""],
                    "description": [ref],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-FIVE")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # 5. Purchase three-way: payable 15,000, excess not payable.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-FIVE"],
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
            {"reference": ["DN-FIVE"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-FIVE"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["260"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("15000"))

        # 1. Materials delivered = the 60 received; 12,000 on site.
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))

        claim1 = self.claim(cid, MEAS1, "2027-01-04", "2027-01-05")
        s1 = self.summary(claim1)
        self.assertEqual(s1["materials_current"], D("12000.00"))
        self.assertEqual(s1["gross_current"], D("52000.00"))
        self.assertEqual(s1["net_current"], D("44200.00"))

        # 2. Diary with measurement + delay links.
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
        diary = self.store.list_site_diary(cid)[0]
        sheet_a = next(s for s in self.store.list_measurement_sheets(claim1) if s["item_code"] == "A")
        self.ok(f"/site-diary/{diary['id']}/link-measurement", {"measurement_sheet_id": [str(sheet_a["id"])]})
        self.ok(
            f"/contracts/{cid}/claim-events",
            {
                "number": ["EV-FIVE"],
                "title_ar": ["مطر"],
                "title_en": ["Rain"],
                "cause": ["weather"],
                "event_start": ["2027-01-05"],
                "event_end": ["2027-01-05"],
                "notice_date": ["2027-01-06"],
                "notice_reference": ["N-FIVE"],
                "notice_window_days": [""],
                "eot_days_claimed": ["1"],
            },
        )
        event = self.store.list_claim_events(cid)[0]
        self.ok(
            f"/site-diary/{diary['id']}/link-delay",
            {"delay_kind": ["claim_event"], "delay_id": [str(event["id"])]},
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))
        entry = self.store.list_site_diary(cid)[0]
        self.assertEqual(len(entry["measurement_links"]), 1)
        self.assertEqual(len(entry["delay_links"]), 1)

        # 4. Cost vs remaining after claim 1.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-FIVE"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["210000"],
                "commitments_subcontract": ["45000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("248000"))
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["commitments_headroom"], D("188000"))

        # RFI answered, 30 installed, B measured: no double count.
        rfi = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "RFI-FIVE")
        self.ok(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-07"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, installed_qty=["30"], reason=["installed in B work"]),
        )
        claim2 = self.claim(cid, MEAS2, "2027-01-06", "2027-01-09")
        s2 = self.summary(claim2)
        self.assertEqual(s2["materials_current"], D("-6000.00"))
        self.assertEqual(s2["gross_current"], D("9000.00"))
        self.assertEqual(s2["gross_cum"], D("61000.00"))
        self.assertEqual(s2["net_current"], D("7650.00"))
        # Supplier payable never entered claim money.
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))

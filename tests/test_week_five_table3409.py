"""Contractor week, five items, hand table vs program (screen + CSV).

Hand first: BOQ 300,000, retention 5%, advance recovery 10% gross.
PO 50x400=20,000; delivered 40, invoiced 45x420=18,900; payable
min(50,40,45)x400=16,000, not payable 2,900, due 2027-03-03+21d
=2027-03-24, still to deliver 10, received-not-invoiced -5.
Materials 40x400x60%=9,600 on site. Claim1 A25x1000+C5x2000=35,000
(B blocked by RFI), gross 44,600, retention 2,230, advance 4,460,
net 37,910. Diary 2 days: labor 160/152 idle 8, equipment 40/32
idle 8, stopped 1. Cost: remaining 255,400; 70,000+185,000=255,000
final, margin 45,000; commitments 16,000+50,000+4,000=70,000,
headroom 185,400. Install 25: on site 15x400x60%=3,600, delta
-6,000. Claim2 B40x500=20,000, gross 14,000, cum 58,600, retention
700 (cum 2,930), advance 1,400 (cum 5,860, balance 24,140 of
30,000), net 11,900, cum net 49,810.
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
MAT = {
    "reference": ["MAT-3409"],
    "name": ["rolls"],
    "boq_code": ["B"],
    "unit": ["roll"],
    "delivered_qty": ["40"],
    "installed_qty": ["0"],
    "unit_value": ["400"],
    "contract_pct": ["60"],
    "recorded_on": ["2027-03-02"],
}
M1 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,25,2027-03-02,x,exc\n1,B,0,2027-03-02,y,blocked\n"
    b"1,C,5,2027-03-02,z,brick\n"
)
M2 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"2,A,0,2027-03-05,x,none\n2,B,40,2027-03-05,y,concrete\n"
    b"2,C,0,2027-03-05,z,none\n"
)


class WeekTableTest(unittest.TestCase):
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

    def csv(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def claim(self, cid: int, meas: bytes, pf: str, pt: str) -> dict[str, object]:
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": [pf],
                "period_to": [pt],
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
            files={"measurements_file": ("m.csv", meas)},
        )
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": [pt]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": [pt]})
        snap = json.loads(self.store.get_claim(claim_id)["certified_snapshot_json"])
        return cast("dict[str, object]", from_jsonable(snap)["summary"])

    def test_week_table(self) -> None:
        cid = int(self.ok("/contracts", dict(CONTRACT_FORM))["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})

        for ref, kind, blocked in (("RFI-3409", "rfi", "B"), ("SUB-3409", "submittal", "C")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-03-01"],
                    "due_date": ["2027-03-03"],
                    "revision": [""],
                    "description": [ref],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-3409")
        self.ok(f"/temporary-works/{sub['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-03-02"]})
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.assertIn(
            "RFI-3409,rfi,2027-03-01,2027-03-03,,RFI-3409,not_required,B,,,standing",
            self.csv(f"/contracts/{cid}/temporary-works.csv"),
        )

        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {"reference": ["PO-3409"], "supplier": ["sup"], "ordered_on": ["2027-03-01"], "payment_terms_days": ["21"]},
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["50"], "unit_price": ["400"]},
        )
        lid = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3409"], "delivered_on": ["2027-03-02"], f"qty_{lid}": ["40"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {"reference": ["INV-3409"], "invoiced_on": ["2027-03-03"], f"qty_{lid}": ["45"], f"price_{lid}": ["420"]},
        )
        match_csv = self.csv(f"/purchase-orders/{po['id']}/match.csv")
        self.assertIn("PO-3409,sup,rolls,roll,50,400,40,45,10,0,-5", match_csv)
        self.assertIn("INV-3409,2027-03-03,2027-03-24,standing,18900.00,16000.00,2900.00", match_csv)
        self.assertIn("po_total,20000.00", match_csv)

        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertIn(
            "MAT-3409,rolls,B,roll,40,0,400,60,2027-03-02,40,9600.00,standing",
            self.csv(f"/contracts/{cid}/materials.csv"),
        )

        s1 = self.claim(cid, M1, "2027-03-01", "2027-03-03")
        for key, want in (
            ("gross_before_adjustment", "35000.00"),
            ("materials_current", "9600.00"),
            ("gross_current", "44600.00"),
            ("retention_withheld", "2230.00"),
            ("advance_recovery", "4460.00"),
            ("advance_balance", "25540.00"),
            ("net_current", "37910.00"),
        ):
            self.assertEqual(s1[key], D(want), key)

        for date, stopped, res in (
            ("2027-03-02", "1", "labor|crew|10|8|8\nequipment|crane|3|8|6"),
            ("2027-03-03", "0", "labor|crew|10|8|0\nequipment|crane|2|8|2"),
        ):
            self.ok(
                f"/contracts/{cid}/site-diary",
                {
                    "diary_date": [date],
                    "weather": ["clear"],
                    "stopped_hours": [stopped],
                    "work_done": ["work"],
                    "resources": [res],
                },
            )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(
            (
                totals["days"],
                totals["stopped_hours"],
                totals["labor_gross"],
                totals["labor_productive"],
                totals["labor_idle"],
                totals["equipment_gross"],
                totals["equipment_productive"],
                totals["equipment_idle"],
            ),
            (2, D("1"), D("160"), D("152"), D("8"), D("40"), D("32"), D("8")),
        )

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3409"],
                "as_of_date": ["2027-03-03"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["185000"],
                "commitments_subcontract": ["50000"],
                "commitments_purchase": ["16000"],
                "commitments_other": ["4000"],
            },
        )
        cost_csv = self.csv(f"/contracts/{cid}/cost-position.csv")
        for row in (
            "remaining_value,255400.00",
            "forecast_final_cost,255000.00",
            "margin,45000.00",
            "commitments_total,70000.00",
            "commitments_headroom,185400.00",
        ):
            self.assertIn(row, cost_csv)

        rfi = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "RFI-3409")
        self.ok(f"/temporary-works/{rfi['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-03-04"]})
        mat = self.store.list_materials(cid)[0]
        self.ok(f"/materials/{mat['id']}/correct", dict(MAT, installed_qty=["25"], reason=["installed"]))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3600.00"))

        s2 = self.claim(cid, M2, "2027-03-04", "2027-03-05")
        for key, want in (
            ("materials_current", "-6000.00"),
            ("gross_current", "14000.00"),
            ("gross_cum", "58600.00"),
            ("retention_withheld", "700.00"),
            ("retention_held_cum", "2930.00"),
            ("advance_recovery", "1400.00"),
            ("advance_recovered_cum", "5860.00"),
            ("advance_balance", "24140.00"),
            ("net_current", "11900.00"),
            ("net_paid_cum", "49810.00"),
        ):
            self.assertEqual(s2[key], D(want), key)
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("16000.00"))

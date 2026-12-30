"""Contractor week, five items, hand table vs program (screen + CSV).

Hand first, new numbers: BOQ 300,000, retention 10%, advance 20%
(60,000), recovery 15% of gross. PO 60x300=18,000; delivered 48,
invoiced 52x330=17,160; payable min(60,48,52)x300=14,400, not
payable 2,760, due 2027-04-06+30d=2027-05-06, still to deliver 12,
received-not-invoiced -4. Materials 48x300x75%=10,800 on site.
RFI blocks A, submittal blocks B; approving submittal leaves A.
Claim1 B24x500+C8x2000=28,000, gross 38,800, retention 3,880,
advance recovery 5,820 (balance 54,180), net 29,100. Diary 3 days:
labor 300/280 idle 20, equipment 76/65 idle 11, stopped 3. Cost:
remaining 261,200; 90,000+150,000=240,000 final, margin 60,000;
commitments 40,000+14,400+5,600=60,000, headroom 201,200. Install
18: on site 30x300x75%=6,750, delta -4,050. Claim2 A20x1000=20,000,
gross 15,950, cum 54,750, retention 1,595 (cum 5,475), recovery
2,392.50 (cum 8,212.50, balance 51,787.50), net 11,962.50, cum net
41,062.50.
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
    "reference": ["MAT-3424"],
    "name": ["coils"],
    "boq_code": ["B"],
    "unit": ["coil"],
    "delivered_qty": ["48"],
    "installed_qty": ["0"],
    "unit_value": ["300"],
    "contract_pct": ["75"],
    "recorded_on": ["2027-04-02"],
}
M1 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,0,2027-04-02,x,blocked\n1,B,24,2027-04-02,y,concrete\n"
    b"1,C,8,2027-04-02,z,brick\n"
)
M2 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"2,A,20,2027-04-07,x,exc\n2,B,0,2027-04-07,y,none\n"
    b"2,C,0,2027-04-07,z,none\n"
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
        form = dict(CONTRACT_FORM, retention_pct=["10"], advance_value=["20"], advance_recovery_value=["15"])
        cid = int(self.ok("/contracts", form)["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})

        for ref, kind, blocked in (("RFI-3424", "rfi", "A"), ("SUB-3424", "submittal", "B")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-04-01"],
                    "due_date": ["2027-04-04"],
                    "revision": [""],
                    "description": [ref],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["A", "B"])
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-3424")
        self.ok(f"/temporary-works/{sub['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-04-02"]})
        self.assertEqual(self.store.blocked_boq_items(cid), ["A"])
        self.assertIn(
            "RFI-3424,rfi,2027-04-01,2027-04-04,,RFI-3424,not_required,A,,,standing",
            self.csv(f"/contracts/{cid}/temporary-works.csv"),
        )

        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {"reference": ["PO-3424"], "supplier": ["sup"], "ordered_on": ["2027-04-01"], "payment_terms_days": ["30"]},
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["coils"], "unit": ["coil"], "qty_ordered": ["60"], "unit_price": ["300"]},
        )
        lid = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3424"], "delivered_on": ["2027-04-02"], f"qty_{lid}": ["48"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {"reference": ["INV-3424"], "invoiced_on": ["2027-04-06"], f"qty_{lid}": ["52"], f"price_{lid}": ["330"]},
        )
        match_csv = self.csv(f"/purchase-orders/{po['id']}/match.csv")
        self.assertIn("PO-3424,sup,coils,coil,60,300,48,52,12,0,-4", match_csv)
        self.assertIn("INV-3424,2027-04-06,2027-05-06,standing,17160.00,14400.00,2760.00", match_csv)
        self.assertIn("po_total,18000.00", match_csv)

        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertIn(
            "MAT-3424,coils,B,coil,48,0,300,75,2027-04-02,48,10800.00,standing",
            self.csv(f"/contracts/{cid}/materials.csv"),
        )

        s1 = self.claim(cid, M1, "2027-04-01", "2027-04-03")
        for key, want in (
            ("gross_before_adjustment", "28000.00"),
            ("materials_current", "10800.00"),
            ("gross_current", "38800.00"),
            ("retention_withheld", "3880.00"),
            ("advance_recovery", "5820.00"),
            ("advance_balance", "54180.00"),
            ("net_current", "29100.00"),
        ):
            self.assertEqual(s1[key], D(want), key)

        for date, stopped, res in (
            ("2027-04-02", "2", "labor|crew|15|8|15\nequipment|crane|4|8|8"),
            ("2027-04-03", "0", "labor|crew|15|8|0\nequipment|crane|4|8|0"),
            ("2027-04-04", "1", "labor|crew|10|6|5\nequipment|crane|2|6|3"),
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
            (3, D("3"), D("300"), D("280"), D("20"), D("76"), D("65"), D("11")),
        )

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3424"],
                "as_of_date": ["2027-04-03"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["90000"],
                "cost_to_complete": ["150000"],
                "commitments_subcontract": ["40000"],
                "commitments_purchase": ["14400"],
                "commitments_other": ["5600"],
            },
        )
        cost_csv = self.csv(f"/contracts/{cid}/cost-position.csv")
        for row in (
            "remaining_value,261200.00",
            "forecast_final_cost,240000.00",
            "margin,60000.00",
            "commitments_total,60000.00",
            "commitments_headroom,201200.00",
        ):
            self.assertIn(row, cost_csv)

        rfi = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "RFI-3424")
        self.ok(f"/temporary-works/{rfi['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-04-05"]})
        mat = self.store.list_materials(cid)[0]
        self.ok(f"/materials/{mat['id']}/correct", dict(MAT, installed_qty=["18"], reason=["installed"]))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6750.00"))

        s2 = self.claim(cid, M2, "2027-04-04", "2027-04-07")
        for key, want in (
            ("materials_current", "-4050.00"),
            ("gross_current", "15950.00"),
            ("gross_cum", "54750.00"),
            ("retention_withheld", "1595.00"),
            ("retention_held_cum", "5475.00"),
            ("advance_recovery", "2392.50"),
            ("advance_recovered_cum", "8212.50"),
            ("advance_balance", "51787.50"),
            ("net_current", "11962.50"),
            ("net_paid_cum", "41062.50"),
        ):
            self.assertEqual(s2[key], D(want), key)
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("14400.00"))

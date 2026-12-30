"""Agreed five together, second angle: corrected-file reimport,
change, cancel and partial payment, through the screen.

Hand calculation first (Decimal): BOQ 300,000; retention 5%, advance
10% recovered at 10% of gross (balance 30,000).
Materials 40 x 1,000 x 75% = 30,000 on site. Claim 1 work
A40x1000+B100x500+C10x2000 = 110,000, gross 140,000, retention 7,000,
advance 14,000, net 119,000. Partial payment 60,000 stands; a 5,000
payment is reversed and counts nowhere.
Cost: remaining 300,000-140,000 = 160,000; actual 95,000 +
to-complete 180,000 = 275,000 forecast, margin 25,000; commitments
110,000, headroom 160,000-110,000 = 50,000.
Purchase: 100 x 250 ordered, 60 delivered and invoiced, payable
15,000; cancelling the delivery note drops payable to 0, restoring
returns 15,000.
Change: 10 materials installed -> on site 30 x 1,000 x 75% = 22,500.
Diary cancelled then restored: labor 80 gross returns, link kept.
Claim 2 measurement file first says B90, corrected file B100
(A60, C40): sheets stay 3, B quantity 100. Work current 190,000,
materials delta 22,500-30,000 = -7,500, gross 182,500, cum 322,500,
retention 9,125, advance recovery capped at the remaining balance
30,000-14,000 = 16,000, net 157,375. Cancelling materials after
certification zeroes the position but not the certified snapshot;
restoring returns 22,500.
"""

import json
import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveSecondAngleTest(unittest.TestCase):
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

    def summary(self, claim_id: int) -> dict[str, Any]:
        claim = self.store.get_claim(claim_id)
        return cast("dict[str, Any]", from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"])

    def test_five_together_corrected_reimport_change_cancel_partial(self) -> None:

        h = self.ok("/contracts", dict(CONTRACT_FORM, completion_date=["2027-01-08"]))
        cid = int(h["Location"].rsplit("/", 1)[1])
        s, _, pl, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        pid = pl.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [pid]})
        # RFI blocks B
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-3051"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["Beam depth"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        rfi = self.store.list_temporary_works(cid)[0]
        self.ok(f"/temporary-works/{rfi['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-01-06"]})
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        # materials 40x1000x75%=30000
        MAT = {
            "reference": ["MAT-3051"],
            "name": ["Bricks"],
            "boq_code": ["C"],
            "unit": ["m2"],
            "delivered_qty": ["40"],
            "installed_qty": ["0"],
            "unit_value": ["1000"],
            "contract_pct": ["75"],
            "recorded_on": ["2027-01-04"],
        }
        self.ok(f"/contracts/{cid}/materials", MAT)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("30000.00"))
        # diary Jan5
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["excavation"],
                "resources": ["labor|carpenters|10|8|8\nequipment|crane|1|8|2"],
            },
        )
        diary = self.store.list_site_diary(cid)[0]
        # claim1
        h = self.ok(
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
        c1 = int(h["Location"].rsplit("/", 1)[1])
        n1 = self.store.get_claim(c1)["number"]
        meas1 = f"claim_no,item_code,quantity_current,measured_date,location,notes\n{n1},A,40,2027-01-05,axis-a,x\n{n1},B,100,2027-01-05,axis-b,y\n{n1},C,10,2027-01-05,axis-c,z\n".encode()
        self.ok(
            f"/claims/{c1}/import-measurements", {"encoding": ["utf-8"]}, files={"measurements_file": ("m1.csv", meas1)}
        )
        sheet_a = next(s for s in self.store.list_measurement_sheets(c1) if s["item_code"] == "A")
        self.ok(f"/site-diary/{diary['id']}/link-measurement", {"measurement_sheet_id": [str(sheet_a["id"])]})
        self.ok(f"/claims/{c1}/submit", {"submitted_date": ["2027-01-05"]})
        self.ok(f"/claims/{c1}/certify", {"certificate_date": ["2027-01-06"]})
        s1 = self.summary(c1)
        self.assertEqual(s1["gross_current"], D("140000.00"))
        self.assertEqual(s1["net_current"], D("119000.00"))
        # cost position: remaining 300-140=160, forecast 95+180=275 margin25 headroom70
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3051"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["95000"],
                "cost_to_complete": ["180000"],
                "commitments_subcontract": ["60000"],
                "commitments_purchase": ["45000"],
                "commitments_other": ["5000"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("160000"))
        self.assertEqual(cost["margin"], D("25000"))
        self.assertEqual(cost["commitments_headroom"], D("50000"))
        # purchase 100x250, deliver60 invoice60 payable15000
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {"reference": ["PO-3051"], "supplier": ["sup"], "ordered_on": ["2027-01-06"], "payment_terms_days": ["14"]},
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["waterproofing"], "unit": ["roll"], "qty_ordered": ["100"], "unit_price": ["250"]},
        )
        line = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-1"], "delivered_on": ["2027-01-08"], f"qty_{line}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {"reference": ["INV-1"], "invoiced_on": ["2027-01-09"], f"qty_{line}": ["60"], f"price_{line}": ["250"]},
        )
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))
        # partial payment 60000 + reversed 5000
        self.ok(
            f"/contracts/{cid}/payments",
            {"reference": ["PAY-1"], "date_paid": ["2027-01-07"], "amount": ["60000"], f"alloc_{c1}": ["60000"]},
        )
        self.ok(
            f"/contracts/{cid}/payments",
            {"reference": ["PAY-X"], "date_paid": ["2027-01-07"], "amount": ["5000"], f"alloc_{c1}": ["5000"]},
        )
        px = next(p for p in self.store.list_payments(cid) if p["reference"] == "PAY-X")
        self.ok(
            f"/contracts/{cid}/payments/{px['id']}/reverse",
            {"reason": ["wrong account"], "reversed_on": ["2027-01-08"]},
        )
        active = [p for p in self.store.list_payments(cid) if not p["reversed"]]
        self.assertEqual(sum(D(p["amount"]) for p in active), D("60000"))
        # change: install 10 materials -> cum22500; diary cancel/restore
        mat = self.store.list_materials(cid)[0]
        self.ok(f"/materials/{mat['id']}/correct", dict(MAT, installed_qty=["10"], reason=["installed"]))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("22500.00"))
        self.ok(f"/site-diary/{diary['id']}/cancel", {"reason": ["duplicate day"]})
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("0"))
        self.ok(f"/site-diary/{diary['id']}/restore", {"reason": ["not duplicate"]})
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("80"))
        self.assertEqual(len(self.store.list_site_diary(cid)[0]["measurement_links"]), 1)
        # claim2 corrected-file reimport: wrong B90 then corrected B100
        h = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-06"],
                "period_to": ["2027-01-12"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        c2 = int(h["Location"].rsplit("/", 1)[1])
        n2 = self.store.get_claim(c2)["number"]
        wrong = f"claim_no,item_code,quantity_current,measured_date,location,notes\n{n2},A,60,2027-01-09,axis-a,x\n{n2},B,90,2027-01-09,axis-b,short\n{n2},C,40,2027-01-09,axis-c,z\n".encode()
        self.ok(
            f"/claims/{c2}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("m2w.csv", wrong)},
        )
        fixed = wrong.replace(b"B,90", b"B,100")
        self.ok(
            f"/claims/{c2}/import-measurements", {"encoding": ["utf-8"]}, files={"measurements_file": ("m2.csv", fixed)}
        )
        sheets = self.store.list_measurement_sheets(c2)
        self.assertEqual(len(sheets), 3)
        self.assertEqual(next(s for s in sheets if s["item_code"] == "B")["quantity"], "100")
        self.ok(f"/claims/{c2}/submit", {"submitted_date": ["2027-01-12"]})
        self.ok(f"/claims/{c2}/certify", {"certificate_date": ["2027-01-12"]})
        s2 = self.summary(c2)
        self.assertEqual(s2["materials_current"], D("-7500.00"))
        self.assertEqual(s2["gross_current"], D("182500.00"))
        self.assertEqual(s2["gross_cum"], D("322500.00"))
        self.assertEqual(s2["net_current"], D("157375.00"))
        # cancel materials after certify: snapshot unchanged, totals 0, restore
        self.ok(f"/materials/{mat['id']}/cancel", {"reason": ["returned"]})
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))
        self.assertEqual(self.summary(c2)["net_current"], D("157375.00"))
        self.ok(f"/materials/{mat['id']}/restore", {"reason": ["back"]})
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("22500.00"))
        # purchase cancel delivery lowers payable, restore
        dn = self.store.purchase_match(po["id"])["deliveries"][0]
        self.ok(f"/deliveries/{dn['id']}/cancel", {"reason": ["counted twice"]})
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("0"))
        self.ok(f"/deliveries/{dn['id']}/restore", {"reason": ["recount ok"]})
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))
        for path in (
            f"/contracts/{cid}/materials",
            f"/contracts/{cid}/site-diary",
            f"/contracts/{cid}/temporary-works",
            f"/contracts/{cid}/cash-flow-forecasts",
            f"/contracts/{cid}/purchase-orders",
        ):
            status, _, payload, _ = self.app.handle("GET", path, {}, None)
            self.assertEqual(status, 200, path)

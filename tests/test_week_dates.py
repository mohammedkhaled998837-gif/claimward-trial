"""Agreed five across the year boundary and a leap February.

Hand calculation first (Decimal): BOQ 300,000, retention 5%, advance
recovery 10% of gross. Materials recorded 2027-12-31: 40x250x80% =
8,000; recorded 2028-01-01: 10x250x80% = 2,000 and must stay out of
the December claim. December claim work A20x1000 = 20,000 (B blocked
by the RFI), gross 28,000, net 23,800. January claim work A10x1000 =
10,000, materials current 2,000, gross 12,000, cum 40,000, net
10,200. RFI due 2028-02-29: overdue 0 on 2028-02-28 and on the due
date, 1 on 2028-03-01. Diary 2028-02-29 labor 10x8 idle 8 = 80/72,
2028-03-01 labor 5x8 idle 0 = 40/40, totals 120/112; a diary dated
2027-02-29 does not exist and is refused by name. Purchase invoiced
2028-02-15 with 14 terms days falls due 2028-02-29, payable
min(80,60,60)x250 = 15,000. Cost as of 2028-02-29: remaining
260,000, actual 60,000 + to-complete 190,000 = 250,000, margin
50,000, commitments 50,000, headroom 210,000.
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
MEAS_DEC = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,20,2027-12-20,axis-a,excavation\n"
    b"1,B,0,2027-12-20,axis-b,blocked by RFI\n"
    b"1,C,0,2027-12-20,axis-c,not started\n"
)
MEAS_JAN = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"2,A,10,2028-01-20,axis-a,excavation\n"
    b"2,B,0,2028-01-20,axis-b,blocked by RFI\n"
    b"2,C,0,2028-01-20,axis-c,not started\n"
)


def mat(reference: str, qty: str, recorded_on: str) -> dict[str, list[str]]:
    return {
        "reference": [reference],
        "name": ["rolls"],
        "boq_code": ["B"],
        "unit": ["roll"],
        "delivered_qty": [qty],
        "installed_qty": ["0"],
        "unit_value": ["250"],
        "contract_pct": ["80"],
        "recorded_on": [recorded_on],
    }


class WeekDatesTest(unittest.TestCase):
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

    def summary(self, claim_id: int) -> dict[str, object]:
        claim = self.store.get_claim(claim_id)
        return cast(
            "dict[str, object]",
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

    def test_five_across_year_boundary_and_leap_february(self) -> None:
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

        # 3. RFI due on leap day blocks B across the year boundary.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-LEAP"],
                "kind": ["rfi"],
                "submitted_date": ["2027-12-28"],
                "due_date": ["2028-02-29"],
                "revision": [""],
                "description": ["RFI-LEAP"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.assertEqual(self.store.temporary_works_totals(cid, "2028-02-28")["overdue"], 0)
        self.assertEqual(self.store.temporary_works_totals(cid, "2028-02-29")["overdue"], 0)
        self.assertEqual(self.store.temporary_works_totals(cid, "2028-03-01")["overdue"], 1)

        # 5. Purchase invoiced mid-February falls due on leap day.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-LEAP"],
                "supplier": ["supplier"],
                "ordered_on": ["2028-02-01"],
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
            {"reference": ["DN-LEAP"], "delivered_on": ["2028-02-10"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-LEAP"],
                "invoiced_on": ["2028-02-15"],
                f"qty_{line_id}": ["60"],
                f"price_{line_id}": ["250"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["payable_total"], D("15000"))
        self.assertEqual(match["invoices"][0]["due_on"], "2028-02-29")

        # 1. Materials on both sides of the year boundary.
        self.ok(f"/contracts/{cid}/materials", mat("MAT-DEC", "40", "2027-12-31"))
        self.ok(f"/contracts/{cid}/materials", mat("MAT-JAN", "10", "2028-01-01"))
        self.assertEqual(self.store.materials_totals(cid, as_of="2027-12-31")["claim_cum"], D("8000.00"))
        self.assertEqual(self.store.materials_totals(cid, as_of="2028-01-31")["claim_cum"], D("10000.00"))

        claim_dec = self.claim(cid, MEAS_DEC, "2027-12-01", "2027-12-31")
        s_dec = self.summary(claim_dec)
        self.assertEqual(s_dec["materials_current"], D("8000.00"))
        self.assertEqual(s_dec["gross_current"], D("28000.00"))
        self.assertEqual(s_dec["net_current"], D("23800.00"))

        claim_jan = self.claim(cid, MEAS_JAN, "2028-01-01", "2028-01-31")
        s_jan = self.summary(claim_jan)
        self.assertEqual(s_jan["materials_current"], D("2000.00"))
        self.assertEqual(s_jan["gross_current"], D("12000.00"))
        self.assertEqual(s_jan["gross_cum"], D("40000.00"))
        self.assertEqual(s_jan["net_current"], D("10200.00"))

        # 2. Diary on leap day and the day after; 2027-02-29 refused.
        for day, crew, idle in (("2028-02-29", "10", "8"), ("2028-03-01", "5", "0")):
            self.ok(
                f"/contracts/{cid}/site-diary",
                {
                    "diary_date": [day],
                    "weather": ["clear"],
                    "stopped_hours": ["0"],
                    "work_done": [f"work on {day}"],
                    "resources": [f"labor|crew|{crew}|8|{idle}"],
                },
            )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("120"), D("112")))
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-02-29"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["impossible date"],
                "resources": ["labor|crew|5|8|0"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("2027-02-29", payload.decode())
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("120"), D("112")))

        # 4. Cost position as of leap day.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-LEAP"],
                "as_of_date": ["2028-02-29"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["190000"],
                "commitments_subcontract": ["35000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("260000"))
        self.assertEqual(cost["forecast_final_cost"], D("250000"))
        self.assertEqual(cost["margin"], D("50000"))
        self.assertEqual(cost["commitments_headroom"], D("210000"))

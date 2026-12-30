"""Agreed five in one week across a DST spring-forward, through the screen.

Hand calculation first: same money as the agreed-five week (BOQ
300,000; materials 12,000 on site; purchase payable 15,000; claim 1
gross 52,000 net 44,200; claim 2 gross 9,000 cum 61,000 net 7,650;
cost forecast 270,000, margin 30,000, headroom 188,000; diary labor
96/80, equipment 16/12), dated Mon 2027-03-22 to Tue 2027-03-30 so
the week crosses the Sun 2027-03-28 spring-forward. Entered dates
are calendar dates: invoice 2027-03-26 + 14 days is due 2027-04-09,
the RFI due 2027-03-28 is overdue 0 as of that day and 1 the next,
and none of it moves when the server timezone is Cairo, London,
New York or Auckland. A datetime carrying an offset typed into a
date field is refused by name and stores nothing -- it is never
converted into a neighbouring calendar day.
"""

import json
import os
import time
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
from typing import cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
MEAS1 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,20,2027-03-25,axis-a,excavation\n"
    b"1,B,0,2027-03-25,axis-b,blocked by RFI\n"
    b"1,C,10,2027-03-25,axis-c,brickwork\n"
)
MEAS2 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"2,A,0,2027-03-30,axis-a,no work\n"
    b"2,B,30,2027-03-30,axis-b,concrete with installed material\n"
    b"2,C,0,2027-03-30,axis-c,no work\n"
)
MAT = {
    "reference": ["MAT-DST"],
    "name": ["rolls"],
    "boq_code": ["B"],
    "unit": ["roll"],
    "delivered_qty": ["60"],
    "installed_qty": ["0"],
    "unit_value": ["250"],
    "contract_pct": ["80"],
    "recorded_on": ["2027-03-25"],
}
ZONES = ("Africa/Cairo", "Europe/London", "America/New_York", "Pacific/Auckland")


@contextmanager
def server_timezone(name: str) -> Iterator[None]:
    previous = os.environ.get("TZ")
    os.environ["TZ"] = name
    time.tzset()
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = previous
        time.tzset()


class WeekFiveDstTest(unittest.TestCase):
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

    def test_five_across_dst_same_in_every_timezone(self) -> None:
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

        # 3. RFI due on the spring-forward day itself; submittal first.
        for ref, kind, blocked, due in (
            ("RFI-DST", "rfi", "B", "2027-03-28"),
            ("SUB-DST", "submittal", "C", "2027-03-26"),
        ):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-03-24"],
                    "due_date": [due],
                    "revision": [""],
                    "description": [ref],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-DST")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-03-25"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        # Due day is not overdue; the next calendar day is, in any zone.
        for zone in ZONES:
            with server_timezone(zone):
                self.assertEqual(self.store.temporary_works_totals(cid, as_of="2027-03-28")["overdue"], 0, zone)
                self.assertEqual(self.store.temporary_works_totals(cid, as_of="2027-03-29")["overdue"], 1, zone)

        # 5. Purchase: invoice Fri 2027-03-26, terms 14 days -> 2027-04-09.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-DST"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-03-24"],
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
            {"reference": ["DN-DST"], "delivered_on": ["2027-03-25"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-DST"],
                "invoiced_on": ["2027-03-26"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["260"],
            },
        )
        for zone in ZONES:
            with server_timezone(zone):
                match = self.store.purchase_match(po["id"])
                self.assertEqual(match["payable_total"], D("15000"), zone)
                self.assertEqual(match["invoices"][0]["due_on"], "2027-04-09", zone)

        # 1. Materials on site 12,000; an offset datetime is refused.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/materials",
            dict(MAT, recorded_on=["2027-03-25T23:30:00-05:00"]),
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("recorded_on", payload.decode())
        self.assertEqual(self.store.list_materials(cid), [])
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))

        claim1 = self.claim(cid, MEAS1, "2027-03-22", "2027-03-25")
        s1 = self.summary(claim1)
        self.assertEqual(s1["materials_current"], D("12000.00"))
        self.assertEqual(s1["gross_current"], D("52000.00"))
        self.assertEqual(s1["net_current"], D("44200.00"))

        # 2. Diary on the spring-forward Sunday; offset refused first.
        diary_form = {
            "diary_date": ["2027-03-28"],
            "weather": ["rain"],
            "stopped_hours": ["2"],
            "work_done": ["excavation and brickwork, concrete blocked"],
            "resources": ["labor|crew|12|8|16\nequipment|crane|2|8|4"],
        }
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary",
            dict(diary_form, diary_date=["2027-03-28T00:30:00+02:00"]),
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("diary_date", payload.decode())
        self.assertEqual(self.store.list_site_diary(cid), [])
        self.ok(f"/contracts/{cid}/site-diary", diary_form)
        diary = self.store.list_site_diary(cid)[0]
        self.assertEqual(diary["diary_date"], "2027-03-28")
        sheet_a = next(s for s in self.store.list_measurement_sheets(claim1) if s["item_code"] == "A")
        self.ok(f"/site-diary/{diary['id']}/link-measurement", {"measurement_sheet_id": [str(sheet_a["id"])]})
        self.ok(
            f"/contracts/{cid}/claim-events",
            {
                "number": ["EV-DST"],
                "title_ar": ["مطر"],
                "title_en": ["Rain"],
                "cause": ["weather"],
                "event_start": ["2027-03-28"],
                "event_end": ["2027-03-28"],
                "notice_date": ["2027-03-29"],
                "notice_reference": ["N-DST"],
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

        # 4. Cost position the day after the clock change.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-DST"],
                "as_of_date": ["2027-03-29"],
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

        # RFI answered Mon, 30 installed, B measured: no double count.
        rfi = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "RFI-DST")
        self.ok(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-03-29"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, installed_qty=["30"], reason=["installed in B work"]),
        )
        claim2 = self.claim(cid, MEAS2, "2027-03-26", "2027-03-30")
        s2 = self.summary(claim2)
        self.assertEqual(s2["materials_current"], D("-6000.00"))
        self.assertEqual(s2["gross_current"], D("9000.00"))
        self.assertEqual(s2["gross_cum"], D("61000.00"))
        self.assertEqual(s2["net_current"], D("7650.00"))

        # Whole week re-read under each server timezone: nothing moved.
        for zone in ZONES:
            with server_timezone(zone):
                self.assertEqual(self.store.purchase_match(po["id"])["invoices"][0]["due_on"], "2027-04-09", zone)
                self.assertEqual(self.store.temporary_works_totals(cid, as_of="2027-03-30")["overdue"], 0, zone)
                self.assertEqual(self.store.list_site_diary(cid)[0]["diary_date"], "2027-03-28", zone)
                self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"), zone)

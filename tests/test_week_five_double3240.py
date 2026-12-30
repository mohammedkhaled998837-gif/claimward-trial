"""Agreed five in one week, every form sent twice (refresh resend).

Hand calculation first (Decimal), same week as the five together:
BOQ 300,000; retention 5%, advance recovery 10% of gross. Purchase
80x250 ordered, 60 delivered, 70 invoiced at 260: payable
min(80,60,70)x250 = 15,000. Materials 60 delivered, 0 installed,
250, contract 80%: 12,000 on site. Claim 1 work 40,000 (B blocked
by the RFI) + materials 12,000 = gross 52,000, net 44,200. Diary
labor 12x8 idle 16 = 96/80, equipment 2x8 idle 4 = 16/12. Cost
actual 60,000 + to-complete 210,000 = forecast 270,000, margin
30,000; after claim 1 remaining 248,000, commitments 60,000,
headroom 188,000. RFI approved, 30 installed, B30 measured: claim 2
gross 9,000, cum 61,000, net 7,650.

Every create and action POST below is sent twice with the identical
body, as a browser refresh/back resend does. The second send must be
refused by name and store nothing: no register row, history line or
money amount may double, including correction forms resent after
they already applied.
"""

import json
import unittest
from decimal import Decimal
from typing import cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five3049 import MAT, MEAS1, MEAS2

D = Decimal
DIARY = {
    "diary_date": ["2027-01-05"],
    "weather": ["rain"],
    "stopped_hours": ["2"],
    "work_done": ["excavation and brickwork, concrete blocked"],
    "resources": ["labor|crew|12|8|16\nequipment|crane|2|8|4"],
}
COST = {
    "reference": ["CP-DOUBLE"],
    "as_of_date": ["2027-01-06"],
    "currency": ["جنيه مصري EGP"],
    "actual_cost": ["60000"],
    "cost_to_complete": ["210000"],
    "commitments_subcontract": ["45000"],
    "commitments_purchase": ["15000"],
    "commitments_other": ["0"],
}


class WeekFiveDoubleSubmitTest(unittest.TestCase):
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

    def twice(
        self,
        path: str,
        needle: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        status2, _, payload2, _ = self.post(path, form, files)
        self.assertEqual(status2, 400, payload2.decode())
        self.assertIn(needle, payload2.decode())
        return headers

    def summary(self, claim_id: int) -> dict[str, object]:
        claim = self.store.get_claim(claim_id)
        return cast("dict[str, object]", from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"])

    def claim(self, cid: int, meas: bytes, period_from: str, period_to: str, first: bool) -> int:
        headers = self.twice(
            f"/contracts/{cid}/claims",
            "claim period overlaps claim",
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
        self.twice(
            f"/claims/{claim_id}/import-measurements",
            "already imported",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", meas)},
        )
        self.twice(f"/claims/{claim_id}/submit", "The claim is not a draft", {"submitted_date": [period_to]})
        self.twice(f"/claims/{claim_id}/certify", "submit", {"certificate_date": [period_to]})
        return claim_id

    def test_five_week_every_form_twice(self) -> None:
        headers = self.twice("/contracts", "already exists", dict(CONTRACT_FORM))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(len(self.store.list_contracts()), 1)
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.twice(f"/contracts/{cid}/import-boq/confirm", "already applied", {"preview_id": [preview]})

        # 3. RFI blocks B.
        self.twice(
            f"/contracts/{cid}/temporary-works",
            "same reference twice refused",
            {
                "reference": ["RFI-DOUBLE"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["concrete detail"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(len(self.store.list_temporary_works(cid)), 1)
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # 5. Purchase three-way, payable 15,000 once.
        self.twice(
            f"/contracts/{cid}/purchase-orders",
            "same reference twice refused",
            {
                "reference": ["PO-DOUBLE"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.twice(
            f"/purchase-orders/{po['id']}/lines",
            "same line twice refused",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["80"], "unit_price": ["250"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.twice(
            f"/purchase-orders/{po['id']}/deliveries",
            "same reference twice refused",
            {"reference": ["DN-DOUBLE"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
        )
        self.twice(
            f"/purchase-orders/{po['id']}/invoices",
            "same reference twice refused",
            {
                "reference": ["INV-DOUBLE"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["260"],
            },
        )
        self.assertEqual(len(self.store.list_purchase_orders(cid)), 1)
        self.assertEqual(len(self.store.list_purchase_orders(cid)[0]["lines"]), 1)
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))

        # 1. Materials 12,000 on site once.
        self.twice(f"/contracts/{cid}/materials", "same reference twice refused", dict(MAT))
        self.assertEqual(len(self.store.list_materials(cid)), 1)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))

        # 2. Diary once: 96/80 labor, 16/12 equipment.
        self.twice(f"/contracts/{cid}/site-diary", "same date twice refused", dict(DIARY))
        self.assertEqual(len(self.store.list_site_diary(cid)), 1)
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))

        # 4. Cost position once.
        self.twice(f"/contracts/{cid}/cost-positions", "same reference twice refused", dict(COST))

        claim1 = self.claim(cid, MEAS1, "2027-01-04", "2027-01-05", first=True)
        self.assertEqual(len(self.store.list_claims(cid)), 1)
        s1 = self.summary(claim1)
        self.assertEqual(s1["gross_current"], D("52000.00"))
        self.assertEqual(s1["net_current"], D("44200.00"))
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["commitments_headroom"], D("188000"))

        # Diary links once each.
        diary = self.store.list_site_diary(cid)[0]
        sheet_a = next(s for s in self.store.list_measurement_sheets(claim1) if s["item_code"] == "A")
        self.twice(
            f"/site-diary/{diary['id']}/link-measurement",
            "already linked",
            {"measurement_sheet_id": [str(sheet_a["id"])]},
        )
        self.twice(
            f"/contracts/{cid}/claim-events",
            "same number twice refused",
            {
                "number": ["EV-DOUBLE"],
                "title_ar": ["مطر"],
                "title_en": ["Rain"],
                "cause": ["weather"],
                "event_start": ["2027-01-05"],
                "event_end": ["2027-01-05"],
                "notice_date": ["2027-01-06"],
                "notice_reference": ["N-DOUBLE"],
                "notice_window_days": [""],
                "eot_days_claimed": ["1"],
            },
        )
        event = self.store.list_claim_events(cid)[0]
        self.twice(
            f"/site-diary/{diary['id']}/link-delay",
            "already linked",
            {"delay_kind": ["claim_event"], "delay_id": [str(event["id"])]},
        )
        entry = self.store.list_site_diary(cid)[0]
        self.assertEqual(len(entry["measurement_links"]), 1)
        self.assertEqual(len(entry["delay_links"]), 1)

        # Corrections resent after applying: refused, history once.
        rfi = self.store.list_temporary_works(cid)[0]
        self.twice(
            f"/temporary-works/{rfi['id']}/decision",
            "already has decision",
            {"decision": ["approved"], "decision_date": ["2027-01-07"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        mat = self.store.list_materials(cid)[0]
        self.twice(
            f"/materials/{mat['id']}/correct",
            "already",
            dict(MAT, installed_qty=["30"], reason=["installed in B work"]),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        self.assertEqual(self.store.list_materials(cid)[0]["history"].count("corrected"), 1)
        self.twice(
            f"/site-diary/{diary['id']}/correct",
            "already",
            dict(DIARY, weather=["sun"], reason=["weather was sun"]),
        )
        self.assertEqual(self.store.list_site_diary(cid)[0]["history"].count("corrected"), 1)
        self.twice(
            f"/purchase-orders/{po['id']}/correct",
            "already",
            {"payment_terms_days": ["21"], "reason": ["terms agreed 21"]},
        )
        self.assertEqual(self.store.list_purchase_orders(cid)[0]["history"].count("terms corrected"), 1)
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))

        claim2 = self.claim(cid, MEAS2, "2027-01-06", "2027-01-09", first=False)
        self.assertEqual(len(self.store.list_claims(cid)), 2)
        s2 = self.summary(claim2)
        self.assertEqual(s2["materials_current"], D("-6000.00"))
        self.assertEqual(s2["gross_current"], D("9000.00"))
        self.assertEqual(s2["gross_cum"], D("61000.00"))
        self.assertEqual(s2["net_current"], D("7650.00"))

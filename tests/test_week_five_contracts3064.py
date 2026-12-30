"""Agreed five across two contracts in one week: no leak between them.

Hand calculation first (Decimal). Both contracts share BOQ codes,
references and dates. BOQ A100x1000+B200x500+C50x2000=300,000;
retention 5%, advance recovery 10% of gross.
Contract 1: RFI blocks B; purchase 80x250, delivered 60, invoiced
70x260, payable min(80,60,70)x250=15,000; materials 60 delivered,
0 installed, 250, 80% -> 12,000; claim work A20+C10=40,000, gross
52,000, net 44,200; diary labor 96/80, equipment 16/12; cost
remaining 248,000, final 270,000, margin 30,000, headroom 188,000.
Contract 2: RFI blocks C; purchase 40x100 delivered/invoiced 40,
payable 4,000; materials (40-10)x100x50%=1,500; claim work
A10+B20=20,000, gross 21,500, net 18,275; diary labor 40/40,
equipment 8/8; cost remaining 278,500, final 210,000, margin
90,000, headroom 268,500.
Isolation: approving contract 1's RFI must not unblock contract 2;
installing contract 1's material must not move contract 2's; a
diary in one contract must refuse measurement/delay links from the
other; each screen shows only its own contract's descriptions.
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


def meas(rows: str) -> bytes:
    return ("claim_no,item_code,quantity_current,measured_date,location,notes\n" + rows).encode()


class WeekFiveContractsTest(unittest.TestCase):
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
        status, _, payload, _ = cast("tuple[int, str, bytes, dict[str, str]]", self.app.handle("GET", path, {}, None))
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def contract(self, name: str) -> int:
        headers = self.ok("/contracts", dict(CONTRACT_FORM, name=[name]))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        return cid

    def claim(self, cid: int, rows: str) -> int:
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
            files={"measurements_file": ("meas.csv", meas(rows))},
        )
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-01-05"]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-01-05"]})
        return claim_id

    def summary(self, claim_id: int) -> dict[str, object]:
        claim = self.store.get_claim(claim_id)
        return cast("dict[str, object]", from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"])

    def five(self, cid: int, tag: str, blocked: str, po: tuple[str, str, str, str], mat: dict[str, list[str]]) -> int:
        # 3. RFI, same reference on both contracts, different blocked item.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-FIVE"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": [f"rfi-{tag}"],
                "third_party": ["not_required"],
                "blocked_items": [blocked],
            },
        )
        # 5. Purchase order, same reference, own supplier.
        qty, price, delivered, invoiced_price = po
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-FIVE"],
                "supplier": [f"supplier-{tag}"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        order = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{order['id']}/lines",
            {"description": [f"rolls-{tag}"], "unit": ["roll"], "qty_ordered": [qty], "unit_price": [price]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{order['id']}/deliveries",
            {"reference": ["DN-FIVE"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": [delivered]},
        )
        self.ok(
            f"/purchase-orders/{order['id']}/invoices",
            {
                "reference": ["INV-FIVE"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": [delivered if tag == "two" else "70"],
                f"price_{line_id}": [invoiced_price],
            },
        )
        # 1. Materials, same reference.
        self.ok(f"/contracts/{cid}/materials", mat)
        return int(order["id"])

    def diary(self, cid: int, tag: str, resources: str) -> int:
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": [f"weather-{tag}"],
                "stopped_hours": ["2"],
                "work_done": [f"work-{tag}"],
                "resources": [resources],
            },
        )
        return int(self.store.list_site_diary(cid)[0]["id"])

    def cost(self, cid: int, actual: str, to_complete: str, sub: str, purchase: str) -> None:
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-FIVE"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": [actual],
                "cost_to_complete": [to_complete],
                "commitments_subcontract": [sub],
                "commitments_purchase": [purchase],
                "commitments_other": ["0"],
            },
        )

    def test_five_two_contracts_no_leak(self) -> None:
        c1 = self.contract("Contract One")
        c2 = self.contract("Contract Two")
        mat1 = {
            "reference": ["MAT-FIVE"],
            "name": ["rolls-one"],
            "boq_code": ["B"],
            "unit": ["roll"],
            "delivered_qty": ["60"],
            "installed_qty": ["0"],
            "unit_value": ["250"],
            "contract_pct": ["80"],
            "recorded_on": ["2027-01-05"],
        }
        mat2 = {
            "reference": ["MAT-FIVE"],
            "name": ["rolls-two"],
            "boq_code": ["B"],
            "unit": ["roll"],
            "delivered_qty": ["40"],
            "installed_qty": ["10"],
            "unit_value": ["100"],
            "contract_pct": ["50"],
            "recorded_on": ["2027-01-05"],
        }
        po1 = self.five(c1, "one", "B", ("80", "250", "60", "260"), mat1)
        po2 = self.five(c2, "two", "C", ("40", "100", "40", "100"), mat2)
        self.assertEqual(self.store.blocked_boq_items(c1), ["B"])
        self.assertEqual(self.store.blocked_boq_items(c2), ["C"])
        self.assertEqual(self.store.purchase_match(po1)["payable_total"], D("15000"))
        self.assertEqual(self.store.purchase_match(po2)["payable_total"], D("4000"))
        self.assertEqual(self.store.materials_totals(c1)["claim_cum"], D("12000.00"))
        self.assertEqual(self.store.materials_totals(c2)["claim_cum"], D("1500.00"))

        claim1 = self.claim(c1, "1,A,20,2027-01-05,axis-a,x\n1,B,0,2027-01-05,axis-b,x\n1,C,10,2027-01-05,axis-c,x\n")
        claim2 = self.claim(c2, "1,A,10,2027-01-05,axis-a,x\n1,B,20,2027-01-05,axis-b,x\n1,C,0,2027-01-05,axis-c,x\n")
        s1, s2 = self.summary(claim1), self.summary(claim2)
        self.assertEqual((s1["gross_current"], s1["net_current"]), (D("52000.00"), D("44200.00")))
        self.assertEqual((s2["gross_current"], s2["net_current"]), (D("21500.00"), D("18275.00")))

        # 2. Diary, same date, own resources and links.
        d1 = self.diary(c1, "one", "labor|crew|12|8|16\nequipment|crane|2|8|4")
        d2 = self.diary(c2, "two", "labor|crew|5|8|0\nequipment|crane|1|8|0")
        sheet1 = next(s for s in self.store.list_measurement_sheets(claim1) if s["item_code"] == "A")
        sheet2 = next(s for s in self.store.list_measurement_sheets(claim2) if s["item_code"] == "A")
        self.ok(f"/site-diary/{d1}/link-measurement", {"measurement_sheet_id": [str(sheet1["id"])]})
        self.ok(f"/site-diary/{d2}/link-measurement", {"measurement_sheet_id": [str(sheet2["id"])]})
        for cid, tag in ((c1, "one"), (c2, "two")):
            self.ok(
                f"/contracts/{cid}/claim-events",
                {
                    "number": ["EV-FIVE"],
                    "title_ar": ["مطر"],
                    "title_en": [f"Rain-{tag}"],
                    "cause": ["weather"],
                    "event_start": ["2027-01-05"],
                    "event_end": ["2027-01-05"],
                    "notice_date": ["2027-01-06"],
                    "notice_reference": ["N-FIVE"],
                    "notice_window_days": [""],
                    "eot_days_claimed": ["1"],
                },
            )
        ev1 = self.store.list_claim_events(c1)[0]
        ev2 = self.store.list_claim_events(c2)[0]
        self.ok(f"/site-diary/{d1}/link-delay", {"delay_kind": ["claim_event"], "delay_id": [str(ev1["id"])]})
        self.ok(f"/site-diary/{d2}/link-delay", {"delay_kind": ["claim_event"], "delay_id": [str(ev2["id"])]})
        t1, t2 = self.store.site_diary_totals(c1), self.store.site_diary_totals(c2)
        self.assertEqual((t1["labor_gross"], t1["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((t2["labor_gross"], t2["labor_productive"]), (D("40"), D("40")))

        # Cross-contract links must be refused and record nothing.
        for path, form in (
            (f"/site-diary/{d2}/link-measurement", {"measurement_sheet_id": [str(sheet1["id"])]}),
            (f"/site-diary/{d2}/link-delay", {"delay_kind": ["claim_event"], "delay_id": [str(ev1["id"])]}),
            (f"/site-diary/{d1}/link-measurement", {"measurement_sheet_id": [str(sheet2["id"])]}),
            (f"/site-diary/{d1}/link-delay", {"delay_kind": ["claim_event"], "delay_id": [str(ev2["id"])]}),
        ):
            status, _, payload, _ = self.post(path, form)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_site_diary(c1)[0]["measurement_links"]), 1)
        self.assertEqual(len(self.store.list_site_diary(c2)[0]["measurement_links"]), 1)
        self.assertEqual(len(self.store.list_site_diary(c1)[0]["delay_links"]), 1)
        self.assertEqual(len(self.store.list_site_diary(c2)[0]["delay_links"]), 1)

        # 4. Cost position, same reference, own numbers.
        self.cost(c1, "60000", "210000", "45000", "15000")
        self.cost(c2, "10000", "200000", "6000", "4000")
        cost1, cost2 = self.store.cost_position_summary(c1), self.store.cost_position_summary(c2)
        self.assertEqual(
            (cost1["remaining_value"], cost1["forecast_final_cost"], cost1["margin"], cost1["commitments_headroom"]),
            (D("248000"), D("270000"), D("30000"), D("188000")),
        )
        self.assertEqual(
            (cost2["remaining_value"], cost2["forecast_final_cost"], cost2["margin"], cost2["commitments_headroom"]),
            (D("278500"), D("210000"), D("90000"), D("268500")),
        )

        # Approving contract 1's RFI and installing its material
        # must not move contract 2.
        rfi1 = self.store.list_temporary_works(c1)[0]
        self.ok(f"/temporary-works/{rfi1['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-01-07"]})
        self.assertEqual(self.store.blocked_boq_items(c1), [])
        self.assertEqual(self.store.blocked_boq_items(c2), ["C"])
        mat_row1 = self.store.list_materials(c1)[0]
        self.ok(f"/materials/{mat_row1['id']}/correct", dict(mat1, installed_qty=["30"], reason=["installed"]))
        self.assertEqual(self.store.materials_totals(c1)["claim_cum"], D("6000.00"))
        self.assertEqual(self.store.materials_totals(c2)["claim_cum"], D("1500.00"))
        self.assertEqual(self.store.purchase_match(po2)["payable_total"], D("4000"))

        # Screens show only their own contract.
        for cid, own, other in ((c1, "one", "two"), (c2, "two", "one")):
            for page in ("materials", "site-diary", "temporary-works", "purchase-orders"):
                body = self.get(f"/contracts/{cid}/{page}")
                self.assertIn(own, body, page)
                self.assertNotIn(f"-{other}", body, page)
            for page in ("materials.csv", "site-diary.csv"):
                body = self.get(f"/contracts/{cid}/{page}")
                self.assertIn(f"-{own}", body, page)
                self.assertNotIn(f"-{other}", body, page)

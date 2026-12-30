"""Agreed five on two contracts: archiving one freezes only that one.

Hand calculation first (Decimal). Both contracts share BOQ codes,
references and dates. BOQ A100x1000+B200x500+C50x2000=300,000;
retention 5%, advance recovery 10% of gross.
North: RFI blocks B; purchase 80x250, delivered 60, invoiced 70x260,
payable 60x250=15,000; materials 60x250x80%=12,000; claim work
A20+C10=40,000, gross 52,000, net 44,200; diary labor 96/80,
equipment 16/12; cost remaining 248,000, forecast 270,000, margin
30,000, headroom 188,000.
South: RFI blocks C; purchase 40x100 delivered/invoiced 40, payable
4,000; materials (40-10)x100x50%=1,500; claim work A10+B20=20,000,
gross 21,500, net 18,275; diary labor 40/40, equipment 8/8; cost
remaining 278,500, forecast 210,000, margin 90,000, headroom 268,500.
Archiving north refuses every write on its five and freezes its
figures, while south keeps working: materials installed 10->20 gives
1,000; its RFI approval clears the block; a second diary day gives
labor 80/72 and equipment 16/16; a second order adds 1,000 payable
(5,000 in all); claim 2 work B10 this period is 5,000 current plus materials
delta -500, gross 4,500, net 3,825; a new cost position forecasts
205,000 with margin 95,000, remaining 274,000, headroom 269,000.
Unarchiving north lets only north move again (materials 6,000, block
cleared); south figures stay where they were.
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


class WeekTwoContractsArchiveTest(unittest.TestCase):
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

    def refused(self, path: str, form: dict[str, list[str]]) -> None:
        status, _, payload, _ = self.post(path, form)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("archived", payload.decode())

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

    def claim(self, cid: int, no: int, rows: str, period: tuple[str, str]) -> int:
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": [period[0]],
                "period_to": [period[1]],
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
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": [period[1]]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": [period[1]]})
        return claim_id

    def summary(self, claim_id: int) -> dict[str, object]:
        claim = self.store.get_claim(claim_id)
        return cast("dict[str, object]", from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"])

    def order(
        self, cid: int, tag: str, ref: str, qty: str, price: str, delivered: str, invoiced: str, inv_price: str
    ) -> int:
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": [ref],
                "supplier": [f"supplier-{tag}"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        order = next(o for o in self.store.list_purchase_orders(cid) if o["reference"] == ref)
        self.ok(
            f"/purchase-orders/{order['id']}/lines",
            {"description": [f"rolls-{tag}"], "unit": ["roll"], "qty_ordered": [qty], "unit_price": [price]},
        )
        line_id = next(o for o in self.store.list_purchase_orders(cid) if o["reference"] == ref)["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{order['id']}/deliveries",
            {"reference": ["DN-WEEK"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": [delivered]},
        )
        self.ok(
            f"/purchase-orders/{order['id']}/invoices",
            {
                "reference": ["INV-WEEK"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": [invoiced],
                f"price_{line_id}": [inv_price],
            },
        )
        return int(order["id"])

    def diary(self, cid: int, tag: str, date: str, resources: str) -> None:
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": [date],
                "weather": [f"weather-{tag}"],
                "stopped_hours": ["2"],
                "work_done": [f"work-{tag}"],
                "resources": [resources],
            },
        )

    def cost(self, cid: int, ref: str, actual: str, to_complete: str, sub: str, purchase: str) -> None:
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": [ref],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": [actual],
                "cost_to_complete": [to_complete],
                "commitments_subcontract": [sub],
                "commitments_purchase": [purchase],
                "commitments_other": ["0"],
            },
        )

    def five(self, cid: int, tag: str, blocked: str, mat: dict[str, list[str]]) -> None:
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-WEEK"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": [f"rfi-{tag}"],
                "third_party": ["not_required"],
                "blocked_items": [blocked],
            },
        )
        self.ok(f"/contracts/{cid}/materials", mat)

    def payable(self, cid: int) -> Decimal:
        return sum(
            (self.store.purchase_match(int(o["id"]))["payable_total"] for o in self.store.list_purchase_orders(cid)),
            D("0"),
        )

    def test_archive_one_contract_other_keeps_working(self) -> None:
        north = self.contract("Contract North")
        south = self.contract("Contract South")
        mat_n = {
            "reference": ["MAT-WEEK"],
            "name": ["rolls-north"],
            "boq_code": ["B"],
            "unit": ["roll"],
            "delivered_qty": ["60"],
            "installed_qty": ["0"],
            "unit_value": ["250"],
            "contract_pct": ["80"],
            "recorded_on": ["2027-01-05"],
        }
        mat_s = {
            "reference": ["MAT-WEEK"],
            "name": ["rolls-south"],
            "boq_code": ["B"],
            "unit": ["roll"],
            "delivered_qty": ["40"],
            "installed_qty": ["10"],
            "unit_value": ["100"],
            "contract_pct": ["50"],
            "recorded_on": ["2027-01-05"],
        }
        self.five(north, "north", "B", mat_n)
        self.five(south, "south", "C", mat_s)
        po_n = self.order(north, "north", "PO-WEEK", "80", "250", "60", "70", "260")
        self.order(south, "south", "PO-WEEK", "40", "100", "40", "40", "100")
        self.diary(north, "north", "2027-01-05", "labor|crew|12|8|16\nequipment|crane|2|8|4")
        self.diary(south, "south", "2027-01-05", "labor|crew|5|8|0\nequipment|crane|1|8|0")
        claim_n = self.claim(
            north,
            1,
            "1,A,20,2027-01-05,axis-a,x\n1,B,0,2027-01-05,axis-b,x\n1,C,10,2027-01-05,axis-c,x\n",
            ("2027-01-04", "2027-01-05"),
        )
        claim_s = self.claim(
            south,
            1,
            "1,A,10,2027-01-05,axis-a,x\n1,B,20,2027-01-05,axis-b,x\n1,C,0,2027-01-05,axis-c,x\n",
            ("2027-01-04", "2027-01-05"),
        )
        self.cost(north, "CP-WEEK", "60000", "210000", "45000", "15000")
        self.cost(south, "CP-WEEK", "10000", "200000", "6000", "4000")

        s_n, s_s = self.summary(claim_n), self.summary(claim_s)
        self.assertEqual((s_n["gross_current"], s_n["net_current"]), (D("52000.00"), D("44200.00")))
        self.assertEqual((s_s["gross_current"], s_s["net_current"]), (D("21500.00"), D("18275.00")))
        self.assertEqual(self.store.blocked_boq_items(north), ["B"])
        self.assertEqual(self.store.blocked_boq_items(south), ["C"])
        self.assertEqual(self.payable(north), D("15000"))
        self.assertEqual(self.payable(south), D("4000"))
        self.assertEqual(self.store.materials_totals(north)["claim_cum"], D("12000.00"))
        self.assertEqual(self.store.materials_totals(south)["claim_cum"], D("1500.00"))
        cost_n = self.store.cost_position_summary(north)
        self.assertEqual(
            (
                cost_n["remaining_value"],
                cost_n["forecast_final_cost"],
                cost_n["margin"],
                cost_n["commitments_headroom"],
            ),
            (D("248000"), D("270000"), D("30000"), D("188000")),
        )

        # Archive north mid-week: every write on its five is refused.
        self.ok(f"/contracts/{north}/archive", {"archived": ["1"], "reason": ["paused by owner"]})
        mat_row_n = self.store.list_materials(north)[0]
        rfi_n = self.store.list_temporary_works(north)[0]
        line_n = self.store.list_purchase_orders(north)[0]["lines"][0]["id"]
        self.refused(f"/materials/{mat_row_n['id']}/correct", dict(mat_n, installed_qty=["30"], reason=["installed"]))
        self.refused(
            f"/temporary-works/{rfi_n['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-01-07"]}
        )
        self.refused(
            f"/purchase-orders/{po_n}/deliveries",
            {"reference": ["DN-2"], "delivered_on": ["2027-01-07"], f"qty_{line_n}": ["5"]},
        )
        for path, form in (
            (
                f"/contracts/{north}/site-diary",
                {
                    "diary_date": ["2027-01-06"],
                    "weather": ["weather-north"],
                    "stopped_hours": ["0"],
                    "work_done": ["work-north"],
                    "resources": ["labor|crew|12|8|0"],
                },
            ),
            (
                f"/contracts/{north}/cost-positions",
                {
                    "reference": ["CP-2"],
                    "as_of_date": ["2027-01-07"],
                    "currency": ["جنيه مصري EGP"],
                    "actual_cost": ["1"],
                    "cost_to_complete": ["1"],
                    "commitments_subcontract": ["0"],
                    "commitments_purchase": ["0"],
                    "commitments_other": ["0"],
                },
            ),
            (
                f"/contracts/{north}/claims",
                {
                    "period_from": ["2027-01-06"],
                    "period_to": ["2027-01-07"],
                    "delay_days": ["0"],
                    "retention_release": ["0"],
                    "advance_recovery": ["0"],
                    "is_final": ["no"],
                },
            ),
        ):
            self.refused(path, form)
        # North figures frozen.
        self.assertEqual(self.store.materials_totals(north)["claim_cum"], D("12000.00"))
        self.assertEqual(self.store.blocked_boq_items(north), ["B"])
        self.assertEqual(self.payable(north), D("15000"))
        t_n = self.store.site_diary_totals(north)
        self.assertEqual((t_n["labor_gross"], t_n["labor_productive"]), (D("96"), D("80")))
        self.assertEqual(self.store.cost_position_summary(north)["forecast_final_cost"], D("270000"))

        # South keeps working through claim 2.
        mat_row_s = self.store.list_materials(south)[0]
        self.ok(f"/materials/{mat_row_s['id']}/correct", dict(mat_s, installed_qty=["20"], reason=["installed"]))
        self.assertEqual(self.store.materials_totals(south)["claim_cum"], D("1000.00"))
        rfi_s = self.store.list_temporary_works(south)[0]
        self.ok(f"/temporary-works/{rfi_s['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-01-07"]})
        self.assertEqual(self.store.blocked_boq_items(south), [])
        self.diary(south, "south", "2027-01-06", "labor|crew|5|8|8\nequipment|crane|1|8|0")
        t_s = self.store.site_diary_totals(south)
        self.assertEqual((t_s["labor_gross"], t_s["labor_productive"]), (D("80"), D("72")))
        self.assertEqual((t_s["equipment_gross"], t_s["equipment_productive"]), (D("16"), D("16")))
        self.order(south, "south", "PO-WEEK-2", "10", "100", "10", "10", "100")
        self.assertEqual(self.payable(south), D("5000"))
        claim_s2 = self.claim(
            south,
            2,
            "2,A,0,2027-01-07,axis-a,x\n2,B,10,2027-01-07,axis-b,x\n2,C,0,2027-01-07,axis-c,x\n",
            ("2027-01-06", "2027-01-07"),
        )
        s_s2 = self.summary(claim_s2)
        self.assertEqual((s_s2["gross_current"], s_s2["net_current"]), (D("4500.00"), D("3825.00")))
        self.cost(south, "CP-WEEK-2", "25000", "180000", "4000", "1000")
        cost_s = self.store.cost_position_summary(south)
        self.assertEqual(
            (
                cost_s["remaining_value"],
                cost_s["forecast_final_cost"],
                cost_s["margin"],
                cost_s["commitments_headroom"],
            ),
            (D("274000"), D("205000"), D("95000"), D("269000")),
        )
        # North still frozen after south's week.
        self.assertEqual(self.store.materials_totals(north)["claim_cum"], D("12000.00"))
        self.assertEqual(self.payable(north), D("15000"))

        # Unarchive north: only north moves again.
        self.ok(f"/contracts/{north}/archive", {"archived": ["0"], "reason": ["owner resumed"]})
        self.ok(f"/materials/{mat_row_n['id']}/correct", dict(mat_n, installed_qty=["30"], reason=["installed"]))
        self.assertEqual(self.store.materials_totals(north)["claim_cum"], D("6000.00"))
        self.ok(f"/temporary-works/{rfi_n['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-01-08"]})
        self.assertEqual(self.store.blocked_boq_items(north), [])
        self.assertEqual(self.store.materials_totals(south)["claim_cum"], D("1000.00"))
        self.assertEqual(self.payable(south), D("5000"))
        self.assertEqual(self.store.cost_position_summary(south)["forecast_final_cost"], D("205000"))

        # Screens and exports show only their own contract.
        for cid, own, other in ((north, "north", "south"), (south, "south", "north")):
            for page in ("materials", "site-diary", "temporary-works", "purchase-orders"):
                body = self.get(f"/contracts/{cid}/{page}")
                self.assertIn(own, body, page)
                self.assertNotIn(f"-{other}", body, page)
            for page in ("materials.csv", "site-diary.csv"):
                body = self.get(f"/contracts/{cid}/{page}")
                self.assertIn(f"-{own}", body, page)
                self.assertNotIn(f"-{other}", body, page)


if __name__ == "__main__":
    unittest.main()

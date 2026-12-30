"""Agreed five in one week: find the needle among 55 records.

Hand calculation first (Decimal): BOQ 300,000. Each register gets
54 fillers plus a needle entered last; the first filler is then
cancelled, so totals count 54 standing and the cancelled record
stays listed and labelled. Nothing may be cut at 50 rows.
Materials fillers 10 delivered / 4 installed / unit 100 / 50% ->
on site 6, claim 300; needle 47/7/333/70% -> on site 40, claim
9,324. Standing totals: delivered 577, installed 219, on site 358,
claim 53x300+9,324 = 25,224.
Diary fillers labor 1x8 idle 1 (8/7), equipment 1x8 idle 2 (8/6),
stopped 0.5; needle labor 10x8 idle 5 (80/75), equipment 2x8 idle
3 (16/13), stopped 2.5. Standing 54 days: stopped 29, labor
504/446 idle 58, equipment 440/331 idle 109.
Register fillers approved; needle RFI awaiting, blocks B, due
2027-02-20, overdue as of 2027-02-24. Standing 54, approved 53,
awaiting 1, overdue 1, blocked B only.
Cost needle latest: actual 71,000 + to complete 193,000 = 264,000
forecast, margin 36,000, commitments 61,000, remaining 300,000,
headroom 239,000.
Purchase fillers 2x100 = 200; needle 90x275 = 24,750, 55 received
and invoiced at 275 -> payable 15,125, still 35, due 2027-01-08 +
14 entered days = 2027-01-22.
"""

import csv
import io
import unittest
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
FILLERS = 54


class WeekFiveSearchTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self, path: str, form: dict[str, list[str]] | None = None, files: Any = None
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)  # type: ignore[return-value]

    def ok(self, path: str, form: dict[str, list[str]] | None = None, files: Any = None) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def rows(self, path: str) -> list[dict[str, str]]:
        return list(csv.DictReader(io.StringIO(self.get(path))))

    def test_needle_findable_among_55_in_each_register(self) -> None:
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

        # Materials: 54 fillers, needle last, first filler cancelled.
        for i in range(FILLERS):
            self.ok(
                f"/contracts/{cid}/materials",
                {
                    "reference": [f"MAT-{i:02d}"],
                    "name": ["filler rolls"],
                    "boq_code": ["B"],
                    "unit": ["roll"],
                    "delivered_qty": ["10"],
                    "installed_qty": ["4"],
                    "unit_value": ["100"],
                    "contract_pct": ["50"],
                    "recorded_on": ["2027-01-05"],
                },
            )
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-NEEDLE"],
                "name": ["needle membrane"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["47"],
                "installed_qty": ["7"],
                "unit_value": ["333"],
                "contract_pct": ["70"],
                "recorded_on": ["2027-02-24"],
            },
        )
        first_mat = self.store.list_materials(cid)[0]
        self.ok(f"/materials/{first_mat['id']}/cancel", {"reason": ["duplicate delivery note"]})
        mat_screen = self.get(f"/contracts/{cid}/materials")
        self.assertEqual(mat_screen.count("MAT-"), FILLERS + 1)
        self.assertIn("MAT-NEEDLE", mat_screen)
        self.assertIn("25,224.00", mat_screen)
        mat_rows = self.rows(f"/contracts/{cid}/materials.csv")
        self.assertEqual(len(mat_rows), FILLERS + 1)
        needle_mat = next(r for r in mat_rows if r["reference"] == "MAT-NEEDLE")
        self.assertEqual(D(needle_mat["on_site_qty"]), D("40"))
        self.assertEqual(D(needle_mat["claim_cum"]), D("9324.00"))
        self.assertEqual(next(r for r in mat_rows if r["reference"] == "MAT-00")["status"], "cancelled")
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["standing"], 54)
        self.assertEqual(D(str(totals["delivered_qty"])), D("577"))
        self.assertEqual(D(str(totals["installed_qty"])), D("219"))
        self.assertEqual(D(str(totals["on_site_qty"])), D("358"))
        self.assertEqual(D(str(totals["claim_cum"])), D("25224.00"))

        # Diary: 54 filler days from 2027-01-01, needle on day 55.
        start = date(2027, 1, 1)
        for i in range(FILLERS):
            self.ok(
                f"/contracts/{cid}/site-diary",
                {
                    "diary_date": [(start + timedelta(days=i)).isoformat()],
                    "weather": ["clear"],
                    "stopped_hours": ["0.5"],
                    "work_done": ["filler work"],
                    "resources": ["labor|crew|1|8|1\nequipment|crane|1|8|2"],
                },
            )
        needle_day = (start + timedelta(days=FILLERS)).isoformat()
        self.assertEqual(needle_day, "2027-02-24")
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": [needle_day],
                "weather": ["needle-weather"],
                "stopped_hours": ["2.5"],
                "work_done": ["NEEDLE-DIARY pour"],
                "resources": ["labor|crew|10|8|5\nequipment|crane|2|8|3"],
            },
        )
        first_day = self.store.list_site_diary(cid)[0]
        self.ok(f"/site-diary/{first_day['id']}/cancel", {"reason": ["wrong site diary"]})
        diary_screen = self.get(f"/contracts/{cid}/site-diary")
        self.assertIn("NEEDLE-DIARY", diary_screen)
        self.assertIn("needle-weather", diary_screen)
        diary_rows = self.rows(f"/contracts/{cid}/site-diary.csv")
        self.assertEqual(len(diary_rows), (FILLERS + 1) * 2)
        needle_rows = [r for r in diary_rows if r["diary_date"] == needle_day]
        self.assertEqual(len(needle_rows), 2)
        self.assertTrue(all(r["status"] == "standing" for r in needle_rows))
        cancelled_rows = [r for r in diary_rows if r["diary_date"] == "2027-01-01"]
        self.assertTrue(all(r["status"] == "cancelled" for r in cancelled_rows))
        diary_totals = self.store.site_diary_totals(cid)
        self.assertEqual(diary_totals["days"], 54)
        self.assertEqual(D(str(diary_totals["stopped_hours"])), D("29"))
        self.assertEqual(D(str(diary_totals["labor_gross"])), D("504"))
        self.assertEqual(D(str(diary_totals["labor_productive"])), D("446"))
        self.assertEqual(D(str(diary_totals["labor_idle"])), D("58"))
        self.assertEqual(D(str(diary_totals["equipment_gross"])), D("440"))
        self.assertEqual(D(str(diary_totals["equipment_productive"])), D("331"))
        self.assertEqual(D(str(diary_totals["equipment_idle"])), D("109"))

        # RFI/submittals/drawings: 54 approved fillers, needle RFI.
        for i in range(FILLERS):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [f"SUB-{i:02d}"],
                    "kind": ["submittal"],
                    "submitted_date": ["2027-01-04"],
                    "due_date": ["2027-03-01"],
                    "revision": [""],
                    "description": ["filler submittal"],
                    "third_party": ["not_required"],
                    "blocked_items": [""],
                },
            )
        for row in self.store.list_temporary_works(cid):
            self.ok(
                f"/temporary-works/{row['id']}/decision",
                {"decision": ["approved"], "decision_date": ["2027-01-05"]},
            )
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-NEEDLE"],
                "kind": ["rfi"],
                "submitted_date": ["2027-02-18"],
                "due_date": ["2027-02-20"],
                "revision": [""],
                "description": ["needle beam depth"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        first_sub = self.store.list_temporary_works(cid)[0]
        self.ok(f"/temporary-works/{first_sub['id']}/cancel", {"reason": ["superseded submittal"]})
        register_screen = self.get(f"/contracts/{cid}/temporary-works?as_of=2027-02-24")
        self.assertIn("RFI-NEEDLE", register_screen)
        self.assertIn("SUB-00", register_screen)
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        register_totals = self.store.temporary_works_totals(cid, as_of="2027-02-24")
        self.assertEqual(register_totals["standing"], 54)
        self.assertEqual(register_totals["approved"], 53)
        self.assertEqual(register_totals["awaiting_pm"], 1)
        self.assertEqual(register_totals["overdue"], 1)
        register_rows = self.rows(f"/contracts/{cid}/temporary-works.csv")
        self.assertEqual(len(register_rows), FILLERS + 1)
        needle_rfi = next(r for r in register_rows if r["reference"] == "RFI-NEEDLE")
        self.assertEqual(needle_rfi["blocked_items"], "B")
        self.assertEqual(next(r for r in register_rows if r["reference"] == "SUB-00")["status"], "cancelled")

        # Cost positions: 54 fillers, needle latest, first cancelled.
        for i in range(FILLERS):
            self.ok(
                f"/contracts/{cid}/cost-positions",
                {
                    "reference": [f"CP-{i:02d}"],
                    "as_of_date": ["2027-01-06"],
                    "currency": ["جنيه مصري EGP"],
                    "actual_cost": ["1000"],
                    "cost_to_complete": ["2000"],
                    "commitments_subcontract": ["100"],
                    "commitments_purchase": ["100"],
                    "commitments_other": ["100"],
                },
            )
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-NEEDLE"],
                "as_of_date": ["2027-02-24"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["71000"],
                "cost_to_complete": ["193000"],
                "commitments_subcontract": ["41000"],
                "commitments_purchase": ["17000"],
                "commitments_other": ["3000"],
            },
        )
        first_cost = self.store.list_cost_positions(cid)[0]
        self.ok(f"/cost-positions/{first_cost['id']}/cancel", {"reason": ["wrong contract"]})
        cost_screen = self.get(f"/contracts/{cid}/cash-flow-forecasts")
        self.assertIn("CP-NEEDLE", cost_screen)
        self.assertIn("CP-00", cost_screen)
        for needle in ("264,000.00", "36,000.00", "61,000.00", "239,000.00"):
            self.assertIn(needle, cost_screen)
        summary = self.store.cost_position_summary(cid)
        self.assertEqual(summary["current"]["reference"], "CP-NEEDLE")
        self.assertEqual(D(str(summary["forecast_final_cost"])), D("264000"))
        self.assertEqual(D(str(summary["margin"])), D("36000"))
        self.assertEqual(D(str(summary["commitments_total"])), D("61000"))
        self.assertEqual(D(str(summary["remaining_value"])), D("300000"))
        self.assertEqual(D(str(summary["commitments_headroom"])), D("239000"))
        cost_rows = {r["field"]: r["amount"] for r in self.rows(f"/contracts/{cid}/cost-position.csv")}
        self.assertEqual(cost_rows["reference"], "CP-NEEDLE")

        # Purchase orders: 54 fillers, needle last, first cancelled.
        for i in range(FILLERS):
            self.ok(
                f"/contracts/{cid}/purchase-orders",
                {
                    "reference": [f"PO-{i:02d}"],
                    "supplier": ["filler supplier"],
                    "ordered_on": ["2027-01-06"],
                    "payment_terms_days": ["14"],
                },
            )
            filler = self.store.list_purchase_orders(cid)[-1]
            self.ok(
                f"/purchase-orders/{filler['id']}/lines",
                {"description": ["filler line"], "unit": ["roll"], "qty_ordered": ["2"], "unit_price": ["100"]},
            )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-NEEDLE"],
                "supplier": ["needle supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["14"],
            },
        )
        needle_po = self.store.list_purchase_orders(cid)[-1]
        self.ok(
            f"/purchase-orders/{needle_po['id']}/lines",
            {"description": ["needle rolls"], "unit": ["roll"], "qty_ordered": ["90"], "unit_price": ["275"]},
        )
        line_id = self.store.list_purchase_orders(cid)[-1]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{needle_po['id']}/deliveries",
            {"reference": ["DN-NEEDLE"], "delivered_on": ["2027-01-07"], f"qty_{line_id}": ["55"]},
        )
        self.ok(
            f"/purchase-orders/{needle_po['id']}/invoices",
            {
                "reference": ["INV-NEEDLE"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{line_id}": ["55"],
                f"price_{line_id}": ["275"],
            },
        )
        first_po = self.store.list_purchase_orders(cid)[0]
        self.ok(f"/purchase-orders/{first_po['id']}/cancel", {"reason": ["ordered twice"]})
        po_screen = self.get(f"/contracts/{cid}/purchase-orders")
        self.assertIn("PO-NEEDLE", po_screen)
        self.assertIn("PO-00", po_screen)
        for needle in ("24,750.00", "15,125.00", "2027-01-22"):
            self.assertIn(needle, po_screen)
        orders = self.store.list_purchase_orders(cid)
        self.assertEqual(len(orders), FILLERS + 1)
        self.assertEqual(orders[0]["status"], "cancelled")
        match = self.store.purchase_match(int(needle_po["id"]))
        self.assertEqual(D(str(match["po_total"])), D("24750"))
        self.assertEqual(D(str(match["payable_total"])), D("15125"))
        self.assertEqual(D(str(match["lines"][0]["still_to_deliver"])), D("35"))


if __name__ == "__main__":
    unittest.main()

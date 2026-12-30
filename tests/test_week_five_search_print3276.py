"""Agreed five in one week: find the needle, then print the screen.

Hand calculation first (Decimal): BOQ 300,000. Each register gets
14 fillers plus a needle entered last; the first filler is then
cancelled, so totals count 14 standing and the cancelled record
stays listed and labelled. Nothing may be cut from the list, so
browser find reaches the needle, and the same screen printed for
the consultant carries the needle and the totals, no navigation
or export links, no entry forms, and no record card split across
two printed pages.
Materials fillers 10 delivered / 4 installed / unit 100 / 50% ->
on site 6, claim 300; needle 47/7/333/70% -> on site 40, claim
9,324. Standing totals: delivered 177, installed 59, on site
118, claim 13x300+9,324 = 13,224.
Diary fillers labor 1x8 idle 1 (8/7), equipment 1x8 idle 2 (8/6),
stopped 0.5; needle labor 10x8 idle 5 (80/75), equipment 2x8 idle
3 (16/13), stopped 2.5. Standing 14 days: stopped 9, labor
184/166 idle 18, equipment 120/91 idle 29.
Register fillers approved; needle RFI awaiting, blocks B, due
2027-01-20, overdue as of 2027-01-24. Standing 14, approved 13,
awaiting 1, overdue 1, blocked B only.
Cost needle latest: actual 71,000 + to complete 193,000 = 264,000
forecast, margin 36,000, commitments 61,000, remaining 300,000,
headroom 239,000.
Purchase fillers 2x100 = 200; needle 90x275 = 24,750, 55 received
and invoiced at 275 -> payable 15,125, still 35, due 2027-01-08 +
14 entered days = 2027-01-22.
"""

import re
import unittest
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
FILLERS = 14


class WeekFiveSearchPrintTest(unittest.TestCase):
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

    def assert_printable(self, path: str, html: str, cid: int, entry_cards: list[str]) -> None:
        # Screen keeps its forms: correct/cancel/restore and entry
        # stay reachable without touching the database.
        self.assertIn("<form", html)
        # Print hides every form and every noprint block.
        self.assertRegex(html, r"@media print\{.*?form\{display:none\}")
        self.assertRegex(html, r"@media print\{.*?\.noprint\{display:none\}")
        # A record card or table row must not split across two
        # printed pages: the needle found on screen prints whole.
        self.assertRegex(
            html,
            r"(?s)@media print\{.*?\.card\{break-inside:avoid\}",
            f"record cards may split across printed pages on {path}",
        )
        self.assertRegex(
            html,
            r"(?s)@media print\{.*?tr\{break-inside:avoid\}",
            f"table rows may split across printed pages on {path}",
        )
        # The back-to-contract / export links are screen navigation,
        # not paper: the labelled nav landmark carrying them is
        # noprint whole.
        self.assertRegex(
            html,
            r"<nav class='noprint' aria-label='[^']+'><p><a href='/contracts/" + str(cid) + r"'>",
            f"navigation links would print on {path}",
        )
        for heading in entry_cards:
            self.assertRegex(
                html,
                r"class='card noprint'><h2>[^<]*" + re.escape(heading),
                f"entry card {heading!r} not noprint on {path}",
            )

    def test_needle_findable_and_printable_in_each_register(self) -> None:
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

        # Materials: 14 fillers, needle last, first filler cancelled.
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
                "recorded_on": ["2027-01-15"],
            },
        )
        first_mat = self.store.list_materials(cid)[0]
        self.ok(f"/materials/{first_mat['id']}/cancel", {"reason": ["duplicate delivery note"]})
        path = f"/contracts/{cid}/materials"
        screen = self.get(path)
        self.assertEqual(screen.count("MAT-"), FILLERS + 1)
        self.assertIn("MAT-NEEDLE", screen)
        self.assertIn("13,224.00", screen)
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["standing"], 14)
        self.assertEqual(D(str(totals["delivered_qty"])), D("177"))
        self.assertEqual(D(str(totals["installed_qty"])), D("59"))
        self.assertEqual(D(str(totals["on_site_qty"])), D("118"))
        self.assertEqual(D(str(totals["claim_cum"])), D("13224.00"))
        self.assert_printable(path, screen, cid, ["New material", "Import"])

        # Diary: 14 filler days from 2027-01-01, needle on day 15.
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
        self.assertEqual(needle_day, "2027-01-15")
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
        path = f"/contracts/{cid}/site-diary"
        screen = self.get(path)
        self.assertIn("NEEDLE-DIARY", screen)
        self.assertIn("needle-weather", screen)
        diary_totals = self.store.site_diary_totals(cid)
        self.assertEqual(diary_totals["days"], 14)
        self.assertEqual(D(str(diary_totals["stopped_hours"])), D("9"))
        self.assertEqual(D(str(diary_totals["labor_gross"])), D("184"))
        self.assertEqual(D(str(diary_totals["labor_productive"])), D("166"))
        self.assertEqual(D(str(diary_totals["labor_idle"])), D("18"))
        self.assertEqual(D(str(diary_totals["equipment_gross"])), D("120"))
        self.assertEqual(D(str(diary_totals["equipment_productive"])), D("91"))
        self.assertEqual(D(str(diary_totals["equipment_idle"])), D("29"))
        self.assert_printable(path, screen, cid, ["New diary day", "Import CSV"])

        # RFI/submittals/drawings: 14 approved fillers, needle RFI.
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
                "submitted_date": ["2027-01-15"],
                "due_date": ["2027-01-20"],
                "revision": [""],
                "description": ["needle beam depth"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        first_sub = self.store.list_temporary_works(cid)[0]
        self.ok(f"/temporary-works/{first_sub['id']}/cancel", {"reason": ["superseded submittal"]})
        path = f"/contracts/{cid}/temporary-works?as_of=2027-01-24"
        screen = self.get(path)
        self.assertIn("RFI-NEEDLE", screen)
        self.assertIn("SUB-00", screen)
        self.assertIn("Blocked BOQ items now: <strong class='num'>B</strong>", screen)
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        register_totals = self.store.temporary_works_totals(cid, as_of="2027-01-24")
        self.assertEqual(register_totals["standing"], 14)
        self.assertEqual(register_totals["approved"], 13)
        self.assertEqual(register_totals["awaiting_pm"], 1)
        self.assertEqual(register_totals["overdue"], 1)
        self.assert_printable(path, screen, cid, ["New submittal", "Import register CSV"])

        # Cost positions: 14 fillers, needle latest, first cancelled.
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
                "as_of_date": ["2027-01-15"],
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
        path = f"/contracts/{cid}/cash-flow-forecasts"
        screen = self.get(path)
        self.assertIn("CP-NEEDLE", screen)
        self.assertIn("CP-00", screen)
        for needle in ("264,000.00", "36,000.00", "61,000.00", "239,000.00"):
            self.assertIn(needle, screen)
        summary = self.store.cost_position_summary(cid)
        self.assertEqual(summary["current"]["reference"], "CP-NEEDLE")
        self.assertEqual(D(str(summary["forecast_final_cost"])), D("264000"))
        self.assertEqual(D(str(summary["margin"])), D("36000"))
        self.assertEqual(D(str(summary["commitments_total"])), D("61000"))
        self.assertEqual(D(str(summary["remaining_value"])), D("300000"))
        self.assertEqual(D(str(summary["commitments_headroom"])), D("239000"))
        self.assert_printable(path, screen, cid, ["New forecast"])

        # Purchase orders: 14 fillers, needle last, first cancelled.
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
        path = f"/contracts/{cid}/purchase-orders"
        screen = self.get(path)
        self.assertIn("PO-NEEDLE", screen)
        self.assertIn("PO-00", screen)
        for needle in ("24,750.00", "15,125.00", "2027-01-22"):
            self.assertIn(needle, screen)
        orders = self.store.list_purchase_orders(cid)
        self.assertEqual(len(orders), FILLERS + 1)
        self.assertEqual(orders[0]["status"], "cancelled")
        match = self.store.purchase_match(int(needle_po["id"]))
        self.assertEqual(D(str(match["po_total"])), D("24750"))
        self.assertEqual(D(str(match["payable_total"])), D("15125"))
        self.assertEqual(D(str(match["lines"][0]["still_to_deliver"])), D("35"))
        self.assert_printable(path, screen, cid, ["New purchase order"])


if __name__ == "__main__":
    unittest.main()

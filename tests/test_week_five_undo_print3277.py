"""Agreed five in one week: undo and restore, printed at each state.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
60, installed 0, unit 250, contract 80% -> in claim 60x250x80% =
12,000.00; cancelled 0.00; restored 12,000.00. Diary labor crew
12x8 idle 16 = 96 gross / 80 productive, equipment 2x8 idle 4 =
16/12; cancelled 0; restored same. RFI blocks B; approved frees B;
decision withdrawn blocks B again; RFI cancelled frees B; restored
blocks B. Cost actual 60,000 + to-complete 210,000 = 270,000
forecast, margin 30,000, commitments 60,000, remaining 300,000,
headroom 240,000; cancelled: no standing forecast on paper;
restored same figures. Purchase 80x250 = 20,000, delivered and
invoiced 60x250 = 15,000 payable, due 2027-01-07 + 14 days =
2027-01-21; invoice cancelled payable 0.00; restored 15,000.00.

Printed paper (forms hidden by @media print) must carry the
standing totals only: a cancelled record is named cancelled and
its money figure reads zero, so paper rows never contradict the
printed total. The screen keeps restore reachable throughout.
"""

import re
import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five_corrections import COST, MAT

D = Decimal


class WeekFiveUndoPrintTest(unittest.TestCase):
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
        return cast("tuple[int, str, bytes, dict[str, str]]", self.app.handle("POST", path, form, files))

    def ok(self, path: str, form: dict[str, list[str]] | None = None, files: Any = None) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def printed(self, path: str) -> str:
        html = self.get(path)
        self.assertRegex(html, r"@media print\{.*?form\{display:none\}")
        return re.sub(r"<form.*?</form>", "", html, flags=re.S)

    def test_five_undone_and_restored_print_standing_totals(self) -> None:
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

        self.ok(f"/contracts/{cid}/materials", dict(MAT, delivered_qty=["60"]))
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["rain"],
                "stopped_hours": ["2"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|12|8|16\nequipment|crane|2|8|4"],
            },
        )
        diary = self.store.list_site_diary(cid)[0]
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-UP"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["concrete grade"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        rfi = self.store.list_temporary_works(cid)[0]
        self.ok(f"/contracts/{cid}/cost-positions", dict(COST, actual_cost=["60000"]))
        cost = self.store.list_cost_positions(cid)[0]
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-UP"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-04"],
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
            {"reference": ["DN-UP"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-UP"],
                "invoiced_on": ["2027-01-07"],
                f"qty_{line_id}": ["60"],
                f"price_{line_id}": ["250"],
            },
        )
        invoice = self.store.purchase_match(po["id"])["invoices"][0]

        # Standing: printed totals match the hand calculation.
        self.assertIn("12,000.00", self.printed(f"/contracts/{cid}/materials"))
        diary_page = self.printed(f"/contracts/{cid}/site-diary")
        for needle in (">96<", ">80<", ">16<", ">12<"):
            self.assertIn(needle, diary_page)
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        cost_page = self.printed(f"/contracts/{cid}/cash-flow-forecasts")
        for needle in ("270,000.00", "30,000.00", "240,000.00"):
            self.assertIn(needle, cost_page)
        po_page = self.printed(f"/contracts/{cid}/purchase-orders")
        for needle in ("20,000.00", "15,000.00", "2027-01-21"):
            self.assertIn(needle, po_page)

        # RFI decision undo: approve, withdraw, B blocked again.
        self.ok(f"/temporary-works/{rfi['id']}/decision", {"decision": ["approved"], "decision_date": ["2027-01-05"]})
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        self.ok(f"/temporary-works/{rfi['id']}/withdraw-decision", {"reason": ["wrong RFI approved"]})
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # Undo every item from the screen.
        self.ok(f"/materials/{mat['id']}/cancel", {"reason": ["delivery counted twice"]})
        self.ok(f"/site-diary/{diary['id']}/cancel", {"reason": ["wrong day keyed"]})
        self.ok(f"/temporary-works/{rfi['id']}/cancel", {"reason": ["duplicate RFI"]})
        self.ok(f"/cost-positions/{cost['id']}/cancel", {"reason": ["wrong position"]})
        self.ok(f"/supplier-invoices/{invoice['id']}/cancel", {"reason": ["wrong invoice"]})

        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("0"))
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        self.assertIsNone(self.store.cost_position_summary(cid)["forecast_final_cost"])
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("0"))

        # Printed paper in the undone state: cancelled named, money
        # zero, no standing figure left to contradict the total.
        mat_page = self.printed(f"/contracts/{cid}/materials")
        self.assertIn("cancelled", mat_page)
        self.assertIn("In claim: <strong class='num'>0.00</strong>", mat_page)
        self.assertNotIn("12,000.00", mat_page)
        self.assertIn("cancelled", self.printed(f"/contracts/{cid}/site-diary"))
        rfi_page = self.printed(f"/contracts/{cid}/temporary-works?as_of=2027-01-07")
        self.assertIn("cancelled", rfi_page)
        cost_page = self.printed(f"/contracts/{cid}/cash-flow-forecasts")
        self.assertIn("cancelled", cost_page)
        self.assertNotIn("270,000.00", cost_page)
        po_page = self.printed(f"/contracts/{cid}/purchase-orders")
        self.assertIn("cancelled", po_page)
        self.assertIn("0.00", po_page)
        # Export agrees with paper: cancelled claim figure is zero,
        # so summing the column never counts a cancelled record.
        csv_text = self.get(f"/contracts/{cid}/materials.csv")
        self.assertIn(",0,cancelled", csv_text.replace("\r", ""))
        self.assertNotIn("12000", csv_text)
        # Screen (not paper) still offers restore for every item.
        for path in (
            f"/contracts/{cid}/materials",
            f"/contracts/{cid}/site-diary",
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07",
            f"/contracts/{cid}/cash-flow-forecasts",
            f"/contracts/{cid}/purchase-orders",
        ):
            self.assertIn("/restore", self.get(path), path)

        # Restore every item; standing figures return on paper.
        self.ok(f"/materials/{mat['id']}/restore", {"reason": ["delivery was real"]})
        self.ok(f"/site-diary/{diary['id']}/restore", {"reason": ["day was right"]})
        self.ok(f"/temporary-works/{rfi['id']}/restore", {"reason": ["not a duplicate"]})
        self.ok(f"/cost-positions/{cost['id']}/restore", {"reason": ["position stands"]})
        self.ok(f"/supplier-invoices/{invoice['id']}/restore", {"reason": ["invoice stands"]})

        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("96"))
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.assertEqual(self.store.cost_position_summary(cid)["forecast_final_cost"], D("270000.00"))
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000.00"))
        self.assertIn("12,000.00", self.printed(f"/contracts/{cid}/materials"))
        self.assertIn("270,000.00", self.printed(f"/contracts/{cid}/cash-flow-forecasts"))
        self.assertIn("15,000.00", self.printed(f"/contracts/{cid}/purchase-orders"))
        self.assertIn("12000", self.get(f"/contracts/{cid}/materials.csv"))


if __name__ == "__main__":
    unittest.main()

"""Agreed five in one week: purchase and cost exports round-trip.

Hand calculation first (Decimal): BOQ 300,000. Materials
delivered 60, installed 20, unit 500, contract 60% -> on site
40, claim cumulative 40x500x60% = 12,000.00. Diary labor
15x8 idle 10 = 120/110, equipment 4x8 idle 6 = 32/26.
Register RFI blocks B. Cost actual 110,000 + to complete
140,000 = 250,000 forecast, margin 50,000, commitments
30,000+20,000+10,000 = 60,000, remaining 300,000, headroom
240,000. Purchase rolls 60x500 = 30,000, received and
invoiced 45 -> payable 22,500, due 2027-01-08 + 10 entered
days = 2027-01-18; a second Arabic line, crates 10x250 =
2,500 undelivered, makes the order total 32,500.

Roundtrip 3388 brought the materials, diary and register
exports back in; purchase match.csv and cost-position.csv
were only read. Here the match statement imports unchanged
into a fresh order on a fresh contract -- both lines, Arabic
included, the invoice and totals sections never become lines,
and importing it a second time is refused with 0 imported so
the total never doubles. The cost export must carry the
commitments split, so the position re-entered from the export
alone reproduces the hand summary exactly.
"""

import csv
import io
from decimal import Decimal
from typing import Any

from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal

SPEC: dict[str, Any] = {
    "delivered": "60",
    "installed": "20",
    "unit_value": "500",
    "contract_pct": "60",
    "resources": "labor|crew|15|8|10\nequipment|crane|4|8|6",
    "blocked": "B",
    "actual": "110000",
    "to_complete": "140000",
    "commit_sub": "30000",
    "commit_po": "20000",
    "commit_other": "10000",
    "po_qty": "60",
    "po_price": "500",
    "po_received": "45",
}


class WeekFiveRoundtrip2Test(WeekFivePdfNameTest):
    def export_bytes(self, path: str) -> bytes:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode("utf-8-sig"))
        return payload

    def fresh_contract(self, name: str) -> int:
        form = dict(CONTRACT_FORM)
        form["name"] = [name]
        headers = self.ok("/contracts", form)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        return cid

    def test_purchase_and_cost_exports_round_trip(self) -> None:
        cid = self.contract_week("عقد الجولة الثانية", "RT2", SPEC)
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["صناديق"],
                "unit": ["صندوق"],
                "qty_ordered": ["10"],
                "unit_price": ["250"],
            },
        )

        # Hand totals on the first contract before export.
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))
        diary = self.store.site_diary_totals(cid)
        self.assertEqual((diary["labor_gross"], diary["labor_productive"]), (D("120"), D("110")))
        self.assertEqual((diary["equipment_gross"], diary["equipment_productive"]), (D("32"), D("26")))
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("32500.00"))
        self.assertEqual(match["payable_total"], D("22500.00"))
        self.assertEqual(match["invoices"][0]["due_on"], "2027-01-18")

        match_csv = self.export_bytes(f"/purchase-orders/{po['id']}/match.csv")
        cost_csv = self.export_bytes(f"/contracts/{cid}/cost-position.csv")
        cost_rows = {r["field"]: r for r in csv.DictReader(io.StringIO(cost_csv.decode("utf-8-sig")))}

        # The cost export carries the split, not only the total.
        self.assertEqual(D(cost_rows["commitments_subcontract"]["amount"]), D("30000"))
        self.assertEqual(D(cost_rows["commitments_purchase"]["amount"]), D("20000"))
        self.assertEqual(D(cost_rows["commitments_other"]["amount"]), D("10000"))
        self.assertEqual(D(cost_rows["commitments_total"]["amount"]), D("60000"))

        # Fresh contract and order: the match statement comes
        # back in unchanged through the screen import.
        cid2 = self.fresh_contract("عقد الجولة الثاني ب")
        self.ok(
            f"/contracts/{cid2}/purchase-orders",
            {
                "reference": ["PO-RT2-B"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["10"],
            },
        )
        po2 = self.store.list_purchase_orders(cid2)[0]
        self.ok(
            f"/purchase-orders/{po2['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files={"lines_file": ("match.csv", match_csv)},
        )
        match2 = self.store.purchase_match(po2["id"])
        lines2 = {row["description"]: row for row in match2["lines"]}
        self.assertEqual(set(lines2), {"rolls", "صناديق"})
        self.assertEqual(D(lines2["rolls"]["qty_ordered_dec"]), D("60"))
        self.assertEqual(D(lines2["rolls"]["unit_price_dec"]), D("500"))
        self.assertEqual(D(lines2["صناديق"]["qty_ordered_dec"]), D("10"))
        self.assertEqual(D(lines2["صناديق"]["unit_price_dec"]), D("250"))
        self.assertEqual(match2["po_total"], D("32500.00"))

        # The same file again is refused, never doubled.
        status, _, payload, _ = self.post(
            f"/purchase-orders/{po2['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files={"lines_file": ("match.csv", match_csv)},
        )
        self.assertIn("0 imported", payload.decode())
        self.assertEqual(self.store.purchase_match(po2["id"])["po_total"], D("32500.00"))

        # Same delivery and invoice on the re-imported lines:
        # same payable and due date as the hand calculation.
        rolls_id = lines2["rolls"]["id"]
        self.ok(
            f"/purchase-orders/{po2['id']}/deliveries",
            {
                "reference": ["DN-RT2-B"],
                "delivered_on": ["2027-01-07"],
                f"qty_{rolls_id}": ["45"],
            },
        )
        self.ok(
            f"/purchase-orders/{po2['id']}/invoices",
            {
                "reference": ["INV-RT2-B"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{rolls_id}": ["45"],
                f"price_{rolls_id}": ["500"],
            },
        )
        match2 = self.store.purchase_match(po2["id"])
        self.assertEqual(match2["payable_total"], D("22500.00"))
        self.assertEqual(match2["invoices"][0]["due_on"], "2027-01-18")

        # Cost position re-entered from the export alone.
        self.ok(
            f"/contracts/{cid2}/cost-positions",
            {
                "reference": [cost_rows["reference"]["amount"]],
                "as_of_date": [cost_rows["as_of_date"]["amount"]],
                "currency": [cost_rows["reference"]["currency"]],
                "actual_cost": [cost_rows["actual_cost"]["amount"]],
                "cost_to_complete": [cost_rows["cost_to_complete"]["amount"]],
                "commitments_subcontract": [cost_rows["commitments_subcontract"]["amount"]],
                "commitments_purchase": [cost_rows["commitments_purchase"]["amount"]],
                "commitments_other": [cost_rows["commitments_other"]["amount"]],
            },
        )
        summary = self.store.cost_position_summary(cid2)
        self.assertEqual(summary["forecast_final_cost"], D("250000.00"))
        self.assertEqual(summary["margin"], D("50000.00"))
        self.assertEqual(summary["commitments_total"], D("60000.00"))
        self.assertEqual(summary["commitments_headroom"], D("240000.00"))


if __name__ == "__main__":
    import unittest

    unittest.main()

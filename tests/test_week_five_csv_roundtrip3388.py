"""Agreed five in one week: exported CSV comes back in unchanged.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
45, installed 15, unit 400, contract 70% -> on site 30, claim
cumulative 30x400x70% = 8,400.00; a cancelled material
10x1,000x100% = 10,000 stays out of every total. Diary labor
12x8 idle 12 = 96/84, equipment 3x8 idle 4 = 24/20; a cancelled
day labor 5x8 = 40 stays out. Register RFI blocks B, the approved
submittal blocks nothing, a cancelled RFI blocking C stays out.
Cost actual 90,000 + to complete 160,000 = 250,000 forecast,
margin 50,000, commitments 25,000+10,000+5,000 = 40,000,
remaining 300,000, headroom 260,000. Purchase 50x600 = 30,000;
30 received and invoiced at 600 -> payable 18,000, due invoice
2027-01-08 + 10 entered days = 2027-01-18.

The contractor exports the screens' CSV files, edits them in
Excel, and imports them back -- here into a fresh contract with
the same BOQ, so nothing is a duplicate. The three importable
exports (materials, site diary, register) must round-trip:
totals, cancelled statuses and the register decision survive, so
a cancelled record never resurrects as standing money and an
approved submittal never blocks again. Cost-position and
purchase-match CSVs are reports with no import; their figures
must match the hand calculation.
"""

import csv
import io
from decimal import Decimal
from typing import Any

from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five_pdf_name3322 import WeekFivePdfNameTest

D = Decimal

SPEC: dict[str, Any] = {
    "delivered": "45",
    "installed": "15",
    "unit_value": "400",
    "contract_pct": "70",
    "resources": "labor|crew|12|8|12\nequipment|crane|3|8|4",
    "blocked": "B",
    "actual": "90000",
    "to_complete": "160000",
    "commit_sub": "25000",
    "commit_po": "10000",
    "commit_other": "5000",
    "po_qty": "50",
    "po_price": "600",
    "po_received": "30",
}


class WeekFiveCsvRoundtripTest(WeekFivePdfNameTest):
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

    def test_exported_csv_round_trips_into_fresh_contract(self) -> None:
        cid = self.contract_week("عقد الجولة", "RT", SPEC)

        # A cancelled record on each importable screen, entered and
        # cancelled from the screen, worth real money/hours/blocks
        # if it ever resurrects.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-RT-X"],
                "name": ["cancelled rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["10"],
                "installed_qty": ["0"],
                "unit_value": ["1000"],
                "contract_pct": ["100"],
                "recorded_on": ["2027-01-05"],
            },
        )
        mat_x = next(r for r in self.store.list_materials(cid) if r["reference"] == "MAT-RT-X")
        self.ok(f"/materials/{mat_x['id']}/cancel", {"reason": ["counted twice"]})
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-06"],
                "weather": ["rain"],
                "stopped_hours": ["0"],
                "work_done": ["wrong day"],
                "resources": ["labor|crew|5|8|0"],
            },
        )
        diary_x = next(r for r in self.store.list_site_diary(cid) if r["diary_date"] == "2027-01-06")
        self.ok(f"/site-diary/{diary_x['id']}/cancel", {"reason": ["wrong day"]})
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-RT-X"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["duplicate question"],
                "third_party": ["not_required"],
                "blocked_items": ["C"],
            },
        )
        rfi_x = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "RFI-RT-X")
        self.ok(f"/temporary-works/{rfi_x['id']}/cancel", {"reason": ["duplicate"]})

        # Hand totals on the first contract before export.
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("8400.00"))
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # Cost and purchase reports match the hand calculation.
        cost_rows = {
            r["field"]: r["amount"]
            for r in csv.DictReader(
                io.StringIO(self.export_bytes(f"/contracts/{cid}/cost-position.csv").decode("utf-8-sig"))
            )
        }
        self.assertEqual(D(cost_rows["forecast_final_cost"]), D("250000"))
        self.assertEqual(D(cost_rows["margin"]), D("50000"))
        self.assertEqual(D(cost_rows["commitments_total"]), D("40000"))
        self.assertEqual(D(cost_rows["commitments_headroom"]), D("260000"))
        po = self.store.list_purchase_orders(cid)[0]
        match = list(
            csv.reader(io.StringIO(self.export_bytes(f"/purchase-orders/{po['id']}/match.csv").decode("utf-8-sig")))
        )
        totals = next(r for r in match if r and r[0] == "totals")
        self.assertEqual((D(totals[4]), D(totals[5]), D(totals[6])), (D("18000"), D("18000"), D("0")))
        self.assertIn(["po_total", "30000.00"], match)

        # Export the three importable screens and import the files
        # unchanged into a fresh contract with the same BOQ.
        exports = {
            "materials": self.export_bytes(f"/contracts/{cid}/materials.csv"),
            "site-diary": self.export_bytes(f"/contracts/{cid}/site-diary.csv"),
            "temporary-works": self.export_bytes(f"/contracts/{cid}/temporary-works.csv"),
        }
        cid2 = self.fresh_contract("عقد الجولة الثاني")
        self.ok(
            f"/contracts/{cid2}/materials/import",
            {"encoding": ["utf-8"]},
            files={"materials_file": ("materials.csv", exports["materials"])},
        )
        status, _, payload, _ = self.post(
            f"/contracts/{cid2}/site-diary/import",
            {"encoding": ["utf-8"]},
            files={"diary_file": ("site-diary.csv", exports["site-diary"])},
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("2 imported", payload.decode())
        self.ok(
            f"/contracts/{cid2}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("temporary-works.csv", exports["temporary-works"])},
        )

        # Same hand totals on the second contract: the cancelled
        # material's 10,000 and the cancelled day's 40 hours stay
        # out, and only B is blocked.
        self.assertEqual(self.store.materials_totals(cid2)["claim_cum"], D("8400.00"))
        diary_totals = self.store.site_diary_totals(cid2)
        self.assertEqual(diary_totals["days"], 1)
        self.assertEqual(diary_totals["labor_gross"], D("96"))
        self.assertEqual(diary_totals["labor_productive"], D("84"))
        self.assertEqual(diary_totals["equipment_gross"], D("24"))
        self.assertEqual(diary_totals["equipment_productive"], D("20"))
        self.assertEqual(self.store.blocked_boq_items(cid2), ["B"])

        # Statuses and the decision themselves survived the trip.
        mats = {r["reference"]: r["status"] for r in self.store.list_materials(cid2)}
        self.assertEqual(mats, {"MAT-RT": "standing", "MAT-RT-X": "cancelled"})
        days = {r["diary_date"]: r["status"] for r in self.store.list_site_diary(cid2)}
        self.assertEqual(days, {"2027-01-05": "standing", "2027-01-06": "cancelled"})
        register = {r["reference"]: r for r in self.store.list_temporary_works(cid2)}
        self.assertEqual(register["RFI-RT"]["status"], "standing")
        self.assertEqual(register["RFI-RT-X"]["status"], "cancelled")
        self.assertEqual(register["SUB-RT"]["decision"], "approved")
        self.assertEqual(register["SUB-RT"]["decision_date"], "2027-01-05")


if __name__ == "__main__":
    import unittest

    unittest.main()

"""Agreed five in one week: every export matches its screen.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
47, installed 7, unit 333, contract 70% -> on site 40, claim cum
40x333x70% = 9,324.00. Diary labor 9x7.5 idle 6 = 67.5/61.5,
equipment 3x6 idle 4.5 = 18/13.5. RFI blocks B; the submittal is
approved and blocks nothing. Cost actual 71,000 + to complete
193,000 = 264,000 forecast, margin 36,000, commitments 61,000,
remaining 300,000, headroom 239,000. Purchase 90x275 = 24,750;
55 received and invoiced at 275 -> payable 15,125, still to
deliver 35, due invoice 2027-01-08 + 14 entered days = 2027-01-22.
Formula-like names must export escaped, never live.
"""

import csv
import io
import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveExportsTest(unittest.TestCase):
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

    def test_five_exports_match_screens_and_escape_formulas(self) -> None:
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

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-EXP"],
                "name": ["=rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["47"],
                "installed_qty": ["7"],
                "unit_value": ["333"],
                "contract_pct": ["70"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["1.5"],
                "work_done": ["=excavation"],
                "resources": ["labor|=crew|9|7.5|6\nequipment|=crane|3|6|4.5"],
            },
        )
        for ref, kind, blocked in (("RFI-EXP", "rfi", "B"), ("SUB-EXP", "submittal", "C")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-01-04"],
                    "due_date": ["2027-01-06"],
                    "revision": [""],
                    "description": ["=beam depth"],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-EXP")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["=CP-EXP"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["71000"],
                "cost_to_complete": ["193000"],
                "commitments_subcontract": ["41000"],
                "commitments_purchase": ["17000"],
                "commitments_other": ["3000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-EXP"],
                "supplier": ["=supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["=rolls"], "unit": ["roll"], "qty_ordered": ["90"], "unit_price": ["275"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-EXP"], "delivered_on": ["2027-01-07"], f"qty_{line_id}": ["55"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["=INV-EXP"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{line_id}": ["55"],
                f"price_{line_id}": ["275"],
            },
        )

        # Screens carry the hand-calculated totals.
        self.assertIn("9,324.00", self.get(f"/contracts/{cid}/materials"))
        diary_screen = self.get(f"/contracts/{cid}/site-diary")
        for needle in (">67.5<", ">61.5<", ">18<", ">13.5<"):
            self.assertIn(needle, diary_screen)
        self.assertIn("RFI-EXP", self.get(f"/contracts/{cid}/temporary-works?as_of=2027-01-07"))
        cost_screen = self.get(f"/contracts/{cid}/cash-flow-forecasts")
        for needle in ("264,000.00", "36,000.00", "61,000.00", "239,000.00"):
            self.assertIn(needle, cost_screen)
        po_screen = self.get(f"/contracts/{cid}/purchase-orders")
        for needle in ("24,750.00", "15,125.00", "2027-01-22"):
            self.assertIn(needle, po_screen)

        # Exports: same numbers, parsed, formula text escaped.
        mat = self.rows(f"/contracts/{cid}/materials.csv")
        self.assertEqual(len(mat), 1)
        self.assertEqual(mat[0]["name"], "'=rolls")
        self.assertEqual(D(mat[0]["on_site_qty"]), D("40"))
        self.assertEqual(D(mat[0]["claim_cum"]), D("9324.00"))

        diary = {r["resource_kind"]: r for r in self.rows(f"/contracts/{cid}/site-diary.csv")}
        self.assertEqual(diary["labor"]["resource_name"], "'=crew")
        self.assertEqual(diary["labor"]["work_done"], "'=excavation")
        self.assertEqual(D(diary["labor"]["gross_hours"]), D("67.5"))
        self.assertEqual(D(diary["labor"]["productive_hours"]), D("61.5"))
        self.assertEqual(diary["equipment"]["resource_name"], "'=crane")
        self.assertEqual(D(diary["equipment"]["gross_hours"]), D("18"))
        self.assertEqual(D(diary["equipment"]["productive_hours"]), D("13.5"))

        register = {r["reference"]: r for r in self.rows(f"/contracts/{cid}/temporary-works.csv")}
        self.assertEqual(register["RFI-EXP"]["description"], "'=beam depth")
        self.assertEqual(register["RFI-EXP"]["blocked_items"], "B")
        self.assertEqual(register["SUB-EXP"]["decision"], "approved")

        cost = {r["field"]: r["amount"] for r in self.rows(f"/contracts/{cid}/cost-position.csv")}
        self.assertEqual(D(cost["forecast_final_cost"]), D("264000"))
        self.assertEqual(D(cost["margin"]), D("36000"))
        self.assertEqual(D(cost["commitments_total"]), D("61000"))
        self.assertEqual(D(cost["remaining_value"]), D("300000"))
        self.assertEqual(D(cost["commitments_headroom"]), D("239000"))
        self.assertEqual(cost["reference"], "'=CP-EXP")

        match_text = self.get(f"/purchase-orders/{po['id']}/match.csv")
        match_rows = list(csv.reader(io.StringIO(match_text)))
        line = match_rows[1]
        self.assertEqual(line[1], "'=supplier")
        self.assertEqual(line[2], "'=rolls")
        self.assertEqual(D(line[4]), D("90"))
        self.assertEqual(D(line[6]), D("55"))  # received
        self.assertEqual(D(line[7]), D("55"))  # invoiced
        self.assertEqual(D(line[8]), D("35"))  # still to deliver
        invoice = next(r for r in match_rows if r and r[0] == "'=INV-EXP")
        self.assertEqual(invoice[2], "2027-01-22")  # due, as on screen
        self.assertEqual(D(invoice[5]), D("15125"))  # payable
        totals = next(r for r in match_rows if r and r[0] == "totals")
        self.assertEqual(D(totals[5]), D("15125"))


if __name__ == "__main__":
    unittest.main()

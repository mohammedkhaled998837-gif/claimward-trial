"""Agreed five in one week: CSV import pickers offer CSV only.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000. Purchase order 80x400=32,000, delivered 60, invoiced
70 at 420; payable min(80,60,70)x400=24,000, not payable 5,400.
Materials delivered 60, installed 20, unit 400, contract 50% ->
on site 40, claim cum 8,000. Diary labor 10x8 idle 8 = 80/72,
equipment 3x8 idle 6 = 24/18, stopped 1. RFI blocks C; submittal
blocks A until approved, then blocked is C only. Cost actual
90,000 + to-complete 150,000 = 240,000 forecast, margin 60,000,
commitments 55,000, remaining 300,000, headroom 245,000.

Defect: the four CSV import file inputs on these screens carry
no accept attribute, so the file picker offers every file for an
import that reads CSV only (BOQ/measurement imports already
declare accept). Cost to complete has no import.
"""

import re
import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
INPUT = re.compile(r"<input[^>]*name='([^']+)'[^>]*>")


class WeekFiveScreen3520Test(unittest.TestCase):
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

    def page(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_csv_import_pickers_offer_csv_only(self) -> None:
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

        # 5. Purchase three-way.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-3520"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-03-01"],
                "payment_terms_days": ["21"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["80"], "unit_price": ["400"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3520"], "delivered_on": ["2027-03-02"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3520"],
                "invoiced_on": ["2027-03-03"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["420"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("32000"))
        self.assertEqual(match["payable_total"], D("24000"))
        self.assertEqual(match["not_payable_total"], D("5400"))

        # 1. Materials on site.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3520"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["60"],
                "installed_qty": ["20"],
                "unit_value": ["400"],
                "contract_pct": ["50"],
                "recorded_on": ["2027-03-02"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("8000.00"))

        # 2. Site diary.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-03-02"],
                "weather": ["clear"],
                "stopped_hours": ["1"],
                "work_done": ["brickwork"],
                "resources": ["labor|crew|10|8|8\nequipment|crane|3|8|6"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("80"), D("72")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("24"), D("18")))

        # 3. Register blocks A; submittal approved unblocks B.
        for ref, kind, blocked in (("RFI-3520", "rfi", "C"), ("SUB-3520", "submittal", "A")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-03-01"],
                    "due_date": ["2027-03-05"],
                    "revision": [""],
                    "description": [ref],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["A", "C"])
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-3520")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-03-03"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["C"])

        # 4. Cost to complete.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3520"],
                "as_of_date": ["2027-03-03"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["90000"],
                "cost_to_complete": ["150000"],
                "commitments_subcontract": ["32000"],
                "commitments_purchase": ["20000"],
                "commitments_other": ["3000"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("240000"))
        self.assertEqual(cost["margin"], D("60000"))
        self.assertEqual(cost["commitments_headroom"], D("245000"))

        # Every CSV import file input on the five screens declares
        # accept for CSV only; cost to complete has no import.
        expected = {
            "materials": "materials_file",
            "site-diary": "diary_file",
            "temporary-works": "register_file",
            "cash-flow-forecasts": None,
            "purchase-orders": "lines_file",
        }
        for screen, field in expected.items():
            html = self.page(f"/contracts/{cid}/{screen}")
            files = [(m.group(1), m.group(0)) for m in INPUT.finditer(html) if "type='file'" in m.group(0)]
            if field is None:
                self.assertEqual(files, [], f"{screen}: unexpected file input")
                continue
            self.assertEqual([name for name, _ in files], [field], screen)
            tag = files[0][1]
            self.assertIn("accept='.csv,text/csv'", tag, f"{screen}: {tag}")


if __name__ == "__main__":
    unittest.main()

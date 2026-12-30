"""Agreed five in one week: numeric fields open a numeric keyboard.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000. Purchase order 50x400=20,000, delivered 40, invoiced
45 at 420; payable min(50,40,45)x400=16,000, not payable 2,900.
Materials delivered 40, installed 10, unit 400, contract 60% ->
on site 30, claim cum 7,200. Diary labor 10x8 idle 8 = 80/72,
equipment 1x8 idle 2 = 8/6, stopped 1.5. RFI blocks B; submittal
blocks C until approved, then blocked is B only. Cost actual
70,000 + to-complete 185,000 = 255,000 forecast, margin 45,000,
commitments 70,000, remaining 300,000, headroom 230,000.

Defect: the numeric inputs on these five screens carry no
inputmode, so a phone opens the letter keyboard for quantities,
prices, percents, hours and costs, unlike the claim screens.
"""

import re
import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
NUMERIC = re.compile(r"(qty|price|value|pct|hours|days|cost|commitments|amount|installed_qty|delivered_qty)")
INPUT = re.compile(r"<input[^>]*name='([^']+)'[^>]*>")


class WeekFiveScreen3472Test(unittest.TestCase):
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

    def test_numeric_fields_carry_inputmode(self) -> None:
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
                "reference": ["PO-3472"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-02-01"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["50"], "unit_price": ["400"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3472"], "delivered_on": ["2027-02-02"], f"qty_{line_id}": ["40"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3472"],
                "invoiced_on": ["2027-02-03"],
                f"qty_{line_id}": ["45"],
                f"price_{line_id}": ["420"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("16000"))
        self.assertEqual(match["not_payable_total"], D("2900"))

        # 1. Materials on site.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3472"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["40"],
                "installed_qty": ["10"],
                "unit_value": ["400"],
                "contract_pct": ["60"],
                "recorded_on": ["2027-02-02"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("7200.00"))

        # 2. Site diary.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-02-02"],
                "weather": ["clear"],
                "stopped_hours": ["1.5"],
                "work_done": ["brickwork"],
                "resources": ["labor|crew|10|8|8\nequipment|crane|1|8|2"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("80"), D("72")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("8"), D("6")))

        # 3. Register blocks B; submittal approved unblocks C.
        for ref, kind, blocked in (("RFI-3472", "rfi", "B"), ("SUB-3472", "submittal", "C")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-02-01"],
                    "due_date": ["2027-02-05"],
                    "revision": [""],
                    "description": [ref],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["B", "C"])
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-3472")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-02-03"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # 4. Cost to complete.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3472"],
                "as_of_date": ["2027-02-03"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["185000"],
                "commitments_subcontract": ["40000"],
                "commitments_purchase": ["20000"],
                "commitments_other": ["10000"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("255000"))
        self.assertEqual(cost["margin"], D("45000"))
        self.assertEqual(cost["commitments_headroom"], D("230000"))

        # Every numeric input on the five screens opens a numeric
        # keyboard; each screen must actually expose some.
        for screen in (
            "materials",
            "site-diary",
            "temporary-works",
            "cash-flow-forecasts",
            "purchase-orders",
        ):
            html = self.page(f"/contracts/{cid}/{screen}")
            numeric = [
                (m.group(1), m.group(0))
                for m in INPUT.finditer(html)
                if NUMERIC.search(m.group(1)) and "type='hidden'" not in m.group(0) and "type='file'" not in m.group(0)
            ]
            if screen != "temporary-works":
                self.assertTrue(numeric, f"{screen}: no numeric inputs found")
            missing = [name for name, tag in numeric if "inputmode=" not in tag]
            self.assertEqual(missing, [], f"{screen}: numeric inputs without inputmode: {missing}")


if __name__ == "__main__":
    unittest.main()

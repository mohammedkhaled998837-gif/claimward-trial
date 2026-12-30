"""Agreed five in one week: LTR-content inputs read left to right.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000. Purchase order 90x350=31,500, delivered 70, invoiced
80 at 360; payable min(90,70,80)x350=24,500, not payable 4,300.
Materials delivered 70, installed 25, unit 350, contract 60% ->
on site 45, claim cum 9,450. Diary labor 12x8 idle 12 = 96/84,
equipment 4x8 idle 8 = 32/24, stopped 2. RFI blocks B; submittal
blocks A until approved, then blocked is B only. Cost actual
100,000 + to-complete 160,000 = 260,000 forecast, margin 40,000,
commitments 61,000, remaining 300,000, headroom 239,000.

Defect: every page is RTL, but the numeric, date and reference/code
inputs on the five screens carry no dir attribute, so they inherit
RTL and a value like PO-2027/15 or a leading minus renders with its
punctuation on the wrong side of the paper it must match. Free
Arabic text fields keep the page direction.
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

# Inputs whose content is always left-to-right: numbers, dates and
# reference/code fields, per screen. Free text is not listed.
LTR_FIELDS = {
    "materials": {
        "reference",
        "boq_code",
        "delivered_qty",
        "installed_qty",
        "unit_value",
        "contract_pct",
        "recorded_on",
    },
    "site-diary": {"diary_date", "stopped_hours"},
    "temporary-works": {
        "reference",
        "submitted_date",
        "due_date",
        "revision",
        "blocked_items",
        "decision_date",
    },
    "cash-flow-forecasts": {
        "reference",
        "as_of_date",
        "actual_cost",
        "cost_to_complete",
        "commitments_subcontract",
        "commitments_purchase",
        "commitments_other",
        "forecast_date",
    },
    "purchase-orders": {
        "reference",
        "ordered_on",
        "payment_terms_days",
        "qty_ordered",
        "unit_price",
        "delivered_on",
        "invoiced_on",
    },
}
FREE_TEXT = {"name", "unit", "weather", "work_done", "reason", "supplier", "currency", "description"}


class WeekFiveScreen3544Test(unittest.TestCase):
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

    def test_ltr_inputs_read_left_to_right_on_rtl_pages(self) -> None:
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
                "reference": ["PO-3544"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-04-01"],
                "payment_terms_days": ["30"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["90"], "unit_price": ["350"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3544"], "delivered_on": ["2027-04-02"], f"qty_{line_id}": ["70"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3544"],
                "invoiced_on": ["2027-04-03"],
                f"qty_{line_id}": ["80"],
                f"price_{line_id}": ["360"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("31500"))
        self.assertEqual(match["payable_total"], D("24500"))
        self.assertEqual(match["not_payable_total"], D("4300"))

        # 1. Materials on site.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3544"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["70"],
                "installed_qty": ["25"],
                "unit_value": ["350"],
                "contract_pct": ["60"],
                "recorded_on": ["2027-04-02"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("9450.00"))

        # 2. Site diary.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-04-02"],
                "weather": ["clear"],
                "stopped_hours": ["2"],
                "work_done": ["brickwork"],
                "resources": ["labor|crew|12|8|12\nequipment|crane|4|8|8"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("84")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("32"), D("24")))

        # 3. Register blocks B; submittal approved unblocks A.
        for ref, kind, blocked in (("RFI-3544", "rfi", "B"), ("SUB-3544", "submittal", "A")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-04-01"],
                    "due_date": ["2027-04-05"],
                    "revision": [""],
                    "description": [ref],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["A", "B"])
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-3544")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-04-03"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # 4. Cost to complete.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3544"],
                "as_of_date": ["2027-04-03"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["100000"],
                "cost_to_complete": ["160000"],
                "commitments_subcontract": ["31500"],
                "commitments_purchase": ["25000"],
                "commitments_other": ["4500"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("260000"))
        self.assertEqual(cost["margin"], D("40000"))
        self.assertEqual(cost["commitments_headroom"], D("239000"))

        # Numeric, date and code inputs declare dir='ltr' on the RTL
        # page; dynamic qty_/price_ line inputs too. Free text does not.
        for screen, fields in LTR_FIELDS.items():
            html = self.page(f"/contracts/{cid}/{screen}")
            self.assertIn("dir='ltr'", html, screen)
            seen = set()
            for m in INPUT.finditer(html):
                name, tag = m.group(1), m.group(0)
                if name in fields or name.startswith(("qty_", "price_")):
                    seen.add(name)
                    self.assertIn("dir='ltr'", tag, f"{screen}: {tag}")
                if name in FREE_TEXT:
                    self.assertNotIn("dir='ltr'", tag, f"{screen}: {tag}")
            missing = fields - seen
            self.assertEqual(missing, set(), f"{screen}: fields not on screen {missing}")


if __name__ == "__main__":
    unittest.main()

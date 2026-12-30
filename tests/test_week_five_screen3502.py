"""Agreed five in one week: code fields are not phone-corrected.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
=300,000. Purchase order 60x500=30,000, delivered 45, invoiced
50 at 520; payable min(60,45,50)x500=22,500, not payable 3,500.
Materials delivered 45, installed 15, unit 500, contract 40% ->
on site 30, claim cum 6,000. Diary labor 12x8 idle 12 = 96/84,
equipment 2x8 idle 4 = 16/12, stopped 2. RFI blocks A; submittal
blocks B until approved, then blocked is A only. Cost actual
80,000 + to-complete 160,000 = 240,000 forecast, margin 60,000,
commitments 65,000, remaining 300,000, headroom 235,000.

Defect: reference/BOQ-code/blocked-items/revision inputs on these
screens carry no autocapitalize/spellcheck/autocorrect=off, so a
phone capitalises and "corrects" a PO/DN/INV/RFI reference typed
on site away from the paper document it must match. Free text
(weather, work done) keeps the phone's help.
"""

import re
import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
CODE = {"reference", "boq_code", "blocked_items", "revision"}
INPUT = re.compile(r"<input[^>]*name='([^']+)'[^>]*>")


class WeekFiveScreen3502Test(unittest.TestCase):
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

    def test_code_fields_not_phone_corrected(self) -> None:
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
                "reference": ["PO-3502"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-03-01"],
                "payment_terms_days": ["21"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["60"], "unit_price": ["500"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3502"], "delivered_on": ["2027-03-02"], f"qty_{line_id}": ["45"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3502"],
                "invoiced_on": ["2027-03-03"],
                f"qty_{line_id}": ["50"],
                f"price_{line_id}": ["520"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("30000"))
        self.assertEqual(match["payable_total"], D("22500"))
        self.assertEqual(match["not_payable_total"], D("3500"))

        # 1. Materials on site.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3502"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["45"],
                "installed_qty": ["15"],
                "unit_value": ["500"],
                "contract_pct": ["40"],
                "recorded_on": ["2027-03-02"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))

        # 2. Site diary.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-03-02"],
                "weather": ["clear"],
                "stopped_hours": ["2"],
                "work_done": ["brickwork"],
                "resources": ["labor|crew|12|8|12\nequipment|crane|2|8|4"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("84")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))

        # 3. Register blocks A; submittal approved unblocks B.
        for ref, kind, blocked in (("RFI-3502", "rfi", "A"), ("SUB-3502", "submittal", "B")):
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
        self.assertEqual(sorted(self.store.blocked_boq_items(cid)), ["A", "B"])
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-3502")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-03-03"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["A"])

        # 4. Cost to complete.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3502"],
                "as_of_date": ["2027-03-03"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["80000"],
                "cost_to_complete": ["160000"],
                "commitments_subcontract": ["30000"],
                "commitments_purchase": ["30000"],
                "commitments_other": ["5000"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("240000"))
        self.assertEqual(cost["margin"], D("60000"))
        self.assertEqual(cost["commitments_headroom"], D("235000"))

        # Every code input on the five screens refuses phone
        # capitalisation/correction; each screen but the diary
        # (no code field) must actually expose some.
        for screen in (
            "materials",
            "site-diary",
            "temporary-works",
            "cash-flow-forecasts",
            "purchase-orders",
        ):
            html = self.page(f"/contracts/{cid}/{screen}")
            code = [
                (m.group(1), m.group(0))
                for m in INPUT.finditer(html)
                if m.group(1) in CODE and "type='hidden'" not in m.group(0)
            ]
            if screen != "site-diary":
                self.assertTrue(code, f"{screen}: no code inputs found")
            unguarded = [
                name
                for name, tag in code
                if "autocapitalize='off'" not in tag
                or "spellcheck='false'" not in tag
                or "autocorrect='off'" not in tag
            ]
            self.assertEqual(unguarded, [], f"{screen}: code inputs phone-corrected: {unguarded}")

        # Free text keeps the phone's help.
        diary = self.page(f"/contracts/{cid}/site-diary")
        for name, tag in ((m.group(1), m.group(0)) for m in INPUT.finditer(diary)):
            if name in ("weather", "work_done"):
                self.assertNotIn("autocorrect='off'", tag, name)


if __name__ == "__main__":
    unittest.main()

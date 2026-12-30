"""Agreed five in one week: a duplicated field keeps the entry.

Hand calculation first (Decimal): materials 50 delivered, 20
installed, unit 300, contract 60% -> (50-20)x300x60% = 5,400.00 on
site, 30 standing. Diary labor 10x8 idle 20 = 80/60, equipment 3x8
idle 6 = 24/18. RFI standing 1 blocks B. Cost actual 70,000 +
to-complete 190,000 = 260,000 forecast, margin 40,000 on the
300,000 contract, commitments 25,000+15,000 = 40,000. Purchase
60x400 = 24,000 ordered, 45 delivered and invoiced, payable
min(60,45,45)x400 = 18,000.

The diary send carries the weather field twice with different
values (rain and sun). That refusal is named and saves nothing,
but unlike every other refused entry it dropped the whole typed
day: no send-again form at all. The refusal must hand the typed
values back to the same screen, with the conflicting values as a
choice the engineer makes — none of them preselected, because
picking one silently is exactly what the refusal exists to avoid
— and sending the kept entry with the chosen value lands the day
once. The other four then land exactly the hand totals.
"""

import unittest
from decimal import Decimal
from typing import cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveRetry4Test(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return cast(
            "tuple[int, str, bytes, dict[str, str]]",
            self.app.handle("POST", path, form, files),
        )

    def ok(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def test_duplicated_field_keeps_entry_with_unselected_choice(self) -> None:
        cid = self.cid
        diary = {
            "diary_date": ["2027-01-05"],
            "weather": ["rain", "sun"],
            "stopped_hours": ["2"],
            "work_done": ["formwork at axis B, concrete blocked"],
            "resources": ["labor|crew|10|8|20\nequipment|crane|3|8|6"],
        }
        status, _, payload, _ = self.post(f"/contracts/{cid}/site-diary", diary)
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("weather", body)
        self.assertIn("more than once with different values", body)
        # The typed day comes back to the same screen...
        self.assertIn(f"action='/contracts/{cid}/site-diary'", body)
        self.assertIn("Send again", body)
        self.assertIn("formwork at axis B, concrete blocked", body)
        self.assertIn(self.app.csrf_token, body)
        # ...and the conflicting values are a choice, none picked.
        self.assertIn("type='radio' name='weather' value='rain'", body)
        self.assertIn("type='radio' name='weather' value='sun'", body)
        self.assertNotIn("checked", body)
        self.assertEqual(self.store.list_site_diary(cid), [])

        # Choosing one and sending the kept entry lands it once.
        self.ok(f"/contracts/{cid}/site-diary", dict(diary, weather=["sun"]))
        day = self.store.site_diary_totals(cid)
        self.assertEqual((day["labor_gross"], day["labor_productive"]), (D("80"), D("60")))
        self.assertEqual((day["equipment_gross"], day["equipment_productive"]), (D("24"), D("18")))

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-RETRY4"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["50"],
                "installed_qty": ["20"],
                "unit_value": ["300"],
                "contract_pct": ["60"],
                "recorded_on": ["2027-01-05"],
            },
        )
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["claim_cum"], D("5400.00"))
        self.assertEqual(totals["on_site_qty"], D("30"))

        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-RETRY4"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["which detail at axis B"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-RETRY4"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["190000"],
                "commitments_subcontract": ["25000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["0"],
            },
        )
        summary = self.store.cost_position_summary(cid)
        self.assertEqual(summary["forecast_final_cost"], D("260000"))
        self.assertEqual(summary["margin"], D("40000"))
        self.assertEqual(summary["commitments_total"], D("40000"))

        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-RETRY4"],
                "supplier": ["retry supplier"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["rolls"],
                "unit": ["roll"],
                "qty_ordered": ["60"],
                "unit_price": ["400"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {
                "reference": ["DN-RETRY4"],
                "delivered_on": ["2027-01-05"],
                f"qty_{line_id}": ["45"],
            },
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-RETRY4"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["45"],
                f"price_{line_id}": ["400"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("24000"))
        self.assertEqual(match["payable_total"], D("18000"))

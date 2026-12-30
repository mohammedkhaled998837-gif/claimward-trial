"""Agreed five in one week: retrying what already landed.

Hand calculation first (Decimal): materials 50 delivered, 20
installed, unit 300, contract 80% -> (50-20)x300x80% = 7,200.00 on
site, 30 standing. Diary labor 10x8 idle 8 = 80/72, equipment 3x8
idle 6 = 24/18. RFI standing 1 blocks B. Cost actual 70,000 +
to-complete 200,000 = 270,000 forecast, margin 30,000 on the
300,000 contract, commitments 35,000+15,000 = 50,000. Purchase
100x200 = 20,000 ordered, 80 delivered and invoiced, payable
min(100,80,80)x200 = 16,000.

A refusal the engineer can fix by editing a field hands the typed
values back (the earlier retry guard). But resending an import
confirmation that already applied can never succeed by editing:
the only field is the opaque preview token. Offering "fix the
named field and send again" there loops the same refusal forever
and invites doubling the BOQ. That refusal must name that the
import already applied, offer no send-again form, and store
nothing; the five then land exactly the hand totals, once.
"""

import unittest
from decimal import Decimal
from typing import cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveRetry2Test(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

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

    def test_applied_confirm_retry_offers_no_send_again(self) -> None:
        cid = self.cid
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        items_before = self.store.get_contract(cid)

        # Refresh/back resend of the same confirmation.
        status, _, payload, _ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("already applied", body)
        self.assertIn("0 imported", body)
        self.assertNotIn("Send again", body)
        self.assertNotIn("preview_id", body)
        self.assertEqual(self.store.get_contract(cid), items_before)

        # The five land once, at the hand totals.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-RETRY2"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["50"],
                "installed_qty": ["20"],
                "unit_value": ["300"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-01-05"],
            },
        )
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["claim_cum"], D("7200.00"))
        self.assertEqual(totals["on_site_qty"], D("30"))

        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["rain"],
                "stopped_hours": ["1"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|10|8|8\nequipment|crane|3|8|6"],
            },
        )
        day = self.store.site_diary_totals(cid)
        self.assertEqual((day["labor_gross"], day["labor_productive"]), (D("80"), D("72")))
        self.assertEqual((day["equipment_gross"], day["equipment_productive"]), (D("24"), D("18")))

        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-RETRY2"],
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
                "reference": ["CP-RETRY2"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["200000"],
                "commitments_subcontract": ["35000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["0"],
            },
        )
        summary = self.store.cost_position_summary(cid)
        self.assertEqual(summary["forecast_final_cost"], D("270000"))
        self.assertEqual(summary["margin"], D("30000"))
        self.assertEqual(summary["commitments_total"], D("50000"))

        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-RETRY2"],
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
                "qty_ordered": ["100"],
                "unit_price": ["200"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {
                "reference": ["DN-RETRY2"],
                "delivered_on": ["2027-01-05"],
                f"qty_{line_id}": ["80"],
            },
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-RETRY2"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["80"],
                f"price_{line_id}": ["200"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("16000"))

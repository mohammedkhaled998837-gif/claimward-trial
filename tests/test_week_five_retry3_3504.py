"""Agreed five in one week: a stale form after a restart.

Hand calculation first (Decimal): materials 60 delivered, 25
installed, unit 400, contract 50% -> (60-25)x400x50% = 7,000.00 on
site, 35 standing. Diary labor 9x8 idle 12 = 72/60, equipment 4x8
idle 8 = 32/24. RFI standing 1 blocks B. Cost actual 55,000 +
to-complete 200,000 = 255,000 forecast, margin 45,000 on the
300,000 contract, commitments 30,000+10,000 = 40,000. Purchase
90x300 = 27,000 ordered, 70 delivered and invoiced, payable
min(90,70,70)x300 = 21,000.

The engineer leaves the diary form open while the program restarts
(Windows update, a crash, closing and reopening it). The form's
CSRF token is from the old run, so the send is refused by name —
but it is the engineer's own same-site form, and the refusal page
dropped the whole typed day, unlike every other refused entry.
That refusal must hand the typed values back in a send-again form
to the same screen carrying the fresh token, storing nothing until
the engineer sends it. A foreign-Origin send is a different thing:
it must still be refused with no send-again form and no echo of
what was sent. The five then land exactly the hand totals, once.
"""

import unittest
from decimal import Decimal
from typing import cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
SAME_SITE = {"host": "127.0.0.1:8762", "origin": "http://127.0.0.1:8762"}


class WeekFiveRetry3Test(unittest.TestCase):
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
        headers: dict[str, str] | None = None,
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return cast(
            "tuple[int, str, bytes, dict[str, str]]",
            self.app.handle("POST", path, form, files, headers),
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

    def test_stale_token_same_site_keeps_entry_foreign_does_not(self) -> None:
        cid = self.cid
        diary = {
            "diary_date": ["2027-01-05"],
            "weather": ["rain"],
            "stopped_hours": ["1"],
            "work_done": ["excavation at axis B, concrete blocked"],
            "resources": ["labor|crew|9|8|12\nequipment|crane|4|8|8"],
        }
        # The form was opened before a restart: its token is stale,
        # but the Origin is this same screen.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary",
            dict(diary, csrf_token=["token-from-before-the-restart"]),
            headers=SAME_SITE,
        )
        body = payload.decode()
        self.assertEqual(status, 403, body)
        self.assertIn("missing or wrong CSRF token", body)
        self.assertIn(f"action='/contracts/{cid}/site-diary'", body)
        self.assertIn("Send again", body)
        self.assertIn("excavation at axis B, concrete blocked", body)
        self.assertIn(self.app.csrf_token, body)
        self.assertNotIn("token-from-before-the-restart", body)
        self.assertEqual(self.store.list_site_diary(cid), [])

        # A foreign site sending the same stale token gets no
        # send-again form and no echo of what it sent.
        materials = {
            "reference": ["MAT-RETRY3"],
            "name": ["rolls"],
            "boq_code": ["B"],
            "unit": ["roll"],
            "delivered_qty": ["60"],
            "installed_qty": ["25"],
            "unit_value": ["400"],
            "contract_pct": ["50"],
            "recorded_on": ["2027-01-05"],
        }
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/materials",
            dict(materials, csrf_token=["token-from-before-the-restart"]),
            headers={"host": "127.0.0.1:8762", "origin": "http://evil.example"},
        )
        body = payload.decode()
        self.assertEqual(status, 403, body)
        self.assertIn("foreign Origin rejected", body)
        self.assertNotIn("Send again", body)
        self.assertNotIn("MAT-RETRY3", body)
        self.assertEqual(self.store.list_materials(cid), [])

        # Sending the kept diary entry again lands it once, and the
        # other four land at the hand totals.
        self.ok(f"/contracts/{cid}/site-diary", diary)
        day = self.store.site_diary_totals(cid)
        self.assertEqual((day["labor_gross"], day["labor_productive"]), (D("72"), D("60")))
        self.assertEqual((day["equipment_gross"], day["equipment_productive"]), (D("32"), D("24")))

        self.ok(f"/contracts/{cid}/materials", materials)
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["claim_cum"], D("7000.00"))
        self.assertEqual(totals["on_site_qty"], D("35"))

        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-RETRY3"],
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
                "reference": ["CP-RETRY3"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["55000"],
                "cost_to_complete": ["200000"],
                "commitments_subcontract": ["30000"],
                "commitments_purchase": ["10000"],
                "commitments_other": ["0"],
            },
        )
        summary = self.store.cost_position_summary(cid)
        self.assertEqual(summary["forecast_final_cost"], D("255000"))
        self.assertEqual(summary["margin"], D("45000"))
        self.assertEqual(summary["commitments_total"], D("40000"))

        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-RETRY3"],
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
                "qty_ordered": ["90"],
                "unit_price": ["300"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {
                "reference": ["DN-RETRY3"],
                "delivered_on": ["2027-01-05"],
                f"qty_{line_id}": ["70"],
            },
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-RETRY3"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["70"],
                f"price_{line_id}": ["300"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("27000"))
        self.assertEqual(match["payable_total"], D("21000"))

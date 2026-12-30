"""Agreed five in one week: a refused entry keeps what was typed.

Hand calculation first (Decimal): materials 40 delivered, 10
installed, unit 250, contract 80% -> (40-10)x250x80% = 6,000.00 on
site, 30 standing. Diary labor 12x8 idle 16 = 96/80, equipment 2x8
idle 4 = 16/12. RFI standing 1 blocks B. Cost actual 60,000 +
to-complete 210,000 = 270,000 forecast, margin 30,000 on the
300,000 contract, commitments 45,000+15,000 = 60,000. Purchase
80x250 = 20,000 ordered, 60 delivered and invoiced, payable
min(80,60,60)x250 = 15,000.

Each of the five is first sent with one wrong field. The refusal
must hand the typed values back in a form posting to the same
screen (markup escaped, CSRF present), so the engineer fixes the
one field instead of retyping the entry; the corrected send then
lands exactly the hand totals, once.
"""

import unittest
from decimal import Decimal
from typing import cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class WeekFiveRetryGuardTest(unittest.TestCase):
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

    def refused_keeps_entry(self, path: str, bad: dict[str, list[str]], needles: list[str]) -> None:
        status, _, payload, _ = self.post(path, bad)
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn(f"action='{path}'", body)
        self.assertIn("csrf_token", body)
        for needle in needles:
            self.assertIn(needle, body)

    def test_five_refusals_keep_typed_values(self) -> None:
        cid = self.cid
        # 1. Materials: installed beyond delivered is refused.
        mat = {
            "reference": ["MAT-KEEP"],
            "name": ["<b>rolls</b>"],
            "boq_code": ["B"],
            "unit": ["roll"],
            "delivered_qty": ["40"],
            "installed_qty": ["99"],
            "unit_value": ["250"],
            "contract_pct": ["80"],
            "recorded_on": ["2027-01-05"],
        }
        self.refused_keeps_entry(
            f"/contracts/{cid}/materials",
            mat,
            ["MAT-KEEP", "&lt;b&gt;rolls&lt;/b&gt;", "value='99'"],
        )
        self.assertEqual(self.store.list_materials(cid), [])
        self.ok(f"/contracts/{cid}/materials", dict(mat, installed_qty=["10"]))
        totals = self.store.materials_totals(cid)
        self.assertEqual(totals["claim_cum"], D("6000.00"))
        self.assertEqual(totals["on_site_qty"], D("30"))

        # 2. Diary: a malformed resource line is refused.
        diary = {
            "diary_date": ["2027-01-05"],
            "weather": ["rain"],
            "stopped_hours": ["2"],
            "work_done": ["excavation, concrete blocked"],
            "resources": ["labor crew twelve"],
        }
        self.refused_keeps_entry(
            f"/contracts/{cid}/site-diary",
            diary,
            ["excavation, concrete blocked", "labor crew twelve"],
        )
        self.assertEqual(self.store.list_site_diary(cid), [])
        self.ok(
            f"/contracts/{cid}/site-diary",
            dict(diary, resources=["labor|crew|12|8|16\nequipment|crane|2|8|4"]),
        )
        day = self.store.site_diary_totals(cid)
        self.assertEqual((day["labor_gross"], day["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((day["equipment_gross"], day["equipment_productive"]), (D("16"), D("12")))

        # 3. RFI register: due before submitted is refused.
        rfi = {
            "reference": ["RFI-KEEP"],
            "kind": ["rfi"],
            "submitted_date": ["2027-01-06"],
            "due_date": ["2027-01-04"],
            "revision": [""],
            "description": ["which detail at axis B"],
            "third_party": ["not_required"],
            "blocked_items": ["B"],
        }
        self.refused_keeps_entry(
            f"/contracts/{cid}/temporary-works",
            rfi,
            ["RFI-KEEP", "which detail at axis B"],
        )
        self.assertEqual(self.store.list_temporary_works(cid), [])
        self.ok(
            f"/contracts/{cid}/temporary-works",
            dict(rfi, submitted_date=["2027-01-04"], due_date=["2027-01-06"]),
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        # 4. Cost: a negative actual cost is refused.
        cost = {
            "reference": ["CP-KEEP"],
            "as_of_date": ["2027-01-06"],
            "currency": ["جنيه مصري EGP"],
            "actual_cost": ["-5"],
            "cost_to_complete": ["210000"],
            "commitments_subcontract": ["45000"],
            "commitments_purchase": ["15000"],
            "commitments_other": ["0"],
        }
        self.refused_keeps_entry(f"/contracts/{cid}/cost-positions", cost, ["CP-KEEP", "value='210000'"])
        self.ok(f"/contracts/{cid}/cost-positions", dict(cost, actual_cost=["60000"]))
        summary = self.store.cost_position_summary(cid)
        self.assertEqual(summary["forecast_final_cost"], D("270000"))
        self.assertEqual(summary["margin"], D("30000"))
        self.assertEqual(summary["commitments_total"], D("60000"))

        # 5. Purchase: negative payment terms are refused.
        po_form = {
            "reference": ["PO-KEEP"],
            "supplier": ["keep supplier"],
            "ordered_on": ["2027-01-04"],
            "payment_terms_days": ["-3"],
        }
        self.refused_keeps_entry(f"/contracts/{cid}/purchase-orders", po_form, ["PO-KEEP", "keep supplier"])
        self.assertEqual(self.store.list_purchase_orders(cid), [])
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            dict(po_form, payment_terms_days=["14"]),
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["rolls"],
                "unit": ["roll"],
                "qty_ordered": ["80"],
                "unit_price": ["250"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {
                "reference": ["DN-KEEP"],
                "delivered_on": ["2027-01-05"],
                f"qty_{line_id}": ["60"],
            },
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-KEEP"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["60"],
                f"price_{line_id}": ["250"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("15000"))

    def test_refused_upload_names_the_file_to_choose_again(self) -> None:
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["koi8"]},
            files={"boq_file": ("<boq>.csv", BOQ_CSV)},
        )
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("choose the file again: &lt;boq&gt;.csv", body)
        self.assertIn("type='file' name='boq_file'", body)

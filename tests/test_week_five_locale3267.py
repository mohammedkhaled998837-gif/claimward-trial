"""Agreed five in one week, numbers typed in locale formats.

Hand calculation first (Decimal): BOQ A100x1000+B200x500+C50x2000
= 300,000; retention 5%, advance recovery 10% of gross.
Materials delivered 60, installed 0, unit 250, contract 80% ->
claim cumulative 60x250x80% = 12,000. Diary stopped 1.5; labor
12 x 7.5 = 90 gross, idle 10, productive 80; equipment 2 x 8 = 16,
idle 4, productive 12. RFI blocks B, so claim 1 work is
A20x1000 + C10x2000 = 40,000, gross 52,000, net 44,200. Cost
actual 60,000 + to-complete 210,000 = forecast 270,000, margin
30,000; commitments 45,000+15,000+0 = 60,000; remaining
300,000-52,000 = 248,000; headroom 188,000. Purchase terms 14
days; line 80 x 250 = 20,000, delivered 60, invoiced 70 at 260 ->
payable min(80,60,70) x 250 = 15,000, due 2027-01-06+14 =
2027-01-20.

The same figures typed with Arabic-Indic digits, the Arabic
thousands separator and the Arabic decimal separator must store
exactly those values on all five screens alike, and a typed form
that would be silently reinterpreted (exponent, underscore,
malformed grouping) must be refused by name with nothing stored.
"""

import json
import unittest
from decimal import Decimal
from typing import cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five3049 import MEAS1

D = Decimal


class WeekFiveLocaleTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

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

    def refused(self, path: str, form: dict[str, list[str]], needle: str) -> None:
        status, _, payload, _ = self.post(path, form)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(needle, payload.decode())

    def contract(self) -> int:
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
        return cid

    def test_five_locale_number_week(self) -> None:
        cid = self.contract()

        # 3. RFI blocks B; the revision is kept as written.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-LOC"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": ["٢"],
                "description": ["استفسار"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        rfi = self.store.list_temporary_works(cid)[0]
        self.assertEqual(rfi["revision"], "٢")

        # 1. Materials in Arabic-Indic digits: 12,000 on site.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-LOC"],
                "name": ["لفات"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["٦٠"],
                "installed_qty": ["٠"],
                "unit_value": ["٢٥٠"],
                "contract_pct": ["٨٠"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("12000.00"))

        # Claim 1: gross 52,000, net 44,200 (B blocked).
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-04"],
                "period_to": ["2027-01-05"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        claim1 = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/claims/{claim1}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", MEAS1)},
        )
        self.ok(f"/claims/{claim1}/submit", {"submitted_date": ["2027-01-05"]})
        self.ok(f"/claims/{claim1}/certify", {"certificate_date": ["2027-01-05"]})
        claim = self.store.get_claim(claim1)
        summary = cast(
            "dict[str, object]",
            from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"],
        )
        self.assertEqual(summary["gross_current"], D("52000.00"))
        self.assertEqual(summary["net_current"], D("44200.00"))

        # 2. Diary: Arabic decimal separator and Arabic-Indic count.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["مطر"],
                "stopped_hours": ["١٫٥"],
                "work_done": ["حفر ومباني"],
                "resources": ["labor|crew|١٢|٧٫٥|١٠\nequipment|crane|٢|٨|٤"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(totals["stopped_hours"], D("1.5"))
        self.assertEqual(
            (totals["labor_gross"], totals["labor_productive"]),
            (D("90"), D("80")),
        )
        self.assertEqual(
            (totals["equipment_gross"], totals["equipment_productive"]),
            (D("16"), D("12")),
        )

        # 4. Cost with the Arabic thousands separator.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-LOC"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["٦٠٬٠٠٠"],
                "cost_to_complete": ["٢١٠٬٠٠٠"],
                "commitments_subcontract": ["٤٥٬٠٠٠"],
                "commitments_purchase": ["١٥٬٠٠٠"],
                "commitments_other": ["٠"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["remaining_value"], D("248000"))
        self.assertEqual(cost["commitments_headroom"], D("188000"))

        # 5. Purchase: terms, quantities and prices in Arabic digits.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-LOC"],
                "supplier": ["مورد"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["١٤"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["لفات"],
                "unit": ["roll"],
                "qty_ordered": ["٨٠"],
                "unit_price": ["٢٥٠"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {
                "reference": ["DN-LOC"],
                "delivered_on": ["2027-01-05"],
                f"qty_{line_id}": ["٦٠"],
            },
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-LOC"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["٧٠"],
                f"price_{line_id}": ["٢٦٠"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("20000"))
        self.assertEqual(match["payable_total"], D("15000"))
        self.assertEqual(match["invoices"][0]["due_on"], "2027-01-20")

        # Silently-reinterpreted forms are refused by name on the
        # five alike, and nothing is stored.
        diary = {
            "diary_date": ["2027-01-06"],
            "weather": ["مشمس"],
            "stopped_hours": ["0"],
            "work_done": ["عمل"],
            "resources": ["labor|crew|12|8|0"],
        }
        for bad in ("8e0", "1_0", "1,2,3"):
            self.refused(
                f"/contracts/{cid}/site-diary",
                dict(diary, resources=[f"labor|crew|12|{bad}|0"]),
                bad,
            )
        self.assertEqual(len(self.store.list_site_diary(cid)), 1)

        self.refused(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-BAD"],
                "supplier": ["مورد"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["1_4"],
            },
            "payment_terms_days",
        )
        self.assertEqual(len(self.store.list_purchase_orders(cid)), 1)

        self.refused(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-BAD"],
                "name": ["لفات"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["60"],
                "installed_qty": ["0"],
                "unit_value": ["1,2,3"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-01-05"],
            },
            "unit_value",
        )
        self.assertEqual(len(self.store.list_materials(cid)), 1)

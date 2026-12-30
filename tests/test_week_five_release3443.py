"""Release first run + agreed five, hand calculation first.

Install defect hunt: a mistyped CLAIMWARD_PORT must be refused by
name before anything starts.  ``abc`` used to traceback, and 99999
silently wrapped to a different port while the log still said
99999, so the user opened the address the program printed and
found nothing.  No database file may be created on refusal.

Five, new numbers: PO 40x300=12,000, delivered 30, invoiced 35 at
310, payable min(40,30,35)x300=9,000.  Materials 30 delivered,
0 installed, 300x80% -> 7,200 on site.  Diary labor 10x8 idle 8
= 80/72, equipment 1x8 idle 2 = 8/6.  RFI blocks B.  Cost actual
50,000 + to-complete 200,000 = 250,000 final on the 300,000 BOQ,
margin 50,000, commitments 9,000+41,000=50,000, headroom
300,000-50,000=250,000.
"""

import contextlib
import io
import os
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from typing import cast
from unittest import mock

from claimward.__main__ import main
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class ReleasePortTest(unittest.TestCase):
    def test_bad_port_refused_by_name_and_no_database_created(self) -> None:
        for value in ("abc", "99999", "-1", "8762.5", ""):
            with tempfile.TemporaryDirectory() as tmp:
                db = Path(tmp) / "claimward.db"
                env = {"CLAIMWARD_PORT": value, "CLAIMWARD_DB": str(db)}
                err = io.StringIO()
                with (
                    mock.patch.dict(os.environ, env),
                    contextlib.redirect_stderr(err),
                    self.assertRaises(SystemExit) as ctx,
                ):
                    main([])
                self.assertEqual(ctx.exception.code, 2, value)
                self.assertIn("CLAIMWARD_PORT", err.getvalue())
                self.assertIn(repr(value), err.getvalue())
                self.assertFalse(db.exists(), value)


class WeekFiveReleaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def ok(
        self, path: str, form: dict[str, list[str]], files: dict[str, tuple[str, bytes]] | None = None
    ) -> dict[str, str]:
        form = dict(form)
        form.setdefault("csrf_token", [self.app.csrf_token])
        status, _, payload, headers = cast(
            "tuple[int, str, bytes, dict[str, str]]", self.app.handle("POST", path, form, files)
        )
        self.assertEqual(status, 303, payload.decode())
        return headers

    def test_five_totals(self) -> None:
        cid = int(self.ok("/contracts", dict(CONTRACT_FORM))["Location"].rsplit("/", 1)[1])
        form = {"encoding": ["utf-8"], "csrf_token": [self.app.csrf_token]}
        status, _, payload, _ = self.app.handle(
            "POST", f"/contracts/{cid}/import-boq", form, {"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})

        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-3443"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["RFI-3443"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-3443"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["40"], "unit_price": ["300"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3443"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3443"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["35"],
                f"price_{line_id}": ["310"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual((match["po_total"], match["payable_total"]), (D("12000"), D("9000")))

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3443"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["30"],
                "installed_qty": ["0"],
                "unit_value": ["300"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("7200.00"))

        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["1"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|10|8|8\nequipment|crane|1|8|2"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("80"), D("72")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("8"), D("6")))

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3443"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["50000"],
                "cost_to_complete": ["200000"],
                "commitments_subcontract": ["41000"],
                "commitments_purchase": ["9000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("250000"))
        self.assertEqual(cost["margin"], D("50000"))
        self.assertEqual(cost["commitments_headroom"], D("250000"))


if __name__ == "__main__":
    unittest.main()

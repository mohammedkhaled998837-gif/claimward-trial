"""Bind failure + agreed five, hand calculation first.

Defect hunt: a bad CLAIMWARD_HOST (or a port already in use, the
second-instance case) used to traceback from socket bind, and the
database file was already created/migrated before the refusal.
Bind must happen before the store opens, the failure must be
refused by name, and no database file may be created.

Five, new numbers: PO 50x200=10,000, delivered 40, invoiced 45 at
210, payable min(50,40,45)x200=8,000.  Materials 40 delivered,
10 installed, 200x75% -> 30x150=4,500 on site.  Diary labor 12x8
idle 16 = 96/80, equipment 2x8 idle 4 = 16/12.  RFI blocks B.
Cost actual 60,000 + to-complete 180,000 = 240,000 final on the
300,000 BOQ, margin 60,000, commitments 32,000+8,000=40,000,
headroom 300,000-40,000=260,000.
"""

import contextlib
import io
import os
import socket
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


class BindFailureTest(unittest.TestCase):
    def run_main(self, env: dict[str, str]) -> tuple[int, str]:
        err = io.StringIO()
        with (
            mock.patch.dict(os.environ, env),
            contextlib.redirect_stderr(err),
            self.assertRaises(SystemExit) as ctx,
        ):
            main([])
        return int(ctx.exception.code), err.getvalue()

    def test_bad_host_refused_by_name_and_no_database_created(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "claimward.db"
            code, err = self.run_main(
                {
                    "CLAIMWARD_HOST": "256.256.256.256",
                    "CLAIMWARD_PORT": "0",
                    "CLAIMWARD_DB": str(db),
                }
            )
            self.assertNotEqual(code, 0)
            self.assertIn("256.256.256.256", err)
            self.assertNotIn("Traceback", err)
            self.assertFalse(db.exists())

    def test_port_in_use_refused_by_name_and_no_database_created(self) -> None:
        with socket.socket() as held:
            held.bind(("127.0.0.1", 0))
            held.listen(1)
            port = held.getsockname()[1]
            with tempfile.TemporaryDirectory() as tmp:
                db = Path(tmp) / "claimward.db"
                code, err = self.run_main(
                    {
                        "CLAIMWARD_HOST": "127.0.0.1",
                        "CLAIMWARD_PORT": str(port),
                        "CLAIMWARD_DB": str(db),
                    }
                )
                self.assertNotEqual(code, 0)
                self.assertIn(str(port), err)
                self.assertNotIn("Traceback", err)
                self.assertFalse(db.exists())


class WeekFivePortTest(unittest.TestCase):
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
                "reference": ["RFI-3467"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["RFI-3467"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-3467"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["50"], "unit_price": ["200"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3467"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["40"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3467"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["45"],
                f"price_{line_id}": ["210"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual((match["po_total"], match["payable_total"]), (D("10000"), D("8000")))

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3467"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["40"],
                "installed_qty": ["10"],
                "unit_value": ["200"],
                "contract_pct": ["75"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("4500.00"))

        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["1"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|12|8|16\nequipment|crane|2|8|4"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3467"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["180000"],
                "commitments_subcontract": ["32000"],
                "commitments_purchase": ["8000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("240000"))
        self.assertEqual(cost["margin"], D("60000"))
        self.assertEqual(cost["commitments_headroom"], D("260000"))


if __name__ == "__main__":
    unittest.main()

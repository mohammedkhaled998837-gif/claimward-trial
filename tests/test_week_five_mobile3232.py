"""Agreed five in one week on a narrow phone screen.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
50, installed 10, unit 300, contract 80% -> on site 40, claim cum
40x300x80% = 9,600.00. Diary labor 12x8 idle 8 = 96/88, equipment
3x8 idle 4 = 24/20. RFI blocks B; the submittal is approved and
blocks nothing. Cost actual 70,000 + to complete 180,000 = 250,000
forecast, margin 50,000, commitments 40,000, remaining 300,000,
headroom 260,000. Purchase 60x400 = 24,000; 30 received and
invoiced at 400 -> payable 12,000, due invoice 2027-01-09 + 14
entered days = 2027-01-23.

On a narrow screen each of the five screens must still carry those
totals and its forms, declare a device-width viewport (else the
phone renders the desktop page scaled down), and carry narrow CSS:
inputs full width with their desktop min-width released, wide
tables scrolling sideways instead of squeezing, one-column grid.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFiveMobileTest(unittest.TestCase):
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

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_five_screens_usable_narrow(self) -> None:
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

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-MOB"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["50"],
                "installed_qty": ["10"],
                "unit_value": ["300"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["1"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|12|8|8\nequipment|crane|3|8|4"],
            },
        )
        for ref, kind, blocked in (("RFI-MOB", "rfi", "B"), ("SUB-MOB", "submittal", "C")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-01-04"],
                    "due_date": ["2027-01-06"],
                    "revision": [""],
                    "description": ["beam depth"],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-MOB")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-MOB"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["180000"],
                "commitments_subcontract": ["20000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["5000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-MOB"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["60"], "unit_price": ["400"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-MOB"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-MOB"],
                "invoiced_on": ["2027-01-09"],
                f"qty_{line_id}": ["30"],
                f"price_{line_id}": ["400"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["9,600.00"],
            f"/contracts/{cid}/site-diary": [">96<", ">88<", ">24<", ">20<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": [
                "RFI-MOB",
                "Blocked BOQ items now: <strong class='num'>B</strong>",
            ],
            f"/contracts/{cid}/cash-flow-forecasts": ["250,000.00", "50,000.00", "40,000.00", "260,000.00"],
            f"/contracts/{cid}/purchase-orders": ["24,000.00", "12,000.00", "2027-01-23"],
        }
        for path, totals in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)
                # Forms stay: entry/correct/cancel/restore reachable
                # from the narrow screen, no database touch.
                self.assertIn("<form", html)
                # Without a viewport the phone scales the desktop
                # page down instead of laying out at device width.
                self.assertRegex(
                    html,
                    r"<meta name='viewport' content='width=device-width, initial-scale=1'>",
                )
                narrow = re.search(r"@media \(max-width:640px\)\{(.*?)\}\s*@media print", html, re.S)
                self.assertIsNotNone(narrow, "no narrow-screen CSS block")
                assert narrow is not None
                css = narrow.group(1)
                # Wide tables scroll sideways, never squeeze columns.
                self.assertRegex(css, r"table\{[^}]*overflow-x:auto")
                # Inputs fit the screen: full width, desktop
                # min-width released, padding inside the width.
                self.assertRegex(css, r"input,select,textarea\{[^}]*width:100%")
                self.assertRegex(css, r"input,select,textarea\{[^}]*min-width:0")
                self.assertRegex(css, r"input,select,textarea\{[^}]*box-sizing:border-box")
                # One column: the 260px-minimum grid cannot force
                # horizontal scrolling on a 320px screen.
                self.assertRegex(css, r"\.grid\{[^}]*grid-template-columns:1fr")


if __name__ == "__main__":
    unittest.main()

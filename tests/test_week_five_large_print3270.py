"""Agreed five in one week at large text / 200% zoom.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
40, installed 16, unit 250, contract 75% -> on site 24, claim cum
24x250x75% = 4,500.00. Diary labor 10x8 idle 6 = 80/74, equipment
2x8 idle 2 = 16/14. RFI blocks B; the submittal is approved and
blocks nothing. Cost actual 90,000 + to complete 150,000 = 240,000
forecast, margin 60,000, commitments 30,000, headroom 270,000.
Purchase 40x500 = 20,000; 25 received and invoiced at 500 -> payable
12,500, due invoice 2027-02-01 + 21 entered days = 2027-02-22.

At large text each of the five screens must still carry those totals
and its forms, and the shared CSS must scale honestly: form controls
at the page text size (1rem, not the browser's small default that
also makes a phone auto-zoom on focus), a body line-height so
enlarged Arabic does not crowd, text-size-adjust so mobile landscape
does not inflate some blocks and not others, table cells that wrap
a long unbroken reference instead of forcing the table wider than
the zoomed viewport, and a grid minimum capped at the container
width so two columns never overflow a narrow zoomed screen.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFiveLargePrintTest(unittest.TestCase):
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

    def test_five_screens_large_text(self) -> None:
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
                "reference": ["MAT-LARGE"],
                "name": ["cable"],
                "boq_code": ["B"],
                "unit": ["m"],
                "delivered_qty": ["40"],
                "installed_qty": ["16"],
                "unit_value": ["250"],
                "contract_pct": ["75"],
                "recorded_on": ["2027-01-20"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-20"],
                "weather": ["clear"],
                "stopped_hours": ["1"],
                "work_done": ["cabling"],
                "resources": ["labor|crew|10|8|6\nequipment|winch|2|8|2"],
            },
        )
        for ref, kind, blocked in (("RFI-LARGE", "rfi", "B"), ("SUB-LARGE", "submittal", "C")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-01-18"],
                    "due_date": ["2027-01-25"],
                    "revision": [""],
                    "description": ["cable route"],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-LARGE")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-20"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-LARGE"],
                "as_of_date": ["2027-01-21"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["90000"],
                "cost_to_complete": ["150000"],
                "commitments_subcontract": ["15000"],
                "commitments_purchase": ["10000"],
                "commitments_other": ["5000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-LARGE"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-21"],
                "payment_terms_days": ["21"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["cable"], "unit": ["m"], "qty_ordered": ["40"], "unit_price": ["500"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-LARGE"], "delivered_on": ["2027-01-30"], f"qty_{line_id}": ["25"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-LARGE"],
                "invoiced_on": ["2027-02-01"],
                f"qty_{line_id}": ["25"],
                f"price_{line_id}": ["500"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["4,500.00"],
            f"/contracts/{cid}/site-diary": [">80<", ">74<", ">16<", ">14<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-22": [
                "RFI-LARGE",
                "Blocked BOQ items now: <strong class='num'>B</strong>",
            ],
            f"/contracts/{cid}/cash-flow-forecasts": ["240,000.00", "60,000.00", "30,000.00", "270,000.00"],
            f"/contracts/{cid}/purchase-orders": ["20,000.00", "12,500.00", "2027-02-22"],
        }
        for path, totals in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)
                self.assertIn("<form", html)
                css = re.search(r"<style>(.*?)</style>", html, re.S)
                self.assertIsNotNone(css, "no shared CSS")
                assert css is not None
                style = css.group(1)
                # Controls at page text size: no small default, and
                # no phone auto-zoom jump when a field takes focus.
                self.assertRegex(
                    style,
                    r"input,select,textarea\{[^}]*font-size:1rem",
                    "form controls not at page text size",
                )
                # Enlarged Arabic needs breathing room between lines.
                self.assertRegex(style, r"body\{[^}]*line-height:1\.[4-9]")
                # Mobile landscape must not inflate some blocks only.
                self.assertIn("text-size-adjust:100%", style)
                # A long unbroken reference wraps in its cell instead
                # of pushing the table past the zoomed viewport.
                self.assertRegex(style, r"th,td\{[^}]*overflow-wrap:anywhere")
                # Grid columns never wider than their container.
                self.assertIn("minmax(min(260px,100%),1fr)", style)


if __name__ == "__main__":
    unittest.main()

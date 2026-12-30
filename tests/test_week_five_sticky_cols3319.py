"""Agreed five in one week, identity column pinned while scrolling.

Hand calculation first (Decimal): materials delivered 70, installed
30, unit 250, contract 75% -> on site 40, claim cum 40x250x75% =
7,500.00. Diary labor 10x8 idle 5 = 80/75, equipment 2x8 idle 2 =
16/14. RFI blocks B; the submittal is approved and blocks nothing.
Cost actual 90,000 + to complete 150,000 = 240,000 forecast, margin
60,000, commitments 40,000, headroom 260,000. Purchase 40x500 =
20,000; 25 received and invoiced at 500 -> payable 12,500, due
invoice 2027-02-01 + 21 entered days = 2027-02-22.

Wide tables scroll sideways at zoom/mobile widths. Each screen
must carry those totals, its identity references and forms, and
the shared CSS must pin the first column (reference/name) at the
inline start while the rest scrolls under it: sticky with an
opaque background, the corner header cell above both sticky
axes, and print undoing the pin. Without the pin a money figure
at the far side of a scrolled register can be read against the
wrong row.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WeekFiveStickyColsTest(unittest.TestCase):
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

    def test_five_screens_sticky_first_column(self) -> None:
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
                "reference": ["MAT-STICKY"],
                "name": ["cable"],
                "boq_code": ["B"],
                "unit": ["m"],
                "delivered_qty": ["70"],
                "installed_qty": ["30"],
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
                "resources": ["labor|crew|10|8|5\nequipment|winch|2|8|2"],
            },
        )
        for ref, kind, blocked in (("RFI-STICKY", "rfi", "B"), ("SUB-STICKY", "submittal", "C")):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-STICKY")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-20"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-STICKY"],
                "as_of_date": ["2027-01-21"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["90000"],
                "cost_to_complete": ["150000"],
                "commitments_subcontract": ["20000"],
                "commitments_purchase": ["12000"],
                "commitments_other": ["8000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-STICKY"],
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
            {"reference": ["DN-STICKY"], "delivered_on": ["2027-01-30"], f"qty_{line_id}": ["25"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-STICKY"],
                "invoiced_on": ["2027-02-01"],
                f"qty_{line_id}": ["25"],
                f"price_{line_id}": ["500"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["MAT-STICKY", "7,500.00"],
            f"/contracts/{cid}/site-diary": [">80<", ">75<", ">16<", ">14<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-22": [
                "RFI-STICKY",
                "Blocked BOQ items now: <strong class='num'>B</strong>",
            ],
            f"/contracts/{cid}/cash-flow-forecasts": [
                "CP-STICKY",
                "240,000.00",
                "60,000.00",
                "40,000.00",
                "260,000.00",
            ],
            f"/contracts/{cid}/purchase-orders": ["PO-STICKY", "20,000.00", "12,500.00", "2027-02-22"],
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
                # First column pinned at the inline start (RTL: the
                # right edge) while the table scrolls sideways.
                self.assertRegex(
                    style,
                    r"th:first-child,td:first-child\{[^}]*position:sticky"
                    r"[^}]*inset-inline-start:0",
                    "first column not pinned while scrolling sideways",
                )
                # Pinned body cells opaque: scrolled cells must not
                # show through the identity column.
                self.assertRegex(
                    style,
                    r"td:first-child\{[^}]*background:#fff",
                    "pinned first column is transparent",
                )
                # Corner header cell above both sticky axes.
                self.assertRegex(
                    style,
                    r"th:first-child\{[^}]*z-index:2",
                    "corner header cell not above sticky row and column",
                )
                # Print lays the table out: no sideways pin on paper.
                self.assertRegex(
                    style,
                    r"(?s)@media print\{.*?th:first-child,td:first-child"
                    r"\{[^}]*position:static",
                    "print does not undo the first-column pin",
                )


if __name__ == "__main__":
    unittest.main()

"""Agreed five in one week: the printed copy keeps screen contrast.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
50, installed 10, unit 300, contract 80% -> on site 40, claim cum
40x300x80% = 9,600.00. Diary labor 12x8 idle 8 = 96/88, equipment
3x8 idle 4 = 24/20. RFI blocks B; the submittal is approved and
blocks nothing. Cost actual 70,000 + to complete 180,000 = 250,000
forecast, margin 50,000, commitments 40,000, remaining 300,000,
headroom 260,000. Purchase 60x400 = 24,000; 30 received and
invoiced at 400 -> payable 12,000, due invoice 2027-01-09 + 14
entered days = 2027-01-23.

The contractor prints these five screens for the consultant. On
paper the distinctions the screen makes must survive: browsers drop
background fills when printing unless print-color-adjust:exact is
set, so the header row and the alert boxes would lose the fill that
marks them; the table/card gridlines a reader follows a row by
must meet the same 3:1 non-text contrast on white paper as form
borders do on screen; and printed link text must be body-coloured
text (at least 4.5:1), not the browser's link blue that prints as
faint grey in black-and-white. Ratios use the WCAG relative
luminance formula on the CSS actually served.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five_contrast3265 import contrast, prop


def print_block(css: str) -> str:
    match = re.search(r"@media print\{(.*?)\n@page", css, re.S)
    assert match is not None, "no @media print block in served CSS"
    return match.group(1)


class WeekFivePrintContrastTest(unittest.TestCase):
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

    def test_five_screens_print_contrast(self) -> None:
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
                "reference": ["MAT-PRN"],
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
        for ref, kind, blocked in (("RFI-PRN", "rfi", "B"), ("SUB-PRN", "submittal", "C")):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-PRN")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-PRN"],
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
                "reference": ["PO-PRN"],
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
            {"reference": ["DN-PRN"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-PRN"],
                "invoiced_on": ["2027-01-09"],
                f"qty_{line_id}": ["30"],
                f"price_{line_id}": ["400"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["9,600.00"],
            f"/contracts/{cid}/site-diary": [">96<", ">88<", ">24<", ">20<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": ["RFI-PRN"],
            f"/contracts/{cid}/cash-flow-forecasts": ["250,000.00", "50,000.00", "40,000.00", "260,000.00"],
            f"/contracts/{cid}/purchase-orders": ["24,000.00", "12,000.00", "2027-01-23"],
        }
        for path, totals in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)
                style = re.search(r"<style>(.*?)</style>", html, re.S)
                self.assertIsNotNone(style, "no served CSS")
                assert style is not None
                css = style.group(1)
                printed = print_block(css)

                # Fills that carry meaning (header row, alert boxes)
                # must be forced to print, not dropped by default.
                self.assertIn(
                    "print-color-adjust:exact",
                    printed.replace(" ", ""),
                    "print CSS does not force header/alert fills to print",
                )
                for selector in ("th", ".err", ".ok", ".warn"):
                    self.assertIn(selector, printed, f"{selector} fill not covered for print")

                # Gridlines followed on paper: at least 3:1 on white.
                border = re.search(r"border-color:\s*(#[0-9a-fA-F]{3,6})", printed)
                self.assertIsNotNone(border, "print CSS sets no gridline border colour")
                assert border is not None
                gridline = border.group(1).lower()
                self.assertGreaterEqual(
                    contrast(gridline, "#ffffff"),
                    3.0,
                    f"print gridline {gridline} on white = {contrast(gridline, '#ffffff'):.2f}:1 < 3:1",
                )

                # Printed links are text on paper: body colour, 4.5:1.
                body_text = prop(css, "body", "color")
                link = re.search(r"(?<![-\w.])a\{([^}]*)\}", printed)
                self.assertIsNotNone(link, "print CSS does not set link colour")
                assert link is not None
                link_colour = re.search(r"color:\s*(#[0-9a-fA-F]{3,6})", link.group(1))
                self.assertIsNotNone(link_colour, "print link rule sets no colour")
                assert link_colour is not None
                self.assertEqual(link_colour.group(1).lower(), body_text)
                self.assertGreaterEqual(contrast(body_text, "#ffffff"), 4.5)

                # The print-only title/date line is text too.
                printonly = re.search(r"\.printonly\{([^}]*)\}", printed)
                self.assertIsNotNone(printonly, "no .printonly rule in print CSS")
                assert printonly is not None
                colour = re.search(r"color:\s*(#[0-9a-fA-F]{3,6})", printonly.group(1))
                self.assertIsNotNone(colour, ".printonly sets no colour")
                assert colour is not None
                self.assertGreaterEqual(
                    contrast(colour.group(1).lower(), "#ffffff"),
                    4.5,
                    f"print-only line {colour.group(1)} on white < 4.5:1",
                )


if __name__ == "__main__":
    unittest.main()

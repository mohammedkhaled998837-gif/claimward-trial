"""Agreed five in one week: screen colours meet WCAG 2.1 AA contrast.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
50, installed 10, unit 300, contract 80% -> on site 40, claim cum
40x300x80% = 9,600.00. Diary labor 12x8 idle 8 = 96/88, equipment
3x8 idle 4 = 24/20. RFI blocks B; the submittal is approved and
blocks nothing. Cost actual 70,000 + to complete 180,000 = 250,000
forecast, margin 50,000, commitments 40,000, remaining 300,000,
headroom 260,000. Purchase 60x400 = 24,000; 30 received and
invoiced at 400 -> payable 12,000, due invoice 2027-01-09 + 14
entered days = 2027-01-23.

Contrast is computed from the CSS actually served on each of the
five screens with the WCAG relative-luminance formula: text pairs
at least 4.5:1, and the boundaries a user must see to operate the
screen (form-control borders, alert-box borders) at least 3:1
against the background next to them. Every hex colour in the
served CSS must be one of the checked palette, so a new colour
cannot slip in unmeasured.
"""

import re
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


def _luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    channels = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def rule(css: str, selector: str) -> str:
    match = re.search(re.escape(selector) + r"\{([^}]*)\}", css)
    assert match is not None, f"no CSS rule for {selector}"
    return match.group(1)


def prop(css: str, selector: str, name: str) -> str:
    match = re.search(r"(?<![-\w])" + re.escape(name) + r":\s*(#[0-9a-fA-F]{3,6})", rule(css, selector))
    assert match is not None, f"no {name} colour in {selector}"
    return match.group(1).lower()


def border_colour(css: str, selector: str) -> str:
    match = re.search(r"border:[^;}]*?(#[0-9a-fA-F]{3,6})", rule(css, selector))
    assert match is not None, f"no border colour in {selector}"
    return match.group(1).lower()


class WeekFiveContrastTest(unittest.TestCase):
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

    def test_five_screens_contrast_aa(self) -> None:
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
                "reference": ["MAT-CON"],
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
        for ref, kind, blocked in (("RFI-CON", "rfi", "B"), ("SUB-CON", "submittal", "C")):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-CON")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-CON"],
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
                "reference": ["PO-CON"],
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
            {"reference": ["DN-CON"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-CON"],
                "invoiced_on": ["2027-01-09"],
                f"qty_{line_id}": ["30"],
                f"price_{line_id}": ["400"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["9,600.00"],
            f"/contracts/{cid}/site-diary": [">96<", ">88<", ">24<", ">20<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": ["RFI-CON"],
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

                body_text = prop(css, "body", "color")
                body_bg = prop(css, "body", "background")
                card_bg = prop(css, ".card", "background")
                # Text pairs: WCAG AA normal text needs 4.5:1.
                text_pairs = [
                    ("body text on page", body_text, body_bg),
                    ("body text on card/table", body_text, card_bg),
                    ("header text", body_text, prop(css, "th", "background")),
                    ("over-limit text on card", prop(css, ".over", "color"), card_bg),
                    ("over-limit text on page", prop(css, ".over", "color"), body_bg),
                    ("button text", prop(css, "button", "color"), prop(css, "button", "background")),
                    (
                        "secondary button text",
                        prop(css, "button", "color"),
                        prop(css, "button.secondary", "background"),
                    ),
                    ("small text on page", prop(css, "small", "color"), body_bg),
                    ("small text on card", prop(css, "small", "color"), card_bg),
                ]
                for box in (".err", ".ok", ".warn"):
                    text_pairs.append((f"{box} text", body_text, prop(css, box, "background")))
                for name, fg, bg in text_pairs:
                    self.assertGreaterEqual(
                        contrast(fg, bg), 4.5, f"{name}: {fg} on {bg} = {contrast(fg, bg):.2f}:1 < 4.5:1"
                    )

                # Boundaries the user must see to operate the screen:
                # WCAG non-text contrast needs 3:1.
                control_border = border_colour(css, "input,select,textarea")
                focus = re.search(r"outline:3px solid (#[0-9a-fA-F]{3,6})", css)
                self.assertIsNotNone(focus, "no focus outline colour")
                assert focus is not None
                focus_colour = focus.group(1).lower()
                for name, border, adjacent in (
                    [
                        ("form-control border on card", control_border, card_bg),
                        ("form-control border on page", control_border, body_bg),
                        ("focus outline on card", focus_colour, card_bg),
                        ("focus outline on page", focus_colour, body_bg),
                    ]
                    + [
                        (f"{box} border on its fill", border_colour(css, box), prop(css, box, "background"))
                        for box in (".err", ".ok", ".warn")
                    ]
                    + [(f"{box} border on page", border_colour(css, box), body_bg) for box in (".err", ".ok", ".warn")]
                ):
                    self.assertGreaterEqual(
                        contrast(border, adjacent),
                        3.0,
                        f"{name}: {border} on {adjacent} = {contrast(border, adjacent):.2f}:1 < 3:1",
                    )

                # No unmeasured colour: every hex in the served CSS
                # is part of the palette checked above (table/card
                # hairlines are decorative separators, listed here
                # so a change to them is a deliberate, reviewed one).
                checked = {fg for _, fg, _ in text_pairs} | {bg for _, _, bg in text_pairs}
                checked |= {control_border, focus_colour, border_colour(css, "th,td"), border_colour(css, ".card")}
                checked |= {border_colour(css, box) for box in (".err", ".ok", ".warn")}
                served = {c.lower() for c in re.findall(r"#[0-9a-fA-F]{3,6}\b", css)}
                self.assertEqual(served - checked, set(), "unmeasured colours in served CSS")


if __name__ == "__main__":
    unittest.main()

"""Agreed five in one week: one tab order, export last in nav.

Hand calculation first (Decimal, same week as test_week_five3049):
materials claim cum ends 6,000.00, diary labor 96/80 and equipment
16/12, RFI-FIVE blocking item B, cost forecast 270,000, purchase
payable 15,000. The screen-level CSV export tab stop sits in a
different place on each screen: last in the nav landmark on
materials and site diary, in the totals summary line after the
nav on RFI, and on cost to complete after the search box and
after every cost-position block's cancel reason and button, so
reaching export by keyboard means tabbing through destructive
cancel forms, worse with every position recorded. One order on
all five: skip link, nav (contract, other four in agreed order,
screen-level CSV export last where the screen has one), then
search. The purchase match statement is per order and stays
inside its order block. Totals unchanged, export out of print.
"""

import re
import unittest

from tests.test_week_five3049 import WeekFiveTest

ORDER = [
    "materials",
    "site-diary",
    "temporary-works",
    "cash-flow-forecasts",
    "purchase-orders",
]
TOTALS = {
    "materials": "6,000",
    "site-diary": "96",
    "temporary-works": "RFI-FIVE",
    "cash-flow-forecasts": "270,000",
    "purchase-orders": "15,000",
}
EXPORTS = {
    "materials": "/contracts/1/materials.csv",
    "site-diary": "/contracts/1/site-diary.csv",
    "temporary-works": "/contracts/1/temporary-works.csv",
    "cash-flow-forecasts": "/contracts/1/cost-position.csv",
}
ANCHOR = re.compile(r"<a\s([^>]*)>(.*?)</a>", re.S)
FOCUSABLE = re.compile(r"<(a|button|input|select|textarea|summary)\b([^>]*)>([^<]{0,60})")


def nav_of(html_text: str) -> str:
    navs = re.findall(r"<nav\s[^>]*>.*?</nav>", html_text, re.S)
    assert len(navs) == 1, "exactly one navigation landmark"
    return navs[0]


def hrefs(fragment: str) -> list[str]:
    found = []
    for attrs, _text in ANCHOR.findall(fragment):
        href = re.search(r"href='([^']*)'", attrs)
        found.append(href.group(1) if href else "")
    return found


def tab_stops(html_text: str) -> list[str]:
    """Focusable elements in document order = tab order (no
    positive tabindex anywhere on the five, pinned by 3242)."""
    stops = []
    for tag, attrs, text in FOCUSABLE.findall(html_text):
        if "type='hidden'" in attrs or "disabled" in attrs:
            continue
        href = re.search(r"href='([^']*)'", attrs)
        name = re.search(r"name='([^']*)'", attrs)
        if tag == "a":
            stops.append(f"a:{href.group(1) if href else ''}")
        elif tag == "button":
            stops.append(f"button:{text.strip()}")
        else:
            stops.append(f"{tag}:{name.group(1) if name else ''}")
    return stops


class WeekFiveTabOrder3376Test(WeekFiveTest):
    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_one_tab_order_export_last_in_nav(self) -> None:
        super().test_five_together_one_week()
        for screen in ORDER:
            with self.subTest(screen=screen):
                html_text = self.get(f"/contracts/1/{screen}")
                stops = tab_stops(html_text)
                # Skip link is the first tab stop on every screen.
                self.assertEqual(stops[0], "a:#main-content")
                # Nav: contract, other four in agreed order, then
                # the screen-level CSV export last where present.
                expected = ["/contracts/1"] + [f"/contracts/1/{other}" for other in ORDER if other != screen]
                if screen in EXPORTS:
                    expected.append(EXPORTS[screen])
                self.assertEqual(hrefs(nav_of(html_text)), expected)
                self.assertIn("noprint", nav_of(html_text).split(">", 1)[0])
                if screen in EXPORTS:
                    # Export exactly once, inside the nav, and in
                    # tab order before the search box and before
                    # any cancel/withdraw form in the register.
                    self.assertEqual(html_text.count(f"href='{EXPORTS[screen]}'"), 1)
                    export_at = stops.index(f"a:{EXPORTS[screen]}")
                    self.assertLess(export_at, stops.index("input:q"))
                    for stop in stops[:export_at]:
                        self.assertNotIn("Cancel", stop)
                        self.assertNotIn("cancel", stop)
                        self.assertNotIn("Withdraw", stop)
                # Hand-calc total still on the screen.
                self.assertIn(TOTALS[screen], html_text)

    def test_purchase_match_statement_stays_in_order_block(self) -> None:
        super().test_five_together_one_week()
        html_text = self.get("/contracts/1/purchase-orders")
        stops = tab_stops(html_text)
        # Per-order statement: not a screen-level nav stop, and
        # reached after search inside its order block.
        self.assertNotIn("/purchase-orders/1/match.csv", hrefs(nav_of(html_text)))
        self.assertLess(stops.index("input:q"), stops.index("a:/purchase-orders/1/match.csv"))
        self.assertIn("15,000", html_text)


if __name__ == "__main__":
    unittest.main()

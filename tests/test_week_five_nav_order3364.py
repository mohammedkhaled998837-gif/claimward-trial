"""Agreed five in one week: navigation tab order, no self-link.

Hand calculation first (Decimal, same week as test_week_five3049):
materials claim cum ends 6,000.00, diary labor 96/80 and equipment
16/12, RFI-FIVE blocking item B, cost forecast 270,000, purchase
payable 15,000. The navigation landmark (3353) renders the screen
the contractor is on as a link to its own bare path: in tab order
it is a useless stop between the neighbouring screens, and
activating it reloads the screen dropping the context he entered
-- the RFI as-of date, so overdue is recomputed as of today, or a
search query on any of the five. The nav link order must be the
contract, then the other four screens in the agreed order, then
the CSV export where that screen has one; the current screen is
named in place, aria-current="page" and bold, but is not a link.
Totals unchanged, nav still out of print.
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
NAMES = {
    "materials": "Materials on site",
    "site-diary": "Site diary",
    "temporary-works": "RFI and submittals",
    "cash-flow-forecasts": "Cost to complete",
    "purchase-orders": "Purchase orders",
}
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


def nav_of(html_text: str) -> str:
    navs = re.findall(r"<nav\s[^>]*>.*?</nav>", html_text, re.S)
    assert len(navs) == 1, "exactly one navigation landmark"
    return navs[0]


def hrefs(nav: str) -> list[str]:
    found = []
    for attrs, _text in ANCHOR.findall(nav):
        href = re.search(r"href='([^']*)'", attrs)
        found.append(href.group(1) if href else "")
    return found


class WeekFiveNavOrder3364Test(WeekFiveTest):
    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_nav_order_and_no_self_link(self) -> None:
        super().test_five_together_one_week()
        for screen in ORDER:
            with self.subTest(screen=screen):
                html_text = self.get(f"/contracts/1/{screen}")
                nav = nav_of(html_text)
                self.assertIn("noprint", nav.split(">", 1)[0])
                expected = ["/contracts/1"] + [f"/contracts/1/{other}" for other in ORDER if other != screen]
                if screen in EXPORTS:
                    expected.append(EXPORTS[screen])
                self.assertEqual(hrefs(nav), expected)
                # Current screen named in place, never a link.
                self.assertEqual(nav.count("aria-current='page'"), 1)
                current = re.search(
                    r"<span aria-current='page'><strong>(.*?)</strong></span>",
                    nav,
                    re.S,
                )
                self.assertIsNotNone(current, nav)
                assert current is not None
                self.assertIn(NAMES[screen], current.group(1))
                # Hand-calc total still on the screen, not in nav.
                self.assertIn(TOTALS[screen], html_text)
                self.assertNotIn(TOTALS[screen], nav)

    def test_entered_context_cannot_be_dropped_by_nav(self) -> None:
        super().test_five_together_one_week()
        # RFI as-of entered: no nav link points at the bare screen,
        # so tabbing through the nav cannot reset overdue to today.
        html_text = self.get("/contracts/1/temporary-works?as_of=2027-01-05")
        self.assertIn("as of 2027-01-05", html_text)
        self.assertNotIn("/contracts/1/temporary-works", hrefs(nav_of(html_text)))
        # Search entered on materials: same, no bare self-link.
        html_text = self.get("/contracts/1/materials?q=MAT-FIVE")
        self.assertIn("6,000", html_text)
        self.assertNotIn("/contracts/1/materials", hrefs(nav_of(html_text)))


if __name__ == "__main__":
    unittest.main()

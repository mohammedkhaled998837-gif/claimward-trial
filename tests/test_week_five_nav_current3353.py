"""Agreed five in one week: navigation names the current screen.

Hand calculation first (Decimal, same week as test_week_five3049):
materials claim cum ends 6,000.00, diary labor 96/80 and equipment
16/12, RFI-FIVE blocking item B, cost forecast 270,000, purchase
payable 15,000. Each screen's navigation landmark holds only the
back-to-contract link (plus CSV export on materials and diary):
nothing in it links to the other four screens, and nothing marks
which of the five the contractor is on, so moving between them in
one week means bouncing through the contract page and a screen
reader in the nav hears only "Contract". The nav must link all
five screens, mark exactly the current one aria-current="page"
with its name, keep the contract and export links unmarked, and
stay out of print, totals unchanged.
"""

import re
import unittest

from tests.test_week_five3049 import WeekFiveTest

SCREENS = {
    "materials": ("Materials on site", "6,000"),
    "site-diary": ("Site diary", "96"),
    "temporary-works": ("RFI", "RFI-FIVE"),
    "cash-flow-forecasts": ("Cost to complete", "270,000"),
    "purchase-orders": ("Purchase orders", "15,000"),
}
EXPORTS = {
    "materials": "/contracts/1/materials.csv",
    "site-diary": "/contracts/1/site-diary.csv",
    "temporary-works": "/contracts/1/temporary-works.csv",
    "cash-flow-forecasts": "/contracts/1/cost-position.csv",
}
ANCHOR = re.compile(r"<a\s([^>]*)>(.*?)</a>", re.S)


def anchors(nav: str) -> list[tuple[str, str, str]]:
    found = []
    for attrs, text in ANCHOR.findall(nav):
        href = re.search(r"href='([^']*)'", attrs)
        found.append(
            (
                href.group(1) if href else "",
                attrs,
                re.sub(r"<[^>]+>", "", text).strip(),
            )
        )
    return found


class WeekFiveNavCurrent3353Test(WeekFiveTest):
    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_nav_links_five_and_marks_current(self) -> None:
        super().test_five_together_one_week()
        for screen, (name, total) in SCREENS.items():
            with self.subTest(screen=screen):
                html_text = self.get(f"/contracts/1/{screen}")
                navs = re.findall(r"<nav\s[^>]*>.*?</nav>", html_text, re.S)
                self.assertEqual(len(navs), 1, "exactly one navigation landmark")
                nav = navs[0]
                self.assertIn("noprint", nav.split(">", 1)[0])
                links = anchors(nav)
                by_href = {href: (attrs, text) for href, attrs, text in links}
                # Back to contract stays, never marked current.
                self.assertIn("/contracts/1", by_href)
                self.assertNotIn("aria-current", by_href["/contracts/1"][0])
                # Other four screens linked; this one named current
                # in place, never a link to its own bare path (3364).
                self.assertNotIn(f"/contracts/1/{screen}", by_href)
                self.assertEqual(nav.count("aria-current='page'"), 1)
                current = re.search(
                    r"<span aria-current='page'><strong>(.*?)</strong></span>",
                    nav,
                    re.S,
                )
                self.assertIsNotNone(current, nav)
                assert current is not None
                self.assertIn(name, current.group(1))
                for other in SCREENS:
                    if other != screen:
                        self.assertIn(f"/contracts/1/{other}", by_href)
                if screen in EXPORTS:
                    self.assertIn(EXPORTS[screen], by_href)
                    self.assertNotIn("aria-current", by_href[EXPORTS[screen]][0])
                # Hand-calc total still on the screen, not in nav.
                self.assertIn(total, html_text)
                self.assertNotIn(total, nav)


if __name__ == "__main__":
    unittest.main()

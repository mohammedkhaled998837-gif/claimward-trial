"""Agreed five in one week: landmark navigation on each screen.

Hand calculation first (Decimal, same week as test_week_five3049):
materials claim cum ends 6,000.00, diary labor 96/80 and equipment
16/12, RFI-FIVE blocking item B, cost forecast 270,000, purchase
payable 15,000. Each screen already has one named main landmark
(the skip target), but its back-to-contract link -- and, on the
materials and diary screens, the CSV export link beside it --
sits in a plain paragraph, so a screen reader's landmark list
offers only "main": there is no navigation landmark to jump to
for leaving the screen or exporting it. The existing link
paragraph must become one labelled navigation landmark per
screen, still hidden in print, with links and totals unchanged.
"""

import re
import unittest

from tests.test_week_five3049 import WeekFiveTest

SCREENS = (
    "materials",
    "site-diary",
    "temporary-works",
    "cash-flow-forecasts",
    "purchase-orders",
)
TOTALS = {
    "materials": "6,000",
    "site-diary": "96",
    "temporary-works": "RFI-FIVE",
    "cash-flow-forecasts": "270,000",
    "purchase-orders": "15,000",
}
# The CSV export link that already shares the back-link paragraph.
EXPORTS = {
    "materials": "/contracts/1/materials.csv",
    "site-diary": "/contracts/1/site-diary.csv",
    "temporary-works": "/contracts/1/temporary-works.csv",
    "cash-flow-forecasts": "/contracts/1/cost-position.csv",
}


class WeekFiveLandmarks3345Test(WeekFiveTest):
    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_one_labelled_nav_landmark_on_five_screens(self) -> None:
        super().test_five_together_one_week()
        labels = set()
        for screen in SCREENS:
            with self.subTest(screen=screen):
                html_text = self.get(f"/contracts/1/{screen}")
                mains = re.findall(r"<main\s[^>]*>", html_text)
                self.assertEqual(len(mains), 1, "exactly one main landmark")
                navs = re.findall(r"<nav\s[^>]*>.*?</nav>", html_text, re.S)
                self.assertEqual(len(navs), 1, "exactly one navigation landmark")
                nav = navs[0]
                opening = nav.split(">", 1)[0]
                self.assertIn("noprint", opening, "navigation must stay out of print")
                label = re.search(r"aria-label='([^']*)'", opening)
                self.assertIsNotNone(label, "navigation landmark has no accessible name")
                assert label is not None
                self.assertIn("navigation", label.group(1).lower())
                labels.add(label.group(1))
                # Leaving the screen (and exporting it, where that
                # link already shares the paragraph) is inside the
                # landmark a screen reader can jump to.
                self.assertIn("href='/contracts/1'", nav)
                if screen in EXPORTS:
                    self.assertIn(f"href='{EXPORTS[screen]}'", nav)
                # The hand-calc total is in main, not in navigation.
                main_body = html_text.split(mains[0], 1)[1].split("</main>", 1)[0]
                self.assertIn(TOTALS[screen], main_body)
                self.assertNotIn(TOTALS[screen], nav)
        self.assertEqual(len(labels), len(SCREENS), "each screen's nav is named for it")


if __name__ == "__main__":
    unittest.main()

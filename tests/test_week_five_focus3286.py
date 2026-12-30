"""Agreed five in one week: focus return after submit.

Hand calculation first (Decimal, same week as test_week_five3049):
materials claim cum ends 6,000.00, diary labor 96/80 and equipment
16/12, purchase payable 15,000, cost forecast 270,000, claim nets
44,200 then 7,650. A contractor working by keyboard submits a form
and the program answers 303 to the same long screen, so focus
restarts at the top above the navigation; the first Tab must offer
a skip link straight to the main content, and that main landmark
must be focusable (tabindex=-1, never in tab order) so the skip
actually lands focus there. A refused submit must announce its
errors (role=alert) under a focusable heading, and record nothing.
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


class WeekFiveFocus3286Test(WeekFiveTest):
    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_skip_link_and_main_landmark_on_five_screens(self) -> None:
        super().test_five_together_one_week()
        for screen in SCREENS:
            with self.subTest(screen=screen):
                html_text = self.get(f"/contracts/1/{screen}")
                body = html_text.split("<body>", 1)[1]
                first_link = re.search(r"<a\s[^>]*href='([^']*)'[^>]*>([^<]*)</a>", body)
                self.assertIsNotNone(first_link, "no link on screen")
                assert first_link is not None
                self.assertEqual(
                    first_link.group(1),
                    "#main-content",
                    "first Tab stop is not a skip link to the main content",
                )
                self.assertTrue(first_link.group(2).strip(), "skip link has no text")
                mains = re.findall(r"<main\s[^>]*>", body)
                self.assertEqual(len(mains), 1, "exactly one main landmark")
                self.assertIn("id='main-content'", mains[0])
                self.assertIn("tabindex='-1'", mains[0])
                main_body = body.split(mains[0], 1)[1].split("</main>", 1)[0]
                self.assertIn(TOTALS[screen], main_body)
                self.assertEqual(
                    [t for t in re.findall(r"tabindex='([^']*)'", body) if t not in ("-1", "0")],
                    [],
                    "tabindex reorders keyboard navigation",
                )

    def test_refused_submit_announces_errors_and_records_nothing(self) -> None:
        super().test_five_together_one_week()
        before = self.store.conn.execute("SELECT COUNT(*) FROM materials_on_site").fetchone()[0]
        status, _, payload, _ = self.post("/contracts/1/materials", {})
        self.assertEqual(status, 400, payload.decode())
        html_text = payload.decode("utf-8-sig")
        self.assertRegex(html_text, r"<h1[^>]*tabindex='-1'", "error heading cannot take focus")
        self.assertRegex(html_text, r"class='err'[^>]*role='alert'|role='alert'[^>]*class='err'")
        after = self.store.conn.execute("SELECT COUNT(*) FROM materials_on_site").fetchone()[0]
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()

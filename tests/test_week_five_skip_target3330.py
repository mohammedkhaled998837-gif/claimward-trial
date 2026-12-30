"""Agreed five in one week: the skip link's target itself.

Hand calculation first (Decimal, same week as test_week_five3049):
materials claim cum ends 6,000.00, diary labor 96/80 and equipment
16/12, RFI-FIVE blocking item B, cost forecast 270,000, purchase
payable 15,000. The skip link added in 3286 lands keyboard focus on
the main landmark, but that target must say where the user landed:
an accessible name (the page title, escaped) for a screen reader,
and a visible focus outline instead of a suppressed one, or the
user cannot tell the skip worked or which screen they are on.
"""

import re
import unittest
from datetime import date

from claimward.pages.common import page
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


class WeekFiveSkipTarget3330Test(WeekFiveTest):
    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_skip_target_named_and_visibly_focused_on_five(self) -> None:
        super().test_five_together_one_week()
        for screen in SCREENS:
            with self.subTest(screen=screen):
                html_text = self.get(f"/contracts/1/{screen}")
                title = re.search(r"<title>(.*?) — Claimward</title>", html_text)
                self.assertIsNotNone(title, "page title missing")
                assert title is not None
                mains = re.findall(r"<main\s[^>]*>", html_text)
                self.assertEqual(len(mains), 1, "exactly one main landmark")
                self.assertIn("id='main-content'", mains[0])
                self.assertIn("tabindex='-1'", mains[0])
                label = re.search(r"aria-label='([^']*)'", mains[0])
                self.assertIsNotNone(label, "skip target has no accessible name")
                assert label is not None
                # The document title also carries the print date for
                # the PDF file name; the landmark is named by the
                # screen title itself.
                self.assertEqual(
                    title.group(1),
                    f"{label.group(1)} — {date.today().isoformat()}",
                )
                main_body = html_text.split(mains[0], 1)[1].split("</main>", 1)[0]
                self.assertIn(TOTALS[screen], main_body)
                self.assertNotIn(
                    "main:focus{outline:none}",
                    html_text,
                    "skip target focus is suppressed",
                )
                self.assertRegex(
                    html_text,
                    r"main:focus\{outline:3px solid #[0-9a-f]{6}",
                    "skip target has no visible focus outline",
                )

    def test_skip_target_label_escapes_markup_title(self) -> None:
        status, _, payload, _ = page("<b>عقد</b> & 'x'", "<h1>محتوى</h1>")
        self.assertEqual(status, 200)
        html_text = payload.decode("utf-8-sig")
        self.assertIn(
            "aria-label='&lt;b&gt;عقد&lt;/b&gt; &amp; &#x27;x&#x27;'",
            html_text,
        )
        self.assertNotIn("<main id='main-content' tabindex='-1' aria-label='<b>", html_text)


if __name__ == "__main__":
    unittest.main()

"""Agreed five in one week: keyboard focus and field labels.

Hand calculation first (Decimal, same week as test_week_five3049):
materials claim cum ends 6,000.00, diary labor 96/80 and equipment
16/12, purchase payable 15,000, cost forecast 270,000 with margin
30,000, claim nets 44,200 then 7,650. After that week, a contractor
working by keyboard alone opens each of the five screens: the focus
must be visible (a :focus-visible outline in the page CSS), tab
order must be the natural document order (no tabindex reordering;
-1 on the main landmark is the skip-link target and never enters
tab order),
and every visible form control must carry an associated label
(for/id, a wrapping label, or aria-label) so its name is announced.
Buttons and links must have text. The week totals stay on screen.
"""

import unittest
from html.parser import HTMLParser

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


class _Audit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.label_fors: set[str] = set()
        self.controls: list[tuple[str, dict[str, str | None], bool]] = []
        self.tabindexes: list[str] = []
        self.empty_clickables: list[str] = []
        self._label_depth = 0
        self._clickable: list[list[str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if "tabindex" in attr:
            self.tabindexes.append(attr["tabindex"] or "")
        if tag == "label":
            self._label_depth += 1
            if attr.get("for"):
                self.label_fors.add(attr["for"] or "")
        if tag in ("input", "select", "textarea"):
            if (attr.get("type") or "").lower() != "hidden":
                self.controls.append((tag, attr, self._label_depth > 0))
        if tag in ("button", "a"):
            self._clickable.append([tag, ""])

    def handle_endtag(self, tag: str) -> None:
        if tag == "label" and self._label_depth:
            self._label_depth -= 1
        if tag in ("button", "a") and self._clickable:
            kind, text = self._clickable.pop()
            if kind == tag and not text.strip():
                self.empty_clickables.append(kind)

    def handle_data(self, data: str) -> None:
        if self._clickable:
            self._clickable[-1][1] += data


class WeekFiveKeyboard3242Test(WeekFiveTest):
    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_five_screens_keyboard_focus_and_labels(self) -> None:
        super().test_five_together_one_week()
        for screen in SCREENS:
            with self.subTest(screen=screen):
                html_text = self.get(f"/contracts/1/{screen}")
                self.assertIn(TOTALS[screen], html_text)
                self.assertRegex(
                    html_text,
                    r":focus-visible[^{]*\{[^}]*outline\s*:",
                    "no visible keyboard focus outline",
                )
                audit = _Audit()
                audit.feed(html_text)
                self.assertEqual(
                    [t for t in audit.tabindexes if t.strip() not in ("", "0", "-1")],
                    [],
                    "tabindex reorders keyboard navigation",
                )
                self.assertEqual(audit.empty_clickables, [])
                unlabelled = [
                    f"{tag} name={attr.get('name')}"
                    for tag, attr, wrapped in audit.controls
                    if not wrapped
                    and not (attr.get("aria-label") or "").strip()
                    and (attr.get("id") or "") not in audit.label_fors
                ]
                self.assertEqual(unlabelled, [], f"unlabelled controls on {screen}")
                self.assertGreater(len(audit.controls), 0)


class ExistingLabelPairTest(unittest.TestCase):
    """An existing for/id pair is the field's name; adding an
    aria-label on top would override the label text a screen
    reader announces, so such controls are left exactly as written.
    """

    def render(self, body: str) -> str:
        status, _, payload, _ = page("t", body)
        self.assertEqual(status, 200)
        return payload.decode("utf-8")

    def test_existing_for_id_pair_gets_no_aria_label(self) -> None:
        html_text = self.render(
            "<label for='qty-id'>Quantity</label><input id='qty-id' name='qty' placeholder='how many'>"
        )
        self.assertIn("<label for='qty-id'>Quantity</label>", html_text)
        self.assertNotRegex(html_text, r"<input[^>]*aria-label")

    def test_label_after_control_still_counts_as_associated(self) -> None:
        html_text = self.render("<input id='rate-id' name='rate'><label for='rate-id'>Rate</label>")
        self.assertNotRegex(html_text, r"<input[^>]*aria-label")

    def test_unassociated_control_still_gets_aria_label(self) -> None:
        html_text = self.render(
            "<label for='other-id'>Other</label><input id='mine' name='qty' placeholder='how many'>"
        )
        self.assertIn("aria-label='how many'", html_text)

    def test_plain_preceding_label_still_pairs(self) -> None:
        html_text = self.render("<label>Quantity</label><input name='qty'>")
        audit = _Audit()
        audit.feed(html_text)
        self.assertEqual(len(audit.controls), 1)
        _, attr, wrapped = audit.controls[0]
        self.assertFalse(wrapped)
        self.assertIn(attr.get("id") or "", audit.label_fors)
        self.assertNotRegex(html_text, r"<input[^>]*aria-label")


if __name__ == "__main__":
    unittest.main()

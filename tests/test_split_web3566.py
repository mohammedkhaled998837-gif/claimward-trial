"""Guard: web.py split by job, each file under 500 lines, surface unchanged."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "claimward"


class SplitWeb3566Tests(unittest.TestCase):
    def test_web_files_under_500_and_mixin_composition_separate(self) -> None:
        main = ROOT / "web.py"
        mixins = ROOT / "web_mixins.py"
        self.assertLess(len(main.read_text(encoding="utf-8").splitlines()), 500)
        self.assertTrue(mixins.exists(), "page-mixin composition lives in its own module")
        self.assertLess(len(mixins.read_text(encoding="utf-8").splitlines()), 500)
        self.assertIn("class PageMixins(", mixins.read_text(encoding="utf-8"))
        bases = main.read_text(encoding="utf-8").split("class App(")[1].split("):")[0].split()
        self.assertEqual(bases, ["WebSecurityMixin,", "PageMixins,"])

    def test_app_surface_unchanged(self) -> None:
        from claimward.pages.common import _add_months
        from claimward.web import App, parse_body, parse_multipart
        from claimward.web import _add_months as web_add_months
        from claimward.web_http import parse_body as http_parse_body
        from claimward.web_http import parse_multipart as http_parse_multipart
        from claimward.web_mixins import PageMixins
        from claimward.web_security import WebSecurityMixin

        self.assertIs(web_add_months, _add_months)
        self.assertIs(parse_body, http_parse_body)
        self.assertIs(parse_multipart, http_parse_multipart)
        self.assertEqual(App.__bases__, (WebSecurityMixin, PageMixins))
        for name in ("handle", "_handle", "_metrics", "_inject_csrf", "_check_post_security"):
            self.assertTrue(callable(getattr(App, name)), name)


if __name__ == "__main__":
    unittest.main()

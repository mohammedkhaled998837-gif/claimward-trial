"""Changelog guard: 0.3.0 names the cleanup, 0.2.0 the closing work."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ChangelogTest(unittest.TestCase):
    def test_020_names_closing_work(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        section = " ".join(text.split("## [0.2.0] - 2026-12-31", 1)[1].split("## [0.1.0]", 1)[0].split())
        for needle in (
            "### Added",
            "### Changed",
            "### Fixed",
            "/metrics",
            "local error tracking",
            "docker-compose.yml",
            "devcontainer",
            "500 lines",
            "contract's rounding rule",
            "exchange rate",
            "Windows-1256",
            "RFI",
            "cost to complete",
            "lead sentence",
        ):
            self.assertIn(needle, section)

    def test_020_claims_no_unmerged_or_external_service(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        section = " ".join(text.split("## [0.2.0] - 2026-12-31", 1)[1].split("## [0.1.0]", 1)[0].split())
        for banned in ("Sentry", "deployed"):
            self.assertNotIn(banned, section)

    def test_030_names_the_cleanup_only(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        section = " ".join(text.split("## [0.3.0] - 2026-12-31", 1)[1].split("## [0.2.0]", 1)[0].split())
        for needle in (
            "### Changed",
            "Cleanup only, no new feature",
            "Register groups K-V",
            "no differing register",
            "explicitly instead of a star import",
            "imports at the top of the file",
            "global lock in `web.py` is unchanged",
            "explicit decorator above each of the 677 protected functions",
            "identical by name and type",
            "refuses an archived contract",
            "Ten named `except Exception` clauses",
            "refusal and reply text is unchanged",
        ):
            self.assertIn(needle, section)
        for banned in ("### Added", "### Fixed", "Sentry", "deployed"):
            self.assertNotIn(banned, section)


if __name__ == "__main__":
    unittest.main()

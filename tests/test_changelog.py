"""Changelog guard: Unreleased names the closing work, honestly."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ChangelogTest(unittest.TestCase):
    def test_unreleased_names_closing_work(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        unreleased = " ".join(text.split("## [Unreleased]", 1)[1].split("## [0.1.0]", 1)[0].split())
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
        ):
            self.assertIn(needle, unreleased)

    def test_unreleased_claims_no_unmerged_or_external_service(self) -> None:
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        unreleased = " ".join(text.split("## [Unreleased]", 1)[1].split("## [0.1.0]", 1)[0].split())
        for banned in ("Sentry", "deployed"):
            self.assertNotIn(banned, unreleased)


if __name__ == "__main__":
    unittest.main()

"""Dependency documentation guard: pins, lock files, audit, updates.

The setup chapter and README must name the same checks CI runs and the same
files the repository actually carries, so the documented process cannot
drift from the real one.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADING = "### الاعتماديات وتدقيقها وتحديثها — Dependencies, audit and updates"


def docs_text() -> str:
    parts = []
    for name in ("README.md", "docs/setup-and-running.md", "docs/README.ar.md"):
        parts.append((ROOT / name).read_text(encoding="utf-8"))
    return "\n".join(parts)


class DependencyDocsTest(unittest.TestCase):
    def test_readme_documents_pins_locks_and_audit(self) -> None:
        text = docs_text()
        self.assertEqual(text.count(HEADING), 1)
        for needle in (
            "openpyxl==3.1.5",
            "structlog==26.1.0",
            "requirements.lock",
            "requirements-dev.lock",
            "uv.lock",
            "uv lock --check",
            "pip-audit -r requirements.lock",
            "PyPI",
            "Dependabot",
            "pyproject.toml",
        ):
            self.assertIn(needle, text)

    def test_documented_files_and_ci_steps_exist(self) -> None:
        for name in ("requirements.lock", "requirements-dev.lock", "uv.lock", "pyproject.toml"):
            self.assertTrue((ROOT / name).is_file(), name)
        ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("uv lock --check", ci)
        self.assertIn("pip-audit -r requirements.lock", ci)
        dependabot = (ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8")
        self.assertIn("package-ecosystem: pip", dependabot)
        self.assertIn("package-ecosystem: github-actions", dependabot)
        self.assertIn("interval: weekly", dependabot)

    def test_no_automatic_update_claim(self) -> None:
        english = (ROOT / "docs" / "setup-and-running.md").read_text(encoding="utf-8")
        section = english.split("## Dependencies, audit and updates", 1)[1].split("\n## ", 1)[0]
        self.assertIn("not applied automatically", section)
        arabic = (ROOT / "docs" / "README.ar.md").read_text(encoding="utf-8")
        arabic_section = arabic.split(HEADING, 1)[1].split("\n## ", 1)[0]
        self.assertIn("لا تُطبَّق تلقائيًا", arabic_section)


if __name__ == "__main__":
    unittest.main()

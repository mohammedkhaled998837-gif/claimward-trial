"""The repository contains the product only.

No personal name in any text file (except LICENSE and
pyproject.toml), and no internal work notes: review reports,
checklists for the builders, plans, build specs, or process labels
in code and test comments.  Forbidden strings are assembled at run
time so this file itself stays clean.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {"LICENSE", "pyproject.toml"}
SKIP_DIRS = {".git", ".venv", "__pycache__"}
TEXT_SUFFIXES = {".py", ".md", ".toml", ".txt", ".csv", ".lock", ""}


def _forbidden():
    name = "kha" + "led"
    name_ar = "خا" + "لد"
    patterns = [
        re.compile(name, re.I),
        re.compile(name_ar),
        re.compile(r"\b(?:" + "break" + r"er|task|review)[ -]?\d", re.I),
        re.compile("fail" + "-first", re.I),
        re.compile("work" + "tree", re.I),
        re.compile("day" + "-run", re.I),
        re.compile(r"\bCW-[A-Z]"),
        re.compile("full" + r" suite \d", re.I),
        re.compile(
            r"docs/(?:hand-calculation|review|" + "day" + r"-run|" + "break" + r"er|month-depth|multi-contract-build|"
            r"price-build|undo-correct|design-review|"
            r"subcontractors-review)"
        ),
    ]
    return patterns


def _bad_doc_name(name):
    if name == "claim-document-checklist.md":
        return False
    return bool(
        re.search(
            r"(?:review|" + "break" + r"er|" + "day" + r"-run|-plan|"
            r"-checklist|build-spec|"
            r"hand-calculation)",
            name,
        )
    )


class RepoHygieneTest(unittest.TestCase):
    def test_product_only(self):
        problems = []
        patterns = _forbidden()
        for path in sorted(ROOT.rglob("*")):
            rel = path.relative_to(ROOT)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            if path.is_dir():
                continue
            if rel.parts[0] == "docs" and _bad_doc_name(path.name):
                problems.append(f"internal note file: {rel}")
            if rel.as_posix() in ALLOWED:
                continue
            if path.suffix not in TEXT_SUFFIXES:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for pattern in patterns:
                if pattern.search(text):
                    problems.append(f"{rel}: matches {pattern.pattern!r}")
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()

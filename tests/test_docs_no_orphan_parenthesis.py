"""No documentation page opens a paragraph with a lone parenthesis.

When the Arabic lead sentences were removed, many pages were left
with only the English parenthetical that used to follow the lead
sentence.  A paragraph (or the text right after a heading) must
start with its sentence, not with that orphaned parenthesis.
Parentheses that continue a sentence from the previous line are
ordinary prose and are not flagged.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def orphan_lines(path: Path) -> list[str]:
    found: list[str] = []
    in_code = False
    at_paragraph_start = True
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            at_paragraph_start = False
            continue
        if in_code:
            continue
        if not stripped:
            at_paragraph_start = True
            continue
        if at_paragraph_start and stripped.startswith("("):
            found.append(f"{path.name}:{number}: {stripped}")
        # A heading is followed by a new paragraph even without a
        # blank line between them.
        at_paragraph_start = stripped.startswith("#")
    return found


class DocsOrphanParenthesisTest(unittest.TestCase):
    def test_no_docs_page_opens_a_paragraph_with_a_parenthesis(self) -> None:
        orphans: list[str] = []
        for page in sorted((ROOT / "docs").glob("*.md")):
            orphans.extend(orphan_lines(page))
        self.assertEqual([], orphans)


if __name__ == "__main__":
    unittest.main()

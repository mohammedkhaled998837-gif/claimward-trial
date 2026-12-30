"""Program code carries no assert: asserts vanish under python -O,
so a check the user or another window can reach must refuse by name
in every run mode, and a mypy-only narrowing must raise through the
present() helper instead."""

import ast
import unittest
from pathlib import Path

from claimward.store_identity import present


class NoAsserts5695Test(unittest.TestCase):
    def test_no_assert_in_program_code(self):
        root = Path(__file__).resolve().parent.parent / "claimward"
        found = []
        for path in sorted(root.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Assert):
                    found.append(f"{path.relative_to(root)}:{node.lineno}")
        self.assertEqual(found, [])

    def test_present_refuses_none_by_name(self):
        with self.assertRaises(ValueError) as ctx:
            present(None, "occasion_date")
        self.assertIn("occasion_date", str(ctx.exception))
        self.assertIn("refused", str(ctx.exception))

    def test_present_returns_value(self):
        self.assertEqual(present(7, "entry_id"), 7)
        self.assertEqual(present("", "reference"), "")


if __name__ == "__main__":
    unittest.main()

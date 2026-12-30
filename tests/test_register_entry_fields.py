"""Register ENTRY_FIELDS must name real columns, never object reprs."""

import pathlib
import re
import unittest


class RegisterEntryFieldsTest(unittest.TestCase):
    def test_no_object_repr_in_package_source(self):
        package = pathlib.Path(__file__).resolve().parent.parent / "claimward"
        offenders = [
            path.name
            for path in sorted(package.glob("*.py"))
            if re.search(r"<ast\.\w+ object", path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(offenders, [])

    def test_entry_fields_are_identifiers(self):
        package = pathlib.Path(__file__).resolve().parent.parent / "claimward"
        bad = []
        for path in sorted(package.glob("store_*.py")):
            text = path.read_text(encoding="utf-8")
            for block in re.findall(r"ENTRY_FIELDS = \((.*?)\)", text, re.S):
                for name in re.findall(r'"([^"]*)"', block):
                    if not name.isidentifier():
                        bad.append((path.name, name))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()

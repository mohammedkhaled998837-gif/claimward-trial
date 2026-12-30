"""Measurement-sheet notes past 50,000 characters in an imported
measurement file are refused by name with the row number, like the
screen form; at the limit they are kept as written."""

import unittest

from claimward import importing


def _file(notes: str, code: str = "101") -> bytes:
    return f"code,current_qty,notes\n{code},10,{notes}\n".encode()


class SheetNotesCapImportTest(unittest.TestCase):
    def test_notes_over_limit_refused_naming_row_and_length(self):
        rows, errors, _info = importing.parse_measurements("m.csv", _file("x" * 50001), ["101"])
        self.assertEqual(rows, [])
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["row"], 2)
        self.assertIn("50001", errors[0]["message"])
        self.assertIn("50000", errors[0]["message"])
        self.assertIn("nothing was saved", errors[0]["message"])

    def test_notes_at_limit_kept_as_written(self):
        rows, errors, _info = importing.parse_measurements("m.csv", _file("y" * 50000), ["101"])
        self.assertEqual(errors, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["notes"], "y" * 50000)

    def test_over_limit_notes_reported_with_other_row_errors(self):
        rows, errors, _info = importing.parse_measurements("m.csv", _file("z" * 50001, code="999"), ["101"])
        self.assertEqual(rows, [])
        messages = [e["message"] for e in errors if e["row"] == 2]
        self.assertTrue(any("unknown item_code" in m for m in messages), messages)
        self.assertTrue(any("50001" in m for m in messages), messages)


if __name__ == "__main__":
    unittest.main()

"""Compact YYYYMMDD as-of dates judge the same day on every Python.

Python 3.11+ ``date.fromisoformat`` accepts ``20270112``; 3.10 refuses
it, so screens that promise the compact form must parse it explicitly
instead of depending on the interpreter version.
"""

from __future__ import annotations

import unittest
from datetime import date

from claimward.store_fields import iso_or_compact_date


class CompactDates3406Tests(unittest.TestCase):
    def test_compact_and_dashed_judge_the_same_day(self) -> None:
        self.assertEqual(iso_or_compact_date("20270112"), date(2027, 1, 12))
        self.assertEqual(iso_or_compact_date("2027-01-12"), date(2027, 1, 12))
        self.assertEqual(iso_or_compact_date("20280115"), date(2028, 1, 15))

    def test_impossible_and_other_shapes_refused(self) -> None:
        for raw in ("20271301", "2027-13-01", "12/01/2027", "2027-1-12", "2027112", ""):
            with self.assertRaises(ValueError, msg=raw):
                iso_or_compact_date(raw)


if __name__ == "__main__":
    unittest.main()

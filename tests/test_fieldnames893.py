"""Numeric-but-not-digit spellings of numbered fields refuse by name.

Only the canonical ASCII field (current_1, alloc_1, line_qty_1) is
read back, so a typed value under a spelling whose suffix is numeric
without being digits -- a Chinese numeral, a Roman numeral, a vulgar
fraction -- would otherwise be dropped unnamed while the canonical
value saves.  Every such field is refused naming the field and the
value; a blank one entered nothing and stays harmless, and a suffix
with no numeric character at all is a different field, not a
spelling of a numbered one.
"""

import unittest

from claimward.field_names import noncanonical_numbered_field_error, numbered_field

PREFIXES = ("current", "cum", "alloc", "qty", "sheet", "line_qty", "line_rate")
NUMERIC_SUFFIXES = ("一", "Ⅻ", "½", "1一", "一1", "〇")


class NumericFieldNamesTest(unittest.TestCase):
    def test_numeric_non_digit_suffix_refused_named(self):
        for prefix in PREFIXES:
            for suffix in NUMERIC_SUFFIXES:
                field = f"{prefix}_{suffix}"
                with self.subTest(field=field):
                    self.assertEqual(numbered_field(field, PREFIXES), (prefix, None))
                    error = noncanonical_numbered_field_error(field, "999893", PREFIXES, "quantity")
                    self.assertIsNotNone(error)
                    self.assertIn(field, error)
                    self.assertIn("999893", error)
                    self.assertIn("Nothing was saved", error)

    def test_blank_numeric_suffix_harmless(self):
        for prefix in PREFIXES:
            field = f"{prefix}_一"
            with self.subTest(field=field):
                self.assertIsNone(noncanonical_numbered_field_error(field, "", PREFIXES, "quantity"))

    def test_empty_suffix_refused_named_blank_harmless(self):
        for prefix in PREFIXES:
            field = f"{prefix}_"
            with self.subTest(field=field):
                self.assertEqual(numbered_field(field, PREFIXES), (prefix, None))
                error = noncanonical_numbered_field_error(field, "999913", PREFIXES, "quantity")
                self.assertIsNotNone(error)
                self.assertIn(field, error)
                self.assertIn("999913", error)
                self.assertIn("Nothing was saved", error)
                self.assertIsNone(noncanonical_numbered_field_error(field, "", PREFIXES, "quantity"))

    def test_canonical_and_non_numeric_suffix_untouched(self):
        self.assertIsNone(noncanonical_numbered_field_error("current_1", "5", PREFIXES, "quantity"))
        self.assertIsNone(noncanonical_numbered_field_error("current_index_im", "5", PREFIXES, "quantity"))
        self.assertIsNone(noncanonical_numbered_field_error("qty_deducted", "5", PREFIXES, "quantity"))


if __name__ == "__main__":
    unittest.main()

"""Guard: shared table reading split by job, each file under 500 lines.

The CSV job -- encoding choice and strict decoding, delimiter
detection, physical line starts -- lives in ``importing_csv``;
``importing_table`` keeps header aliases, strict cell values and
item-code identity, and re-exports the CSV names so every existing
caller is unchanged.
"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "claimward"

CSV_NAMES = (
    "ENCODINGS",
    "_decode_csv",
    "csv_text_and_delimiter",
    "csv_directive_offset",
    "_rows_from_csv",
    "_rows_from_csv_with_lines",
)


class SplitImporting3565Tests(unittest.TestCase):
    def test_table_files_under_500_and_csv_job_separate(self) -> None:
        main = ROOT / "importing_table.py"
        csv_module = ROOT / "importing_csv.py"
        self.assertLess(len(main.read_text(encoding="utf-8").splitlines()), 500)
        self.assertTrue(csv_module.exists(), "CSV job lives in its own module")
        self.assertLess(len(csv_module.read_text(encoding="utf-8").splitlines()), 500)
        self.assertIn("def _decode_csv", csv_module.read_text(encoding="utf-8"))
        self.assertNotIn("def _decode_csv", main.read_text(encoding="utf-8"))

    def test_table_surface_unchanged(self) -> None:
        from claimward import importing, importing_csv, importing_table

        for name in CSV_NAMES:
            self.assertIs(getattr(importing_table, name), getattr(importing_csv, name), name)
        self.assertIs(importing._decode_csv, importing_csv._decode_csv)
        self.assertIs(importing.ENCODINGS, importing_csv.ENCODINGS)
        self.assertIsInstance(importing_table.HEADER_ALIASES, dict)
        for name in (
            "file_hash",
            "header_width",
            "value_beyond_header",
            "parse_date",
            "parse_file_number",
            "read_table",
            "read_table_with_lines",
            "open_table",
        ):
            self.assertTrue(callable(getattr(importing_table, name)), name)


if __name__ == "__main__":
    unittest.main()

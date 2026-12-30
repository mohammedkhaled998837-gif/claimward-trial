"""Importing the bill of quantities (المقايسة), measurements, consultant
deductions and variation orders.

Rules that matter to the engineer checking a file at month end:

* **All** errors are reported at once, each with its row number, so the
  file is fixed in one pass instead of one error per attempt.
* A file with any error imports nothing, and the result says
  "0 imported" — never success when nothing was imported.
* CSV encoding is the user's explicit choice (UTF-8 or Windows-1256,
  the encoding Excel on Windows writes Arabic in).  Decoding is strict:
  a file that is not valid in the chosen encoding is rejected with a
  clear message.  No character is ever silently dropped or replaced.
* The delimiter is detected from the header (comma or semicolon) and
  reported back, so a semicolon file either imports correctly with the
  delimiter shown or is rejected saying the delimiter is wrong.
* Headers may be Arabic or English (both appear in real files);
  description may arrive as separate Arabic/English columns.  Two
  columns claiming the same field (``code`` twice, ``qty`` beside
  ``quantity``) are refused naming both, because either value could
  be the one that counts; a column the importer does not know is a
  named decision to confirm, never silently dropped with its values.
* Numbers in files are plain ASCII decimals.  Arabic-Indic digits,
  thousands separators and text such as ``TBD`` are reported as errors
  with their row number, never silently read as zero or guessed.
* Dates are exactly ISO ``YYYY-MM-DD`` or day-first ``DD/MM/YYYY``;
  anything else is an error with a row number, never a guessed date.
* An empty required cell is an error with its row number; it is never
  filled with a program value.
* A published tender BOQ's title rows, section rows, summary/total
  rows and repeated header are named decisions for the user to
  confirm — never silently skipped, never imported as items — and a
  stated total must equal the sum of quantity x rate
  (fixtures/published/README.md).

The implementation is split by job -- ``importing_table`` (shared
table reading), ``importing_boq``, ``importing_measurements``,
``importing_deductions`` and ``importing_variations`` -- and every
name is re-exported here so existing callers are unchanged.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from datetime import date, datetime
from decimal import Decimal

from .importing_boq import parse_boq
from .importing_csv import _rows_from_csv
from .importing_deductions import parse_deductions
from .importing_measurements import (
    MAX_SHEET_COUNT,
    MAX_SHEET_SHORT_CHARS,
    _sheet_decimal,
    parse_measurements,
    sheet_dimensions_mismatch,
    sheet_field_errors,
)
from .importing_table import (
    _ALIAS_TO_FIELD,
    _NUMBER_RE,
    ENCODINGS,
    HEADER_ALIASES,
    _canonical_codes,
    _cell,
    _code_key,
    _code_text,
    _decode_csv,
    _description,
    _header_problems,
    _is_blank_row,
    _map_headers,
    _rows_from_xlsx,
    file_hash,
    parse_date,
    parse_file_number,
    read_table,
)
from .importing_variations import parse_variation
from .money import ZERO
from .store_contracts import identity_key

__all__ = [
    "ENCODINGS",
    "HEADER_ALIASES",
    "MAX_SHEET_COUNT",
    "MAX_SHEET_SHORT_CHARS",
    "ZERO",
    "_ALIAS_TO_FIELD",
    "_NUMBER_RE",
    "_canonical_codes",
    "_cell",
    "_code_key",
    "_code_text",
    "_decode_csv",
    "_description",
    "_header_problems",
    "_is_blank_row",
    "_map_headers",
    "_rows_from_csv",
    "_rows_from_xlsx",
    "_sheet_decimal",
    "csv",
    "date",
    "datetime",
    "Decimal",
    "file_hash",
    "hashlib",
    "identity_key",
    "io",
    "parse_boq",
    "parse_date",
    "parse_deductions",
    "parse_file_number",
    "parse_measurements",
    "parse_variation",
    "re",
    "read_table",
    "sheet_dimensions_mismatch",
    "sheet_field_errors",
]

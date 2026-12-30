"""CSV text reading for file imports.

Encoding choice and strict decoding (UTF-8 or Windows-1256, never a
character lost), Excel ``sep=`` directive and delimiter detection,
and rows with their physical start lines.  Split out of
``importing_table`` by job; that module re-exports every name here
for existing callers.
"""

from __future__ import annotations

import csv
import io
import re
from typing import Any

ENCODINGS = {
    "utf-8": "UTF-8",
    "windows-1256": "Windows-1256 (Excel عربي على ويندوز)",
}


def _decode_csv(data: bytes, encoding: str) -> str:
    if encoding not in ENCODINGS:
        raise ValueError(
            "choose the file encoding explicitly: UTF-8 or Windows-1256 (اختر ترميز الملف: UTF-8 أو Windows-1256)"
        )
    if data.startswith(b"%PDF-"):
        # The consultant's PDF picked in the CSV import. Its
        # binary streams carry NUL bytes, so it would otherwise
        # be refused as "looks UTF-16", the wrong name: no
        # encoding choice turns a PDF into CSV rows.
        raise ValueError(
            "the file is a PDF document, not CSV text — export "
            "the sheet as CSV UTF-8 or Windows-1256 and import "
            "again; 0 imported. "
            "(الملف مستند PDF، مش نص CSV — صدّر الشيت CSV "
            "UTF-8 أو Windows-1256 واستورد تاني؛ ما دخلش حاجة)"
        )
    if data.startswith((b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a")):
        # A photo of a delivery note or diary page (JPEG/PNG/GIF)
        # picked in the CSV import. Its binary data carries NUL
        # bytes, so it would otherwise be refused as "looks
        # UTF-16", the wrong name: no encoding choice turns a
        # photo into CSV rows.
        raise ValueError(
            "the file is an image (a photo), not CSV text — type "
            "or export the rows as CSV UTF-8 or Windows-1256 and "
            "import again; 0 imported. "
            "(الملف صورة، مش نص CSV — اكتب الصفوف أو صدّرها CSV "
            "UTF-8 أو Windows-1256 واستورد تاني؛ ما دخلش حاجة)"
        )
    if data.startswith((b"PK\x03\x04", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")):
        # The Excel workbook itself (.xlsx is a ZIP, old .xls an
        # OLE compound file) picked in the CSV import. Its NUL
        # bytes would otherwise be refused as "looks UTF-16",
        # the wrong name: no encoding choice fixes a workbook.
        raise ValueError(
            "the file is an Excel workbook (.xlsx/.xls), not CSV "
            "text — save the sheet as CSV UTF-8 or Windows-1256 "
            "and import again; 0 imported. "
            "(الملف كتاب إكسيل، مش نص CSV — احفظ الشيت CSV "
            "UTF-8 أو Windows-1256 واستورد تاني؛ ما دخلش حاجة)"
        )
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        # Excel "Unicode Text" saves UTF-16 with this mark. It is
        # neither offered encoding: windows-1256 would decode it
        # to NUL-garbled text, and utf-8 failing must not send
        # the user to windows-1256, which fails too.
        raise ValueError(
            "the file is UTF-16 (Excel Unicode Text), which is "
            "neither UTF-8 nor Windows-1256 — save it as CSV "
            "UTF-8 or Windows-1256 and import again; 0 imported. "
            "(الملف UTF-16، مش UTF-8 ولا Windows-1256 — احفظه "
            "CSV UTF-8 أو Windows-1256 واستورد تاني؛ ما دخلش حاجة)"
        )
    if b"\x00" in data:
        # UTF-16 without its mark (some editors/tools save it so)
        # is neither offered encoding either: windows-1256 would
        # decode it to NUL-garbled text and a misleading header
        # error. A NUL byte never occurs in CSV text.
        raise ValueError(
            "the file looks UTF-16 (it contains NUL bytes), which is "
            "neither UTF-8 nor Windows-1256 — save it as CSV "
            "UTF-8 or Windows-1256 and import again; 0 imported. "
            "(الملف شكله UTF-16، مش UTF-8 ولا Windows-1256 — احفظه "
            "CSV UTF-8 أو Windows-1256 واستورد تاني؛ ما دخلش حاجة)"
        )
    if encoding != "utf-8" and data.startswith(b"\xef\xbb\xbf"):
        # The mark is a signature: Excel "CSV UTF-8" wrote it, so
        # the file is UTF-8 whatever was picked. Refuse by name
        # instead of gluing the mark to the first header name.
        raise ValueError(
            "the file starts with the UTF-8 byte order mark, so it is "
            "UTF-8 — choose UTF-8 and import again; 0 imported. "
            "(الملف بيبدأ بعلامة UTF-8، فهو UTF-8 — اختر UTF-8 "
            "واستورد تاني؛ ما دخلش حاجة)"
        )
    if encoding == "windows-1256":
        # A UTF-8 Arabic file without the mark decodes cleanly as
        # windows-1256 into mojibake, so the wrong choice would
        # import garbled names silently. Genuine windows-1256
        # Arabic cannot be valid UTF-8 (its letters sit outside
        # the continuation range), so valid UTF-8 carrying Arabic
        # is UTF-8 whatever was picked.
        try:
            as_utf8 = data.decode("utf-8")
        except UnicodeDecodeError:
            as_utf8 = ""
        if sum("\u0600" <= char <= "\u06ff" for char in as_utf8) >= 2:
            raise ValueError(
                "the file is UTF-8 Arabic text, not Windows-1256 — "
                "choose UTF-8 and import again; 0 imported. "
                "(الملف عربي UTF-8، مش Windows-1256 — اختر UTF-8 "
                "واستورد تاني؛ ما دخلش حاجة)"
            )
    codec = "utf-8-sig" if encoding == "utf-8" else "cp1256"
    try:
        return data.decode(codec)  # strict: no character is ever lost
    except UnicodeDecodeError:
        other = "Windows-1256" if encoding == "utf-8" else "UTF-8"
        raise ValueError(
            f"the file is not valid {ENCODINGS[encoding]} — "
            f"0 imported. If Excel on Windows saved the Arabic text, "
            f"choose {other} and import again. "
            f"(الملف مش {ENCODINGS[encoding]} سليم — ما دخلش حاجة)"
        ) from None


def csv_text_and_delimiter(text: str) -> tuple[str, str]:
    """(text without any Excel directive, delimiter) for a CSV file.

    Excel on Windows writes a ``sep=<char>`` directive as the first
    line when its list separator is not a comma; that line names
    the delimiter and is not the header. A directive naming a
    separator the header does not use is refused by name instead
    of surfacing as a misleading header error. Without a
    directive the delimiter is read from the header row itself.
    """
    lines = text.splitlines()
    first_line = lines[0].strip().lstrip("\ufeff") if lines else ""
    directive = re.fullmatch(r"sep=(.)", first_line)
    if directive:
        delimiter = directive.group(1)
        header = lines[1] if len(lines) > 1 else ""
        if delimiter not in ",;\t" or delimiter not in header:
            raise ValueError(
                f"the file starts with the Excel directive sep={delimiter}, "
                "but its header row does not use that separator — "
                "0 imported. Save it from Excel again or remove the "
                "sep= line and import again. "
                f"(الملف بيبدأ بتوجيه إكسيل sep={delimiter} بس سطر "
                "العناوين مش بيستخدم الفاصل ده — ما دخلش حاجة)"
            )
        # Drop only the directive line, byte for byte after it, so
        # quoted fields spanning lines survive untouched.
        rest = re.split(r"\r\n|\r|\n", text, maxsplit=1)
        return (rest[1] if len(rest) > 1 else ""), delimiter
    commas = first_line.count(",")
    semicolons = first_line.count(";")
    if semicolons > commas:
        return text, ";"
    if commas > 0:
        return text, ","
    if "\t" in first_line:
        return text, "\t"
    raise ValueError(
        "could not find a delimiter (comma or semicolon) in the "
        "header row — the delimiter looks wrong; 0 imported. "
        "(الفاصل بين الأعمدة مش واضح: لازم فاصلة أو فاصلة منقوطة)"
    )


def csv_directive_offset(text: str) -> int:
    """Physical lines an Excel ``sep=`` directive occupies (0 or 1).

    ``csv_text_and_delimiter`` drops that line, so error line
    numbers counted in the remaining text sit one line above the
    file the engineer opens unless this offset is added back.
    """
    lines = text.splitlines()
    first_line = lines[0].strip().lstrip("\ufeff") if lines else ""
    return 1 if re.fullmatch(r"sep=(.)", first_line) else 0


def _rows_from_csv(data: bytes, encoding: str) -> tuple[list[list[Any]], str]:
    rows, delimiter, _starts = _rows_from_csv_with_lines(data, encoding)
    return rows, delimiter


def _rows_from_csv_with_lines(data: bytes, encoding: str) -> tuple[list[list[Any]], str, list[int]]:
    decoded = _decode_csv(data, encoding)
    offset = csv_directive_offset(decoded)
    text, delimiter = csv_text_and_delimiter(decoded)
    # newline="" lets the csv module itself split CRLF, LF and the
    # CR-only endings of Excel's "CSV (Macintosh)" save; the
    # default StringIO translation raises csv.Error on CR alone.
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    rows: list[list[Any]] = []
    starts: list[int] = []
    previous_end = 0
    for row in reader:
        # A quoted Excel cell (Alt+Enter) spans physical lines:
        # the record starts after the previous record ended, not
        # at its record count, so an error names the line in the
        # file the engineer opens.
        starts.append(offset + previous_end + 1)
        rows.append(row)
        previous_end = reader.line_num
    return rows, delimiter, starts

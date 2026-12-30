"""Shared table reading for file imports.

Arabic/English header aliases, strict cell values (dates, plain
ASCII decimals) and item-code identity.  CSV encoding choice,
delimiter detection and row reading live in ``importing_csv`` and
are re-exported here.  The job-specific parsers -- BOQ,
measurements, deductions, variation orders -- build on these
helpers; ``claimward.importing`` re-exports every name for existing
callers.
"""

from __future__ import annotations

import hashlib
import io
import re
from collections.abc import Iterable, Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from .importing_csv import ENCODINGS as ENCODINGS
from .importing_csv import _decode_csv as _decode_csv
from .importing_csv import _rows_from_csv, _rows_from_csv_with_lines
from .importing_csv import csv_directive_offset as csv_directive_offset
from .importing_csv import csv_text_and_delimiter as csv_text_and_delimiter
from .store_contracts import identity_key

HEADER_ALIASES = {
    "code": {
        "code",
        "item code",
        "item",
        "item no",
        "item no.",
        "رقم البند",
        "كود البند",
        "كود",
        "الكود",
        "بند",
        "رقم",
        "مسلسل",
    },
    "description": {
        "description",
        "item description",
        "description of work",
        "description of works",
        "بيان",
        "البيان",
        "وصف",
        "الوصف",
        "بيان الأعمال",
        "اسم البند",
    },
    "description_ar": {"description ar", "البيان بالعربي", "بيان عربي"},
    "description_en": {"description en", "البيان بالإنجليزي"},
    "unit": {"unit", "وحدة", "الوحدة"},
    "qty": {
        "qty",
        "quantity",
        "boq quantity",
        "qty ordered",
        "ordered qty",
        "quantity ordered",
        "est qty",
        "estimated qty",
        "estimated quantity",
        "est. qty",
        "كمية",
        "الكمية",
        "كمية المقايسة",
        "الكمية بالمقايسة",
    },
    "rate": {
        "rate",
        "unit rate",
        "price",
        "unit price",
        "rate ($) (gst ex)",
        "unit price ($) (gst ex)",
        "سعر",
        "السعر",
        "فئة",
        "الفئة",
        "سعر الوحدة",
    },
    "total": {"total", "amount", "amount ($) (gst ex)", "إجمالي", "الإجمالي", "القيمة", "جملة"},
    "claim_no": {"claim no", "claim number", "claim", "رقم المستخلص", "مستخلص"},
    "current_qty": {
        "current qty",
        "current quantity",
        "quantity current",
        "this month",
        "كمية حالية",
        "الكمية الحالية",
        "كمية الشهر",
    },
    "cum_qty": {
        "cumulative qty",
        "cumulative quantity",
        "cum qty",
        "cumulative measured quantity",
        "quantity claimed cumulative",
        "كمية تراكمية",
        "الكمية التراكمية",
        "إجمالي الكمية",
        "الكمية الإجمالية",
    },
    "location": {"location", "axis", "مكان", "المكان", "محور", "المحور", "الموقع"},
    "dimensions": {"dimensions", "dimension", "أبعاد", "الأبعاد", "مقاسات"},
    "count": {"count", "عدد", "العدد", "تكرار"},
    "measured_on": {"date", "measured on", "measured date", "deduction date", "تاريخ", "التاريخ", "تاريخ الحصر"},
    "measured_by": {"measured by", "by", "قام بالحصر", "الحاصر", "بواسطة"},
    "qty_deducted": {"qty deducted", "quantity deducted", "كمية مخصومة", "الكمية المخصومة", "خصم كمية"},
    "amount_deducted": {"amount deducted", "deduction amount", "مبلغ مخصوم", "قيمة الخصم", "خصم مبلغ"},
    "certified_cum_qty": {"quantity certified cumulative", "certified cumulative qty"},
    "reason": {"reason", "سبب", "السبب", "سبب الخصم", "ملاحظات", "notes"},
    "reason_ar": {"reason ar"},
    "reason_en": {"reason en"},
    "vo_number": {"vo number", "variation number", "رقم أمر التغيير"},
    "status": {"status", "الحالة"},
    "approval_date": {"approval date", "تاريخ الاعتماد"},
    "approval_ref": {"approval ref", "approval reference", "مرجع الاعتماد"},
    "rate_basis": {"rate basis", "أساس الفئة"},
}

_ALIAS_TO_FIELD = {}
for _field, _aliases in HEADER_ALIASES.items():
    for _alias in _aliases:
        _ALIAS_TO_FIELD[_alias.strip().lower()] = _field

_NUMBER_RE = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")


def file_hash(data: bytes) -> str:
    """Content identity of an uploaded file (duplicate-import guard)."""
    return hashlib.sha256(data).hexdigest()


def _normalize_header(cell: object) -> str:
    return " ".join(str(cell).strip().lower().replace("_", " ").split())


def _map_headers(header_row: Sequence[Any]) -> dict[str, int]:
    mapping = {}
    for index, cell in enumerate(header_row):
        if cell is None:
            continue
        field = _ALIAS_TO_FIELD.get(_normalize_header(cell))
        if field and field not in mapping:
            mapping[field] = index
    return mapping


def _header_problems(header_row: Sequence[Any], header_line: int) -> tuple[list[dict[str, Any]], list[str]]:
    """(errors, unknown_names) for one header row.

    A second column for a field already claimed — the same header
    twice or two aliases such as ``qty`` and ``quantity`` — is a hard
    error naming both columns: picking the first would silently lose
    the second column's values, and either could be the figure that
    counts.  A non-empty header the importer does not know, or an
    unnamed column between named ones, is a decision for the user to
    confirm in the preview, so its values are never dropped without
    a word.  Trailing empty header cells are spreadsheet padding,
    not columns.
    """
    errors, unknown = [], []
    width = 0
    for index, cell in enumerate(header_row):
        if cell is not None and str(cell).strip():
            width = index + 1
    claimed: dict[str, tuple[int, str]] = {}
    for index in range(width):
        cell = header_row[index]
        name = "" if cell is None else str(cell).strip()
        field = _ALIAS_TO_FIELD.get(_normalize_header(name)) if name else None
        if field is None:
            label = name or f"(column {index + 1}, no header)"
            unknown.append(label)
            shown_ar = f"({name!r}) " if name else "(من غير عنوان) "
            shown = f"({name!r}) " if name else "(no header) "
            errors.append(
                {
                    "row": header_line,
                    "kind": "decision",
                    "decision": "unknown_column",
                    "message": f"رفض — العمود {index + 1} {shown_ar}"
                    "مش عمود المستورد ده بيقراه — أكّد إن قيمه مش جزء من "
                    "المقايسة قبل الاستيراد، أو سمّيه بعنوان معروف؛ "
                    "0 اتستورد لحد ما تقرر. "
                    f"column {index + 1} {shown}"
                    "is not a column this importer reads — "
                    "confirm its values are not part of the "
                    "BOQ before importing, or rename it to a "
                    "known header; 0 imported until you decide",
                }
            )
        elif field in claimed:
            first_index, first_name = claimed[field]
            errors.append(
                {
                    "row": header_line,
                    "message": f"رفض — عنوان مكرر للحقل {field}: "
                    f"{first_name!r} و{name!r} في العمودين "
                    f"{first_index + 1} و{index + 1} الاتنين "
                    "بيطالبوا بنفس الحقل — أنهي قيمة تتحسب ملتبس، "
                    "فشيل عمود أو سمّيه تاني؛ 0 اتستورد. "
                    f"duplicate header for {field}: "
                    f"{first_name!r} and {name!r} in columns "
                    f"{first_index + 1} and {index + 1} both "
                    "claim the same field — which value counts "
                    "is ambiguous, so remove or rename one "
                    "column; 0 imported",
                }
            )
        else:
            claimed[field] = (index, name)
    return errors, unknown


def header_width(header: Sequence[Any]) -> int:
    """Named width of a header row: trailing empty header cells
    are spreadsheet padding (Excel saves them when cells beyond
    the data are formatted), not columns."""
    width = len(header)
    while width and not str(header[width - 1] or "").strip().lstrip("\ufeff"):
        width -= 1
    return width


def value_beyond_header(row: Sequence[Any], width: int) -> str | None:
    """First non-empty value past the named header, if any: it
    sits in a column with no header and must be refused by
    name, never dropped silently as padding."""
    for cell in row[width:]:
        # Only a truly empty cell is padding: a numeric 0 from
        # Excel is a value like any other, not falsy emptiness.
        text = "" if cell is None else str(cell).strip()
        if text:
            return text
    return None


def parse_date(value: object, field: str = "date") -> str:
    """Accept exactly ISO and DD/MM/YYYY; reject anything else."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value or "").strip()
    if not text:
        raise ValueError(f"{field}: التاريخ ناقص — missing date")
    # Exactly YYYY-MM-DD or DD/MM/YYYY: single-digit parts are not
    # silently reinterpreted into a different-looking date.
    if not (re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text) or re.fullmatch(r"[0-9]{2}/[0-9]{2}/[0-9]{4}", text)):
        raise ValueError(
            f"{field}: تاريخ غير صالح {value!r} (الصيغ المقبولة YYYY-MM-DD أو DD/MM/YYYY) — "
            f"invalid date {value!r} (accepted formats: YYYY-MM-DD or DD/MM/YYYY)"
        )
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(
        f"{field}: تاريخ غير صالح {value!r} (الصيغ المقبولة YYYY-MM-DD أو DD/MM/YYYY) — "
        f"invalid date {value!r} (accepted formats: YYYY-MM-DD or DD/MM/YYYY)"
    )


def parse_file_number(value: object, field: str) -> Decimal:
    """Strict number from a file: plain ASCII decimal, nothing guessed."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValueError(f"رفض — {field}: ناقص (الخانة فاضية) و0 اتستورد. {field}: missing (empty cell); 0 imported")
    if isinstance(value, bool):
        raise ValueError(f"رفض — {field}: مش رقم: {value!r} و0 اتستورد. {field}: not a number: {value!r}; 0 imported")
    if isinstance(value, int):
        result = Decimal(value)
        if abs(result) > Decimal("999999999999999"):
            raise ValueError(
                f"رفض — {field}: القيمة كبيرة زيادة: {value!r} و0 اتستورد. "
                f"{field}: magnitude too large: {value!r}; 0 imported"
            )
        return result
    if isinstance(value, float):
        return Decimal(repr(value))
    text = str(value).strip()
    if not _NUMBER_RE.match(text):
        raise ValueError(
            f"رفض — {field}: مش رقم عشري ASCII صريح: {value!r} "
            "(الأرقام العربية المشرقية وفواصل الآلاف والنص بيترفضوا، "
            "مش بيتخمّنوا) و0 اتستورد. "
            f"{field}: not a plain ASCII decimal number: {value!r} "
            "(Arabic-Indic digits, thousands separators and text are "
            "reported, never guessed); 0 imported"
        )
    result = Decimal(text)
    if abs(result) > Decimal("999999999999999"):
        raise ValueError(
            f"رفض — {field}: القيمة كبيرة زيادة ({value!r})؛ راجع الأصفار الزيادة — السطر اترفض و0 اتستورد. "
            f"{field}: magnitude too large ({value!r}); check for extra zeros — row rejected, 0 imported"
        )
    return result


def _rows_from_xlsx(data: bytes) -> tuple[list[list[Any]], None]:
    try:
        import openpyxl
    except ImportError:
        raise ValueError(
            "رفض — قراية .xlsx محتاجة openpyxl؛ ثبّت ملف القفل المثبت (شوف README) "
            "أو احفظ الورقة CSV و0 اتستورد. "
            "reading .xlsx needs openpyxl; install the pinned lock file (see README) "
            "or save the sheet as CSV; 0 imported"
        ) from None
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        sheet = workbook.active
        rows: list[list[Any]] = [list(row) for row in sheet.iter_rows(values_only=True)]
        workbook.close()
    except Exception:
        raise ValueError(
            "رفض — الملف مش مصنف .xlsx صالح (مقطوع أو مش جدول بيانات) — 0 اتستورد والإجماليات ما اتغيرتش. "
            "file is not a valid .xlsx workbook (truncated or not a spreadsheet) — 0 imported, totals unchanged"
        ) from None
    return rows, None


def read_table(filename: str | None, data: bytes, encoding: str = "utf-8") -> tuple[list[list[Any]], str | None]:
    """Return (rows, delimiter).  Delimiter is None for .xlsx."""
    lower = (filename or "").lower()
    if lower.endswith(".xlsx"):
        return _rows_from_xlsx(data)
    if lower.endswith(".csv") or lower.endswith(".txt"):
        return _rows_from_csv(data, encoding)
    raise ValueError(
        f"رفض — الملف {filename!r} مش مدعوم: استخدم .xlsx أو .csv — 0 اتستورد. "
        f"unsupported file {filename!r}: use .xlsx or .csv — 0 imported"
    )


def read_table_with_lines(
    filename: str | None, data: bytes, encoding: str = "utf-8"
) -> tuple[list[list[Any]], str | None, list[int]]:
    """Return (rows, delimiter, physical start line of each row)."""
    lower = (filename or "").lower()
    if lower.endswith(".xlsx"):
        rows, delimiter = _rows_from_xlsx(data)
        return rows, delimiter, list(range(1, len(rows) + 1))
    if lower.endswith(".csv") or lower.endswith(".txt"):
        return _rows_from_csv_with_lines(data, encoding)
    raise ValueError(
        f"رفض — الملف {filename!r} مش مدعوم: استخدم .xlsx أو .csv — 0 اتستورد. "
        f"unsupported file {filename!r}: use .xlsx or .csv — 0 imported"
    )


def open_table(
    filename: str | None, data: bytes, encoding: str
) -> tuple[list[list[Any]], dict[str, int], dict[str, Any], list[dict[str, Any]] | None]:
    """Open an import file for a job parser: (table, header mapping,
    info, errors).  Errors is None when the table is ready; otherwise
    it is the parser's whole answer and nothing was imported."""
    info: dict[str, Any] = {"delimiter": None, "encoding": encoding}
    try:
        table, delimiter, starts = read_table_with_lines(filename, data, encoding)
        info["delimiter"] = delimiter
        info["line_starts"] = starts
    except ValueError as exc:
        return [], {}, info, [{"row": 0, "message": str(exc)}]
    if not table:
        return [], {}, info, [{"row": 0, "message": "رفض — الملف فاضي — 0 اتستورد. the file is empty — 0 imported"}]
    return table, _map_headers(table[0]), info, None


def _cell(row: Sequence[Any], mapping: dict[str, int], field: str) -> Any:
    index = mapping.get(field)
    if index is None or index >= len(row):
        return None
    value = row[index]
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def _code_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _code_key(code: object) -> str:
    """Item identity ignores letter case, surrounding spaces,
    zero-width characters and composed vs decomposed accents
    (breakers 249/433): 'D1', ' d1 ' and 'D<ZWSP>1' are one item,
    never two split items — the same identity VO lines use."""
    return str(identity_key(code))


def _canonical_codes(codes: Iterable[object]) -> dict[str, str | None]:
    """Map identity-keyed code -> the item's own spelling.  A legacy
    contract already split into case variants maps to None: naming
    either spelling is ambiguous and must be refused, not guessed."""
    mapping: dict[str, str | None] = {}
    for code in codes:
        spelling = str(code).strip()
        if not spelling:
            continue
        key = _code_key(spelling)
        if key in mapping and mapping[key] != spelling:
            mapping[key] = None
        else:
            mapping.setdefault(key, spelling)
    return mapping


def _is_blank_row(row: Sequence[Any]) -> bool:
    # A truly empty line.  A row of empty cells (,,,,,) is a broken
    # record with every required field empty, not a blank line.
    return len(row) <= 1 and all(cell is None or str(cell).strip() == "" for cell in row)


def _description(row: Sequence[Any], mapping: dict[str, int]) -> str:
    parts = []
    for field in ("description_ar", "description", "description_en"):
        value = _cell(row, mapping, field)
        if value:
            parts.append(str(value).strip())
    return " — ".join(parts)

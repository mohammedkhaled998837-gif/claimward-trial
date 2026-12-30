"""Bill-of-quantities (المقايسة) file parsing.

Published tender shapes -- title rows, section rows, summary/total
rows and a repeated header -- are named decisions for the user to
confirm, never silently skipped and never imported as items; a stated
total must equal the sum of quantity x rate.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import Any

from .importing_table import (
    _canonical_codes,
    _cell,
    _code_key,
    _code_text,
    _description,
    _header_problems,
    _is_blank_row,
    _map_headers,
    parse_file_number,
    read_table,
)
from .store_identity import name_too_long, reason_too_long


def parse_boq(
    filename: str | None,
    data: bytes,
    existing_codes: Iterable[object] = (),
    encoding: str = "utf-8",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Parse a BOQ file.  Returns (rows, errors, info).

    ``errors`` covers *every* problem with its row number; callers must
    import nothing (0 imported) when it is non-empty.  ``info`` carries
    the detected delimiter and the encoding used, for display.
    """
    info: dict[str, Any] = {"delimiter": None, "encoding": encoding, "unknown_columns": []}
    try:
        table, delimiter = read_table(filename, data, encoding)
        info["delimiter"] = delimiter
    except ValueError as exc:
        return [], [{"row": 0, "message": str(exc)}], info
    errors: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    if not table:
        return [], [{"row": 0, "message": "the file is empty — 0 imported"}], info
    mapping = _map_headers(table[0])
    header_index = 0
    required_fields = ("code", "unit", "qty", "rate")
    if not all(f in mapping for f in required_fields):
        # Title rows above the header (merged Excel title): find the
        # real header, but never guess silently — the user confirms.
        for candidate in range(1, min(6, len(table))):
            candidate_map = _map_headers(table[candidate])
            if all(f in candidate_map for f in required_fields):
                mapping = candidate_map
                header_index = candidate
                info["header_line"] = candidate + 1
                break
    # Effective header width: spreadsheet rows are padded with empty
    # cells to the widest row, so trailing empty header cells are not
    # columns.  A data row with a value beyond the last named column
    # has the wrong number of fields.
    header_width = 0
    for index, cell in enumerate(table[header_index]):
        if cell is not None and str(cell).strip():
            header_width = index + 1
    has_description = any(f in mapping for f in ("description", "description_ar", "description_en"))
    header_errors, unknown_columns = _header_problems(table[header_index], header_index + 1)
    info["unknown_columns"] = unknown_columns
    errors.extend(header_errors)
    for required in ("code", "unit", "qty", "rate"):
        if required not in mapping:
            errors.append(
                {
                    "row": 1,
                    "message": f"missing column: {required} (headers found: {[c for c in table[0] if c]})",
                }
            )
    if not has_description:
        errors.append({"row": 1, "message": "missing column: description (description_ar/description_en)"})
    if any(e.get("kind") != "decision" for e in errors):
        # Missing or duplicate columns: no row value can be trusted
        # to the right field, so nothing is previewed as importable.
        # Unknown columns alone are decisions and fall through.
        return [], errors, info
    if header_index:
        errors.append(
            {
                "row": header_index + 1,
                "kind": "decision",
                "decision": "header_line",
                "message": f"السطر 1 مش سطر العناوين المتوقع؛ العناوين شكلها في السطر "
                f"{header_index + 1} والأسطر 1-{header_index} شكلها عناوين رئيسية. "
                "أكّد سطر العناوين قبل الاستيراد — صفر اتستورد لحد ما تقرر — "
                f"line 1 is not the expected header; the header "
                f"appears to be line {header_index + 1} and lines "
                f"1-{header_index} look like titles. Confirm the "
                f"header line before importing — 0 imported until "
                f"you decide",
            }
        )

    seen: dict[str, int] = {}
    blank_lines = []
    stated_totals = []
    existing = _canonical_codes(existing_codes)
    for offset, raw in enumerate(table[header_index + 1 :], start=header_index + 2):
        if _is_blank_row(raw) or (
            (filename or "").lower().endswith(".xlsx") and all(c is None or str(c).strip() == "" for c in raw)
        ):
            # Spreadsheet padding: a fully empty .xlsx row is not a
            # broken record (a CSV row of commas still is).
            blank_lines.append(offset)
            continue
        if any(c is not None and str(c).strip() for c in raw[header_width:]):
            field_count = header_width + sum(1 for c in raw[header_width:] if c is not None and str(c).strip())
            errors.append(
                {
                    "row": offset,
                    "message": f"wrong number of fields: {field_count} fields, expected {header_width}",
                }
            )
            continue
        code = _code_text(_cell(raw, mapping, "code"))
        description = _description(raw, mapping)
        unit = _cell(raw, mapping, "unit")
        # Published tender shape: summary/total block, a repeated
        # header, and section rows between items.  None is an item;
        # each is named for the user's decision, never silently
        # skipped and never imported (0 imported until confirmed).
        cells = [str(c).strip() for c in raw if c is not None and str(c).strip()]
        qty_cell = _cell(raw, mapping, "qty")
        rate_cell = _cell(raw, mapping, "rate")
        total_cell = _cell(raw, mapping, "total")
        repeated = _map_headers(raw)
        if all(f in repeated for f in required_fields) and any(
            f in repeated for f in ("description", "description_ar", "description_en")
        ):
            errors.append(
                {
                    "row": offset,
                    "kind": "decision",
                    "decision": "repeated_header",
                    "message": f"line {offset} repeats the header row — "
                    "confirm it is a repeated header, not an "
                    "item; 0 imported until you decide",
                }
            )
            continue
        total_label = next((c for c in cells if c.upper().startswith("TOTAL")), None)
        if total_label and rate_cell is None and (qty_cell is None or isinstance(qty_cell, str)):
            if total_cell is not None:
                try:
                    stated_totals.append((offset, parse_file_number(total_cell, "total")))
                except ValueError:
                    pass
            errors.append(
                {
                    "row": offset,
                    "kind": "decision",
                    "decision": "total_row",
                    "message": f"line {offset} looks like a total row "
                    f"({total_label!r}) — confirm it is the "
                    "file's stated total, not an item; "
                    "0 imported until you decide",
                }
            )
            continue
        if (
            len(cells) == 1
            and qty_cell is None
            and rate_cell is None
            and total_cell is None
            and not cells[0].replace(".", "", 1).isdigit()
        ):
            errors.append(
                {
                    "row": offset,
                    "kind": "decision",
                    "decision": "section_row",
                    "message": f"line {offset} is text only "
                    f"({cells[0][:80]!r}) with no code, "
                    "quantity, unit or rate — confirm it is a "
                    "section heading, not an item; "
                    "0 imported until you decide",
                }
            )
            continue
        if code and description and unit is None and qty_cell is None and rate_cell is None and total_cell is not None:
            try:
                stated_totals.append((offset, parse_file_number(total_cell, "total")))
            except ValueError:
                pass
            errors.append(
                {
                    "row": offset,
                    "kind": "decision",
                    "decision": "summary_row",
                    "message": f"line {offset} ({code!r}) carries an amount "
                    "with no quantity, unit or rate — confirm "
                    "it is a summary/carried total, not a lump-"
                    "sum item; 0 imported until you decide",
                }
            )
            continue
        row_errors = []
        if not code:
            row_errors.append("missing item_code (رقم البند) — empty cell")
        else:
            key = _code_key(code)
            if key in seen:
                row_errors.append(
                    f"duplicate item_code {code!r} "
                    f"(first occurrence row {seen[key]}; item codes "
                    "differing only in letter case, spaces or zero-width "
                    "characters are the same item)"
                )
            if key in existing:
                row_errors.append(
                    f"item_code {code!r} already exists in this contract"
                    + (f" as {existing[key]!r}" if existing[key] and existing[key] != code else "")
                )
            if key not in seen:
                # Register the first occurrence even when this row has
                # other errors (empty rate, ...), so a later repeat is
                # named as a duplicate in the same pass — all errors
                # at once.
                seen[key] = offset
        if not description:
            row_errors.append("missing description (both description_ar and description_en blank) — empty cell")
        if not unit:
            row_errors.append("missing unit (الوحدة) — empty cell")
        # A paste accident in a text column is refused by name with
        # the row, like every other name and written text: the code
        # and unit are short identity fields, the description is the
        # item's written text.
        row_errors.extend(
            e
            for e in (
                name_too_long("item_code", code),
                reason_too_long("item description", description),
                name_too_long("unit", str(unit).strip() if unit else ""),
            )
            if e
        )
        qty = rate = None
        try:
            qty = parse_file_number(_cell(raw, mapping, "qty"), "boq_quantity (الكمية)")
            if qty < 0:
                row_errors.append(f"negative boq_quantity: {qty}")
            elif qty == 0:
                row_errors.append("zero boq_quantity — a BOQ item must have a positive quantity")
        except ValueError as exc:
            row_errors.append(str(exc))
        try:
            rate = parse_file_number(_cell(raw, mapping, "rate"), "rate (الفئة)")
            if rate < 0:
                row_errors.append(f"negative rate: {rate}")
        except ValueError as exc:
            row_errors.append(str(exc))
        total_value = _cell(raw, mapping, "total")
        if total_value is not None and qty is not None and rate is not None:
            try:
                stated = parse_file_number(total_value, "total (إجمالي)")
                if abs(stated - qty * rate) > Decimal("0.01"):
                    row_errors.append(f"stated total {stated} does not equal quantity × rate = {qty * rate}")
            except ValueError as exc:
                row_errors.append(str(exc))
        if row_errors:
            errors.extend({"row": offset, "message": m} for m in row_errors)
            continue
        if rate == 0:
            errors.append(
                {
                    "row": offset,
                    "kind": "decision",
                    "decision": "zero_rate",
                    "message": f"item {code!r} is explicitly priced 0.00 — "
                    "confirm it is intentionally zero / covered by "
                    "other rates (GCC 45.4) before importing; "
                    "0 imported until you decide",
                }
            )
        rows.append(
            {
                "code": code,
                "description": description,
                "unit": str(unit).strip(),
                "qty": qty,
                "rate": rate,
                "row": offset,
            }
        )
    info["blank_lines"] = blank_lines
    info["stated_totals"] = stated_totals
    if rows and not any(e.get("kind") != "decision" for e in errors):
        items_total = sum(r["qty"] * r["rate"] for r in rows)
        for total_row, stated in stated_totals:
            if abs(stated - items_total) > Decimal("0.01"):
                errors.append(
                    {
                        "row": total_row,
                        "message": f"stated total {stated} on line "
                        f"{total_row} does not equal the sum "
                        f"of quantity × rate = {items_total} "
                        "— 0 imported",
                    }
                )
    if not rows and not errors:
        errors.append({"row": 0, "message": "no item rows found — 0 imported"})
    return rows, errors, info

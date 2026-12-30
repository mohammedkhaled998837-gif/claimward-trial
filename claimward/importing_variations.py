"""Variation-order file parsing.

One file carries one variation order: its number, status and
approval (date and reference are required when approved), and its
item lines with quantity deltas and rates.
"""

from __future__ import annotations

from typing import Any

from .importing_table import (
    _cell,
    _code_text,
    _description,
    _is_blank_row,
    _map_headers,
    parse_date,
    parse_file_number,
    read_table,
)
from .store_identity import name_too_long, reason_too_long


def parse_variation(
    filename: str | None, data: bytes, encoding: str = "utf-8"
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], dict[str, Any]]:
    """Variation-order file: one VO, its status/approval and item lines."""
    info = {"delimiter": None, "encoding": encoding}
    try:
        table, delimiter = read_table(filename, data, encoding)
        info["delimiter"] = delimiter
    except ValueError as exc:
        return None, [{"row": 0, "message": str(exc)}], info
    if not table:
        return None, [{"row": 0, "message": "the file is empty — 0 imported"}], info
    mapping = _map_headers(table[0])
    errors = []
    for required in ("vo_number", "status", "code", "qty", "rate"):
        if required not in mapping:
            errors.append({"row": 1, "message": f"missing column: {required}"})
    if errors:
        return None, errors, info
    vo = None
    lines = []
    for offset, raw in enumerate(table[1:], start=2):
        if _is_blank_row(raw):
            continue
        row_errors = []
        number = str(_cell(raw, mapping, "vo_number") or "").strip()
        status = str(_cell(raw, mapping, "status") or "").strip().lower()
        approval_date = ""
        if _cell(raw, mapping, "approval_date") is not None:
            try:
                approval_date = parse_date(_cell(raw, mapping, "approval_date"), "approval_date")
            except ValueError as exc:
                row_errors.append(str(exc))
        if vo is None:
            for label, value in (
                ("vo_number", number),
                ("approval_ref", str(_cell(raw, mapping, "approval_ref") or "").strip()),
            ):
                too_long = name_too_long(label, value)
                if too_long:
                    row_errors.append(too_long)
            if not number:
                row_errors.append("missing vo_number — empty cell")
            if not status:
                row_errors.append("missing status — empty cell; state approved or not approved, never assumed")
            elif status not in ("approved", "not approved", "pending"):
                row_errors.append(f"unknown status {status!r} (approved / not approved)")
            if status == "approved":
                if _cell(raw, mapping, "approval_date") is None:
                    row_errors.append("approved variation without approval_date — empty cell")
                if not str(_cell(raw, mapping, "approval_ref") or "").strip():
                    row_errors.append("approved variation without approval_ref — empty cell")
            vo = {
                "number": number,
                "approved": status == "approved",
                "approval_date": approval_date,
                "approval_ref": str(_cell(raw, mapping, "approval_ref") or ""),
                "title": str(_cell(raw, mapping, "rate_basis") or ""),
            }
        elif number and number != vo["number"]:
            row_errors.append(
                f"vo_number {number!r} differs from {vo['number']!r}; one file carries one variation order"
            )
        code = _code_text(_cell(raw, mapping, "code"))
        if not code:
            row_errors.append("missing item_code — empty cell")
        for too_long in (
            name_too_long("item_code", code),
            reason_too_long("item description", _description(raw, mapping)),
            name_too_long("unit", str(_cell(raw, mapping, "unit") or "").strip()),
        ):
            if too_long:
                row_errors.append(too_long)
        qty = rate = None
        try:
            qty = parse_file_number(_cell(raw, mapping, "qty"), "quantity")
        except ValueError as exc:
            row_errors.append(str(exc))
        if _cell(raw, mapping, "rate") is not None:
            try:
                rate = parse_file_number(_cell(raw, mapping, "rate"), "rate")
                if rate < 0:
                    row_errors.append(f"negative rate: {rate}")
            except ValueError as exc:
                row_errors.append(str(exc))
        if row_errors:
            errors.extend({"row": offset, "message": m} for m in row_errors)
            continue
        lines.append(
            {
                "code": code,
                "description": _description(raw, mapping),
                "unit": str(_cell(raw, mapping, "unit") or ""),
                "qty_delta": qty,
                "rate": rate,
                "row": offset,
            }
        )
    if vo is None and not errors:
        errors.append({"row": 0, "message": "no variation rows — 0 imported"})
    if vo is not None:
        vo["lines"] = lines
    return vo, errors, info

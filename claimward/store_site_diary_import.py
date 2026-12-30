"""Site diary CSV import: one row per resource line, day fields repeated.

Split from store_site_diary by job; behavior unchanged.  Any error
imports 0 days and names every bad line; a date already recorded is
an error, so the same file twice never doubles the diary.
"""

from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING, Any

from .importing_table import csv_directive_offset, csv_text_and_delimiter, header_width, value_beyond_header
from .store_site_diary import (
    _date,
    _hours,
    _insert_resources,
    _list_site_diary,
    _required,
    _resource,
    _text,
)

if TYPE_CHECKING:
    from .store import Store

SITE_DIARY_IMPORT_COLUMNS = (
    "diary_date",
    "weather",
    "stopped_hours",
    "work_done",
    "resource_kind",
    "resource_name",
    "count",
    "hours_each",
    "idle_hours",
)


def _import_site_diary(self: Store, contract_id: int, text: str) -> tuple[int, list[str], str]:
    """Import diary CSV: one row per resource line, day fields repeated.

    Returns (days imported, errors, delimiter).  Any error imports 0
    days and names every bad line; a date already recorded is an
    error, so the same file twice never doubles the diary.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return 0, ["file is empty — 0 imported"], ","
    offset = csv_directive_offset(text)
    text, delimiter = csv_text_and_delimiter(text)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    header_row = next(reader, [])
    header = [str(h or "").strip().lstrip("\ufeff") for h in header_row]
    width = header_width(header)
    header = header[:width]
    export_extra = ("status", "gross_hours", "productive_hours", "measurement_sheets", "delays")
    legacy_export = (
        "diary_date",
        "status",
        "weather",
        "stopped_hours",
        "work_done",
        "resource_kind",
        "resource_name",
        "count",
        "hours_each",
        "gross_hours",
        "idle_hours",
        "productive_hours",
        "measurement_sheets",
        "delays",
    )
    if (
        header != list(SITE_DIARY_IMPORT_COLUMNS)
        and header != [*SITE_DIARY_IMPORT_COLUMNS, *export_extra]
        and tuple(header) != legacy_export
    ):
        return (
            0,
            [
                f"line {offset + 1}: header must be "
                + delimiter.join(SITE_DIARY_IMPORT_COLUMNS)
                + f" (got {delimiter.join(header)})"
            ],
            delimiter,
        )
    errors: list[str] = []
    days: dict[str, dict[str, Any]] = {}
    existing = {r["diary_date"] for r in _list_site_diary(self, contract_id)}
    previous_end = reader.line_num
    for raw in reader:
        # Physical line in the file: a quoted work-done cell
        # (Alt+Enter) spans lines, and blank lines still count.
        index = offset + previous_end + 1
        previous_end = reader.line_num
        # An all-empty row is Excel padding from formatted cells
        # below the data, as in the materials import; a row with
        # one value and the rest empty still errors by line below.
        if not any(str(v or "").strip() for v in raw):
            continue
        stray = value_beyond_header(raw, width)
        if stray is not None:
            errors.append(
                f"رفض — يومية الموقع: سطر {index}: القيمة {stray!r} في عمود من غير عنوان (خانات أكتر من {width} عمود عنوان). line {index}: value {stray!r} sits in a column with no header "
                f"(more fields than the {width} header columns)"
            )
            continue
        row = {header[i]: str(raw[i] or "").strip() if i < len(raw) else "" for i in range(len(header)) if header[i]}
        try:
            diary_date = _date(row)
            weather, stopped, work_done, _ = (
                _required(row, "weather"),
                _hours(row, "stopped_hours"),
                _text(row, "work_done"),
                None,
            )
            status = row.get("status", "") or "standing"
            if status not in ("standing", "cancelled"):
                raise ValueError(
                    f"رفض — يومية الموقع: status {status!r} لازم تكون standing أو cancelled زي ما اتصدّرت. status {status!r} must be standing or cancelled as exported"
                )
            resource = _resource(
                row.get("resource_kind", ""),
                row.get("resource_name", ""),
                row.get("count", ""),
                row.get("hours_each", ""),
                row.get("idle_hours", ""),
            )
        except ValueError as exc:
            errors.append(f"رفض — يومية الموقع: سطر {index}: {exc}. line {index}: {exc}")
            continue
        if diary_date in existing:
            errors.append(
                f"رفض — يومية الموقع: سطر {index}: يومية {diary_date} مسجلة قبل كده — نفس التاريخ مرتين مرفوض. line {index}: diary {diary_date} is already recorded — same date twice refused"
            )
            continue
        day = days.get(diary_date)
        if day is None:
            days[diary_date] = {
                "weather": weather,
                "stopped_hours": stopped,
                "work_done": work_done,
                "status": status,
                "resources": [resource],
            }
        else:
            if (day["weather"], day["stopped_hours"], day["work_done"], day["status"]) != (
                weather,
                stopped,
                work_done,
                status,
            ):
                errors.append(
                    f"رفض — يومية الموقع: سطر {index}: خانات اليوم لـ{diary_date} مختلفة عن السطور اللي قبلها لنفس التاريخ. line {index}: day fields for {diary_date} disagree with the earlier rows for that date"
                )
                continue
            day["resources"].append(resource)
    if errors:
        return 0, errors, delimiter
    with self.immediate():
        for diary_date in sorted(days):
            day = days[diary_date]
            cur = self.conn.execute(
                "INSERT INTO site_diary_entries "
                "(contract_id, diary_date, weather, stopped_hours, work_done, status, history) "
                "VALUES (?,?,?,?,?,?,?)",
                (
                    contract_id,
                    diary_date,
                    day["weather"],
                    str(day["stopped_hours"]),
                    day["work_done"],
                    day["status"],
                    f"weather {day['weather']}; imported"
                    + (" as cancelled from CSV export" if day["status"] == "cancelled" else ""),
                ),
            )
            entry_id = cur.lastrowid
            assert entry_id is not None
            _insert_resources(self, entry_id, day["resources"])
        self.conn.commit()
    return len(days), [], delimiter

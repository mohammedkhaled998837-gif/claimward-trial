"""Sociologist supervision register (Appendix B(j)(ii)).

Progress reports include environmental and social
supervision: sociologist — days worked, number of partial
and full site inspections by area, highlights of
activities, reports to environmental and/or social
specialist/construction/site management (Appendix
B(j)(ii)).

Each entry is one sociologist in one reporting period:
the reference, sociologist and reporting period are
recorded as typed, days worked and partial/full
inspection counts as typed whole numbers (zero allowed;
negative or non-whole refused named), inspection areas
and highlights as typed text, and nothing is invented.
The source example areas are not a closed list.  Reports
state is chosen explicitly, never defaulted: reported
carries the reports as typed; not_reported carries no
text and is named sociologist reports not yet recorded
against Appendix B(j)(ii), and no period is invented.
Correction of the counts and reports state and
cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import (
    reason_text,
    required_field,
    supervision_correction_history,
    supervision_counts,
    supervision_reports,
)
from .store_identity import reason_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_STATES = ("reported", "not_reported")


_required = required_field


_reason = reason_text


_counts = supervision_counts
_reports = partial(
    supervision_reports,
    required_message="reported requires the reports as typed (Appendix B(j)(ii)) — refused, nothing stored",
)


ENTRY_FIELDS = (
    "reference",
    "sociologist",
    "reporting_period",
    "days_worked",
    "partial_inspections",
    "full_inspections",
    "inspection_areas",
    "highlights",
    "reports_state",
    "reports",
)


def _areas_highlights(fields: dict[str, Any], days: int, inspections: int) -> tuple[str, str]:
    areas = str(fields.get("inspection_areas") or "").strip()
    highlights = str(fields.get("highlights") or "").strip()
    if inspections > 0 and not areas:
        raise ValueError(
            "inspection_areas is required when inspections were "
            "done, by area as typed (Appendix B(j)(ii)) — refused, "
            "nothing stored"
        )
    if days > 0 and not highlights:
        raise ValueError(
            "highlights is required when days were worked, as typed (Appendix B(j)(ii)) — refused, nothing stored"
        )
    for name, text in (("inspection_areas", areas), ("highlights", highlights)):
        too_long = reason_too_long(name, text)
        if too_long:
            raise ValueError(too_long)
    return areas, highlights


def sociologist_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['sociologist']} {row['reporting_period']} "
        f"days {row['days_worked']} partial {row['partial_inspections']} "
        f"full {row['full_inspections']} areas {row['inspection_areas']} "
        f"highlights {row['highlights']}"
    )
    if row["reports_state"] == "reported":
        return f"{head} — reports: {row['reports']} (Appendix B(j)(ii))"
    return f"{head} — sociologist reports not yet recorded (Appendix B(j)(ii))"


def _list_sociologist(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM sociologist WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_sociologist(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM sociologist WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_sociologist(self, entry_id), "sociologist")


def _create_sociologist(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        sociologist = _required(fields, "sociologist")
        reporting_period = _required(fields, "reporting_period")
        days, full, partial = _counts(fields)
        areas, highlights = _areas_highlights(fields, days, full + partial)
        state, text = _reports(fields)
        refuse_duplicate_reference(_list_sociologist(self, contract_id), reference)
        history = (
            f"sociologist {sociologist}; period {reporting_period}; "
            f"days {days}; full {full}; partial {partial}; reports {state}"
        )
        return insert_entry(
            self.conn,
            "sociologist",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                sociologist,
                reporting_period,
                days,
                partial,
                full,
                areas,
                highlights,
                state,
                text,
                history,
            ),
        )


def _correct_sociologist(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        days, full, partial = _counts(fields)
        areas, highlights = _areas_highlights(fields, days, full + partial)
        state, text = _reports(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = supervision_correction_history(row, reason)
        update_entry(
            self.conn,
            "sociologist",
            (
                "days_worked",
                "partial_inspections",
                "full_inspections",
                "inspection_areas",
                "highlights",
                "reports_state",
                "reports",
                "history",
            ),
            (days, partial, full, areas, highlights, state, text, history),
            entry_id,
        )


def _set_sociologist_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "sociologist", _get_sociologist(self, entry_id), status, reason, "sociologist")


def _sociologist_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_sociologist(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "days_worked": sum(int(r["days_worked"]) for r in rows),
        "full_inspections": sum(int(r["full_inspections"]) for r in rows),
        "partial_inspections": sum(int(r["partial_inspections"]) for r in rows),
        "reported": sum(1 for r in rows if r["reports_state"] == "reported"),
        "not_reported": sum(1 for r in rows if r["reports_state"] == "not_reported"),
    }

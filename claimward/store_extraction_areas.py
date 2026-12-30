"""Extraction areas register (Appendix B(m)(iii)).

Progress reports give, under environmental mitigations,
for quarries, borrow areas, spoil areas, asphalt plants
and batch plants: the major activities undertaken in the
reporting period at each, and highlights of environmental
and social protection (land clearing, boundary marking,
topsoil salvage, traffic management, decommissioning
planning, decommissioning implementation)
(Appendix B(m)(iii)).

Each entry is one area in one reporting period: the
reference, reporting period, area name and major
activities are recorded as typed and nothing is invented.
Area type is chosen explicitly, never defaulted.
Protection state is chosen explicitly, never defaulted:
highlights carries the protection highlights as typed;
none_reported carries no text and is named no protection
highlights reported against Appendix B(m)(iii).
Correction of the area and protection fields and
cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, text_field
from .store_identity import reason_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_AREA_TYPES = ("quarry", "borrow_area", "spoil_area", "asphalt_plant", "batch_plant")
_STATES = ("highlights", "none_reported")


_required = required_field


_text = text_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "area_type",
    "area_name",
    "major_activities",
    "protection_state",
    "protection_highlights",
)


def _area(fields: dict[str, Any]) -> tuple[str, str, str, str, str]:
    area_type = str(fields.get("area_type") or "").strip()
    if area_type not in _AREA_TYPES:
        raise ValueError(
            f"area_type must be chosen explicitly as one of "
            f"{', '.join(_AREA_TYPES)} (got {area_type!r}); the "
            "area type is never assumed — refused, nothing stored"
        )
    area_name = _required(fields, "area_name")
    major_activities = _text(fields, "major_activities")
    state = str(fields.get("protection_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"protection_state must be chosen explicitly as "
            f"highlights or none_reported (got {state!r}); the "
            "protection standing is never assumed — refused, "
            "nothing stored"
        )
    highlights = str(fields.get("protection_highlights") or "").strip()
    if state == "none_reported":
        if highlights:
            raise ValueError(
                "none_reported carries no highlights text; name "
                "it highlights or clear the text — refused, "
                "nothing stored"
            )
        return area_type, area_name, major_activities, state, ""
    if not highlights:
        raise ValueError(
            "highlights requires the environmental and social "
            "protection highlights (land clearing, boundary "
            "marking, topsoil salvage, traffic management, "
            "decommissioning planning/implementation) "
            "(Appendix B(m)(iii)) — refused, nothing stored"
        )
    too_long = reason_too_long("protection_highlights", highlights)
    if too_long:
        raise ValueError(too_long)
    return area_type, area_name, major_activities, state, highlights


def extraction_area_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']} {row['area_type']} {row['area_name']}"
    if row["protection_state"] == "none_reported":
        return (
            f"{head} — major activities: {row['major_activities']}; "
            "no environmental/social protection highlights "
            "reported (Appendix B(m)(iii))"
        )
    return (
        f"{head} — major activities: {row['major_activities']}; "
        f"protection highlights: {row['protection_highlights']} "
        "(Appendix B(m)(iii))"
    )


def _list_extraction_areas(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM extraction_areas WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_extraction_area(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM extraction_areas WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_extraction_area(self, entry_id), "extraction area")


def _create_extraction_area(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        area_type, area_name, activities, state, highlights = _area(fields)
        refuse_duplicate_reference(_list_extraction_areas(self, contract_id), reference)
        history = f"period {reporting_period}; protection {state}"
        return insert_entry(
            self.conn,
            "extraction_areas",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                area_type,
                area_name,
                activities,
                state,
                highlights,
                history,
            ),
        )


def _correct_extraction_area(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        area_type, area_name, activities, state, highlights = _area(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected area (was protection {row['protection_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "extraction_areas",
            ("area_type", "area_name", "major_activities", "protection_state", "protection_highlights", "history"),
            (area_type, area_name, activities, state, highlights, history),
            entry_id,
        )


def _set_extraction_area_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "extraction_areas", _get_extraction_area(self, entry_id), status, reason, "extraction area"
        )


def _extraction_areas_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_extraction_areas(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "highlights": sum(1 for r in rows if r["protection_state"] == "highlights"),
        "none_reported": sum(1 for r in rows if r["protection_state"] == "none_reported"),
    }

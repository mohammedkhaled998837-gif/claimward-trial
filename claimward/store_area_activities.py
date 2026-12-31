"""Area activities register (SPD Appendix B(d)(ii)).

Progress reports identify major activities undertaken in
each area in the reporting period and highlights of
environmental and social protection (Appendix B(d)(ii)).

Each entry is one area in one reporting period: the
reference, area and reporting period are recorded as typed;
nothing is invented.  Activity state is chosen explicitly,
never defaulted: activities carries the major activities
and the environmental and social protection highlights as
typed -- the source examples (land clearing, boundary
marking, topsoil salvage, traffic management,
decommissioning planning, decommissioning implementation)
are examples, none invented as a closed list; none carries
no activity or highlight text and is named no major
activities in the area in the reporting period.  Correction
of the activity state and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store

_ACTIVITY_STATES = ("activities", "none")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "area",
    "reporting_period",
    "activity_state",
    "major_activities",
    "protection_highlights",
)


def _activity(fields: dict[str, Any]) -> tuple[str, str, str]:
    state = str(fields.get("activity_state") or "").strip()
    if state not in _ACTIVITY_STATES:
        raise ValueError(
            f"activity_state must be chosen explicitly as "
            f"activities or none (got {state!r}); major "
            "activities are reported, never assumed — refused, "
            "nothing stored"
        )
    if state == "none":
        carried = [
            name for name in ("major_activities", "protection_highlights") if str(fields.get(name) or "").strip()
        ]
        if carried:
            raise ValueError(
                f"none carries no {', '.join(carried)}; name "
                "it activities or clear those fields — refused, "
                "nothing stored"
            )
        return state, "", ""
    major_activities = _required(fields, "major_activities")
    protection_highlights = _required(fields, "protection_highlights")
    return state, major_activities, protection_highlights


def area_activity_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['area']} period {row['reporting_period']}"
    if row["activity_state"] == "none":
        return f"{head} — no major activities in the area in the reporting period (Appendix B(d)(ii))"
    return (
        f"{head}: major activities {row['major_activities']} — "
        f"environmental and social protection highlights "
        f"{row['protection_highlights']} (Appendix B(d)(ii))"
    )


def _list_area_activities(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "area_activities", contract_id, "reference")


def _get_area_activity(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "area_activities", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_area_activity(self, entry_id), "area activity")


@archived_guard("contract", "create_area_activity")
def _create_area_activity(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        area = _required(fields, "area")
        reporting_period = _required(fields, "reporting_period")
        state, major_activities, protection_highlights = _activity(fields)
        refuse_duplicate_reference(_list_area_activities(self, contract_id), reference)
        history = f"area {area}; period {reporting_period}; activity {state}"
        return insert_entry(
            self.conn,
            "area_activities",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                area,
                reporting_period,
                state,
                major_activities,
                protection_highlights,
                history,
            ),
        )


@archived_guard("area_activity", "correct_area_activity")
def _correct_area_activity(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        state, major_activities, protection_highlights = _activity(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected activity (was {row['activity_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "area_activities",
            ("activity_state", "major_activities", "protection_highlights", "history"),
            (state, major_activities, protection_highlights, history),
            entry_id,
        )


@archived_guard("area_activity", "set_area_activity_status")
def _set_area_activity_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "area_activities", _get_area_activity(self, entry_id), status, reason, "area activity"
        )


def _area_activity_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_area_activities(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "activities": sum(1 for r in rows if r["activity_state"] == "activities"),
        "none": sum(1 for r in rows if r["activity_state"] == "none"),
    }

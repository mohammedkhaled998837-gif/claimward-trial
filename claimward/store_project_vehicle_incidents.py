"""Project vehicle incidents register (Appendix B(l)(i)).

Progress reports give, for traffic, road safety and
vehicles/equipment, traffic and road safety incidents
and accidents involving project vehicles & equipment:
date, location, damage, cause, follow-up
(Appendix B(l)(i)).

Each entry is one incident or accident: the reference,
reporting period, vehicle/equipment, location, damage
and cause are recorded as typed and nothing is
invented, and the incident date must be a valid
YYYY-MM-DD date as typed.  Follow-up state is chosen
explicitly, never defaulted: done carries the follow-up
as typed; not_yet carries no follow-up text and is
named follow-up not yet recorded against
Appendix B(l)(i), and no interval is invented.
Correction of the incident fields and cancel/restore
need a written reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import follow_up_field, reason_text, required_field, text_field
from .store_register import (
    correct_incident_entry,
    create_vehicle_incident,
    get_entry,
    list_entries,
    set_entry_status,
    standing_entry,
)

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_text = text_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "incident_date",
    "vehicle_equipment",
    "location",
    "damage",
    "cause",
    "follow_up_state",
    "follow_up",
)


def _incident(fields: dict[str, Any]) -> tuple[str, str, str, str, str, str, str]:
    incident_date = str(fields.get("incident_date") or "").strip()
    try:
        date.fromisoformat(incident_date)
    except ValueError:
        raise ValueError(
            f"incident_date {incident_date!r} is not a YYYY-MM-DD date — refused, nothing stored"
        ) from None
    vehicle = _required(fields, "vehicle_equipment")
    location = _required(fields, "location")
    damage = _text(fields, "damage")
    cause = _text(fields, "cause")
    state, follow_up = follow_up_field(fields, "Appendix B(l)(i)")
    return incident_date, vehicle, location, damage, cause, state, follow_up


def project_vehicle_incident_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']} {row['incident_date']} "
        f"{row['vehicle_equipment']} at {row['location']}"
    )
    if row["follow_up_state"] == "not_yet":
        return f"{head} — damage: {row['damage']}; cause: {row['cause']}; follow-up not yet recorded (Appendix B(l)(i))"
    return f"{head} — damage: {row['damage']}; cause: {row['cause']}; follow-up: {row['follow_up']} (Appendix B(l)(i))"


def _list_project_vehicle_incidents(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "project_vehicle_incidents", contract_id, "reference")


def _get_project_vehicle_incident(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "project_vehicle_incidents", entry_id)


@archived_guard("contract", "create_project_vehicle_incident")
def _create_project_vehicle_incident(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        return create_vehicle_incident(
            self.conn,
            "project_vehicle_incidents",
            ENTRY_FIELDS,
            contract_id,
            reference,
            reporting_period,
            _incident(fields),
            _list_project_vehicle_incidents(self, contract_id),
        )


@archived_guard("project_vehicle_incident", "correct_project_vehicle_incident")
def _correct_project_vehicle_incident(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        correct_incident_entry(
            self.conn,
            "project_vehicle_incidents",
            ENTRY_FIELDS,
            standing_entry(_get_project_vehicle_incident(self, entry_id), "project vehicle incident"),
            _incident(fields),
            fields,
            entry_id,
        )


@archived_guard("project_vehicle_incident", "set_project_vehicle_incident_status")
def _set_project_vehicle_incident_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "project_vehicle_incidents",
            _get_project_vehicle_incident(self, entry_id),
            status,
            reason,
            "project vehicle incident",
        )


def _project_vehicle_incidents_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_project_vehicle_incidents(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "follow_up_done": sum(1 for r in rows if r["follow_up_state"] == "done"),
        "follow_up_not_yet": sum(1 for r in rows if r["follow_up_state"] == "not_yet"),
    }

"""Non-project vehicle incidents register (Appendix B(l)(ii)).

Progress reports give traffic and road safety incidents
and accidents involving non-project vehicles or property
(also reported under immediate metrics): date, location,
damage, cause, follow-up (Appendix B(l)(ii)).

Each entry is one incident: the reference, reporting
period, vehicle or property, location, damage and cause
are recorded as typed and the incident date must be a
valid date as typed; nothing is invented. Follow-up
state is chosen explicitly, never defaulted: done
carries the follow-up as typed; not_yet carries no
follow-up text and is named follow-up not yet recorded
against Appendix B(l)(ii), and no interval is invented.
Correction and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_fields import follow_up_field, reason_text, required_field, text_field
from .store_register import (
    correct_incident_entry,
    create_vehicle_incident,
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
    "vehicle_or_property",
    "location",
    "damage",
    "cause",
    "follow_up_state",
    "follow_up",
)


def _incident(fields: dict[str, Any]) -> tuple[str, str, str, str, str, str, str]:
    incident_date = _required(fields, "incident_date")
    try:
        date.fromisoformat(incident_date)
    except ValueError:
        raise ValueError(f"incident_date {incident_date!r} is not a valid date — refused, nothing stored") from None
    vehicle = _required(fields, "vehicle_or_property")
    location = _required(fields, "location")
    damage = _text(fields, "damage")
    cause = _text(fields, "cause")
    state, follow_up = follow_up_field(fields, "Appendix B(l)(ii)")
    return incident_date, vehicle, location, damage, cause, state, follow_up


def non_project_incidents_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']} {row['incident_date']} "
        f"{row['vehicle_or_property']} at {row['location']}; damage: "
        f"{row['damage']}; cause: {row['cause']}"
    )
    if row["follow_up_state"] == "not_yet":
        return f"{head}; follow-up not yet recorded (Appendix B(l)(ii))"
    return f"{head}; follow-up: {row['follow_up']} (Appendix B(l)(ii))"


def _list_non_project_incidents(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM non_project_incidents WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_non_project_incidents(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM non_project_incidents WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_non_project_incidents(self, entry_id), "non-project incident")


def _create_non_project_incidents(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        return create_vehicle_incident(
            self.conn,
            "non_project_incidents",
            ENTRY_FIELDS,
            contract_id,
            reference,
            reporting_period,
            _incident(fields),
            _list_non_project_incidents(self, contract_id),
        )


def _correct_non_project_incidents(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        correct_incident_entry(
            self.conn,
            "non_project_incidents",
            ENTRY_FIELDS,
            _standing_row(self, entry_id),
            _incident(fields),
            fields,
            entry_id,
        )


def _set_non_project_incidents_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "non_project_incidents",
            _get_non_project_incidents(self, entry_id),
            status,
            reason,
            "non-project incident",
        )


def _non_project_incidents_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_non_project_incidents(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "done": sum(1 for r in rows if r["follow_up_state"] == "done"),
        "not_yet": sum(1 for r in rows if r["follow_up_state"] == "not_yet"),
    }

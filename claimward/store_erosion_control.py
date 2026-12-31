"""Erosion control register (SPD Appendix B(m)(ii)).

Progress reports include environmental mitigations and
issues: erosion control — controls implemented by location,
status of water crossings, environmentalist inspections and
results, actions taken to resolve issues, emergency repairs
needed to control erosion/sedimentation (Appendix B(m)(ii)).

Each entry is one location in a reporting period: the
reference, reporting period, location, controls implemented,
status of water crossings, environmentalist inspections and
results and actions taken to resolve issues are recorded as
typed.  Emergency-repairs state is explicit, never
defaulted: needed carries the emergency repairs needed to
control erosion/sedimentation as typed; none_needed carries
no text and is named no emergency repairs needed against
Appendix B(m)(ii).  Correction and cancel/restore need a
written reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, reason_text, required_field, text_field
from .store_register import (
    get_entry,
    insert_metric_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_REPAIRS = ("needed", "none_needed")


_required = required_field


_long = text_field


_reason = reason_text


_choice = partial(choice_field, style="tuple_or_assumed")


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    location = _required(fields, "location")
    controls = _long(fields, "controls_implemented")
    crossings = _long(fields, "water_crossings_status")
    inspections = _long(fields, "inspections_results")
    actions = _long(fields, "actions_taken")
    repairs_state = _choice(fields, "emergency_repairs_state", _REPAIRS)
    repairs = str(fields.get("emergency_repairs") or "").strip()
    if repairs_state == "needed":
        repairs = _long(fields, "emergency_repairs")
    elif repairs:
        raise ValueError(
            "emergency_repairs_state none_needed carries no emergency_repairs "
            "text; name it needed, or clear the text — refused, nothing stored"
        )
    return {
        "location": location,
        "controls_implemented": controls,
        "water_crossings_status": crossings,
        "inspections_results": inspections,
        "actions_taken": actions,
        "emergency_repairs_state": repairs_state,
        "emergency_repairs": repairs,
    }


def erosion_control_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']}: erosion control at "
        f"{row['location']}, controls {row['controls_implemented']}, "
        f"water crossings {row['water_crossings_status']}, inspections "
        f"{row['inspections_results']}, actions {row['actions_taken']}"
    )
    if row["emergency_repairs_state"] == "needed":
        return f"{head} — emergency repairs needed: {row['emergency_repairs']} (Appendix B(m)(ii))"
    return f"{head} — no emergency repairs needed against Appendix B(m)(ii)"


def _list_erosion_control(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "erosion_control", contract_id, "reference")


def _get_erosion_control(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "erosion_control", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_erosion_control(self, entry_id), "erosion control")


_COLUMNS = (
    "location",
    "controls_implemented",
    "water_crossings_status",
    "inspections_results",
    "actions_taken",
    "emergency_repairs_state",
    "emergency_repairs",
)


@archived_guard("contract", "create_erosion_control")
def _create_erosion_control(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_erosion_control(self, contract_id), reference)
        history = (
            f"period {reporting_period}; location {metric['location']}; "
            f"emergency repairs {metric['emergency_repairs_state']}"
        )
        return insert_metric_entry(
            self.conn, "erosion_control", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


@archived_guard("erosion_control", "correct_erosion_control")
def _correct_erosion_control(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected location {row['location']}->{metric['location']}, "
            f"emergency repairs (was {row['emergency_repairs_state']})"
            f"->{metric['emergency_repairs_state']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "erosion_control", _COLUMNS, metric, history, entry_id)


@archived_guard("erosion_control", "set_erosion_control_status")
def _set_erosion_control_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "erosion_control", _get_erosion_control(self, entry_id), status, reason, "erosion control"
        )


def _erosion_control_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_erosion_control(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "needed": sum(1 for r in rows if r["emergency_repairs_state"] == "needed"),
        "none_needed": sum(1 for r in rows if r["emergency_repairs_state"] == "none_needed"),
    }

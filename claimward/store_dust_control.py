"""Dust control register (SPD Appendix B(m)(i)).

Progress reports include environmental mitigations and
issues: dust — number of working bowsers, number of
waterings/day, number of complaints, warnings given by
environmentalist, actions taken to resolve; highlights of
quarry dust control (covers, sprays, operational status);
% of rock/spoil lorries with covers, actions taken for
uncovered vehicles (Appendix B(m)(i)).

Each entry is one reporting period: the reference,
reporting period and environmentalist are recorded as
typed; working bowsers, waterings per day, complaints and
warnings given are typed whole numbers, zero allowed,
negative or non-whole refused named; quarry dust-control
highlights are recorded as typed.  Actions state is
explicit, never defaulted: taken carries the actions as
typed; not_yet carries no text and is named actions not
yet recorded, only when complaints or warnings stand
above zero; none_needed carries no text and is named no
actions needed, only when complaints and warnings are
both zero.  The covers percent is a typed whole number
from 0 to 100, never computed or invented.  Uncovered
vehicle actions state is explicit: taken carries the
actions as typed; not_yet carries no text and is named
uncovered vehicle actions not yet recorded, only below
100%; none_needed carries no text and is named no actions
needed for uncovered vehicles, only at 100%.  Correction
and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, reason_text, required_field, text_field, whole_field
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

_ACTIONS = ("taken", "not_yet", "none_needed")


_required = required_field


_long = text_field


_reason = reason_text


_choice = partial(choice_field, style="tuple_or_assumed")


_whole = whole_field


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    environmentalist = _required(fields, "environmentalist")
    bowsers = _whole(fields, "working_bowsers")
    waterings = _whole(fields, "waterings_per_day")
    complaints = _whole(fields, "complaints")
    warnings = _whole(fields, "warnings_given")
    actions_state = _choice(fields, "actions_state", _ACTIONS)
    actions_taken = str(fields.get("actions_taken") or "").strip()
    if actions_state == "taken":
        actions_taken = _long(fields, "actions_taken")
    elif actions_taken:
        raise ValueError(
            f"actions_state {actions_state} carries no actions_taken text; "
            "name it taken, or clear the text — refused, nothing stored"
        )
    if actions_state == "none_needed" and (complaints or warnings):
        raise ValueError(
            "actions_state none_needed with complaints or warnings above "
            "zero; name the actions taken or not yet recorded — refused, nothing stored"
        )
    if actions_state == "not_yet" and not (complaints or warnings):
        raise ValueError(
            "actions_state not_yet with no complaints and no warnings; name it none_needed — refused, nothing stored"
        )
    quarry_highlights = _long(fields, "quarry_highlights")
    covers_percent = _whole(fields, "covers_percent")
    if covers_percent > 100:
        raise ValueError(
            f"covers_percent {covers_percent} is above 100; a percent of "
            "lorries cannot pass 100 — refused, nothing stored"
        )
    uncovered_state = _choice(fields, "uncovered_state", _ACTIONS)
    uncovered_actions = str(fields.get("uncovered_actions") or "").strip()
    if uncovered_state == "taken":
        uncovered_actions = _long(fields, "uncovered_actions")
    elif uncovered_actions:
        raise ValueError(
            f"uncovered_state {uncovered_state} carries no uncovered_actions "
            "text; name it taken, or clear the text — refused, nothing stored"
        )
    if uncovered_state == "none_needed" and covers_percent < 100:
        raise ValueError(
            "uncovered_state none_needed below 100% covers; uncovered "
            "vehicles stand, name the actions taken or not yet recorded "
            "— refused, nothing stored"
        )
    if uncovered_state != "none_needed" and covers_percent == 100:
        raise ValueError(
            "covers_percent 100 leaves no uncovered vehicles; name "
            "uncovered_state none_needed — refused, nothing stored"
        )
    return {
        "environmentalist": environmentalist,
        "working_bowsers": bowsers,
        "waterings_per_day": waterings,
        "complaints": complaints,
        "warnings_given": warnings,
        "actions_state": actions_state,
        "actions_taken": actions_taken,
        "quarry_highlights": quarry_highlights,
        "covers_percent": covers_percent,
        "uncovered_state": uncovered_state,
        "uncovered_actions": uncovered_actions,
    }


def dust_control_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']}: dust control by "
        f"{row['environmentalist']}, {row['working_bowsers']} working "
        f"bowsers, {row['waterings_per_day']} waterings/day, "
        f"{row['complaints']} complaints, {row['warnings_given']} "
        f"warnings given by environmentalist"
    )
    if row["actions_state"] == "taken":
        actions = f"actions taken to resolve: {row['actions_taken']}"
    elif row["actions_state"] == "not_yet":
        actions = "actions to resolve not yet recorded against Appendix B(m)(i)"
    else:
        actions = "no actions needed to resolve"
    if row["uncovered_state"] == "taken":
        uncovered = f"actions taken for uncovered vehicles: {row['uncovered_actions']}"
    elif row["uncovered_state"] == "not_yet":
        uncovered = "uncovered vehicle actions not yet recorded against Appendix B(m)(i)"
    else:
        uncovered = "no actions needed for uncovered vehicles"
    return (
        f"{head}; {actions}; quarry dust control highlights: "
        f"{row['quarry_highlights']}; {row['covers_percent']}% of "
        f"rock/spoil lorries with covers; {uncovered} (Appendix B(m)(i))"
    )


def _list_dust_control(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "dust_control", contract_id, "reference")


def _get_dust_control(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "dust_control", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_dust_control(self, entry_id), "dust control")


_COLUMNS = (
    "environmentalist",
    "working_bowsers",
    "waterings_per_day",
    "complaints",
    "warnings_given",
    "actions_state",
    "actions_taken",
    "quarry_highlights",
    "covers_percent",
    "uncovered_state",
    "uncovered_actions",
)


@archived_guard("contract", "create_dust_control")
def _create_dust_control(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_dust_control(self, contract_id), reference)
        history = (
            f"period {reporting_period}; bowsers {metric['working_bowsers']}; "
            f"waterings/day {metric['waterings_per_day']}; complaints "
            f"{metric['complaints']}; warnings {metric['warnings_given']}; "
            f"actions {metric['actions_state']}; covers "
            f"{metric['covers_percent']}%; uncovered {metric['uncovered_state']}"
        )
        return insert_metric_entry(
            self.conn, "dust_control", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


@archived_guard("dust_control", "correct_dust_control")
def _correct_dust_control(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected bowsers {row['working_bowsers']}->{metric['working_bowsers']}, "
            f"waterings/day {row['waterings_per_day']}->{metric['waterings_per_day']}, "
            f"complaints {row['complaints']}->{metric['complaints']}, "
            f"warnings {row['warnings_given']}->{metric['warnings_given']}, "
            f"actions {row['actions_state']}->{metric['actions_state']}, "
            f"covers {row['covers_percent']}%->{metric['covers_percent']}%, "
            f"uncovered {row['uncovered_state']}->{metric['uncovered_state']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "dust_control", _COLUMNS, metric, history, entry_id)


@archived_guard("dust_control", "set_dust_control_status")
def _set_dust_control_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "dust_control", _get_dust_control(self, entry_id), status, reason, "dust control")


def _dust_control_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_dust_control(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "working_bowsers": sum(r["working_bowsers"] for r in rows),
        "waterings_per_day": sum(r["waterings_per_day"] for r in rows),
        "complaints": sum(r["complaints"] for r in rows),
        "warnings_given": sum(r["warnings_given"] for r in rows),
    }

"""Variation in updated Program register (SPD GCC 42.1).

All Variations shall be included in updated Programs produced
by the Contractor (GCC 42.1).

Each entry is one Variation.  The Variation and its ordered
date are recorded as typed.  Inclusion state is chosen
explicitly, never defaulted: included carries the updated
Program reference and its date (not before the ordered date)
as typed; not yet included carries neither and is named not
yet included in an updated Program against GCC 42.1, with no
interval invented because the clause states none.  Correction
of the inclusion state and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import name_too_long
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


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "variation",
    "ordered_date",
    "inclusion_state",
    "program_reference",
    "program_date",
)


def _inclusion(fields: dict[str, Any], ordered_date: str) -> tuple[str, str, str]:
    state = str(fields.get("inclusion_state") or "").strip()
    if state not in ("included", "not_yet"):
        raise ValueError(
            f"inclusion_state must be chosen explicitly as included or "
            f"not_yet (got {state!r}); inclusion is never assumed — "
            "refused, nothing stored"
        )
    program_reference = str(fields.get("program_reference") or "").strip()
    program_date = _date(fields, "program_date", required=False)
    if state == "included" and (not program_reference or not program_date):
        raise ValueError("included requires program_reference and program_date together — refused, nothing stored")
    if state == "not_yet" and (program_reference or program_date):
        raise ValueError(
            "not yet included carries no program_reference or "
            "program_date; name it included or clear both — refused, "
            "nothing stored"
        )
    if program_date and program_date < ordered_date:
        raise ValueError(f"program_date {program_date} is before ordered_date {ordered_date} — refused, nothing stored")
    if program_reference:
        too_long = name_too_long("program_reference", program_reference)
        if too_long:
            raise ValueError(too_long)
    return state, program_reference, program_date


def variation_programs_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["inclusion_state"] == "included":
        part = f"included in updated Program {row['program_reference']} dated {row['program_date']}"
    else:
        part = (
            f"not yet included in an updated Program since {row['ordered_date']} "
            "— against GCC 42.1, and no interval is invented"
        )
    return f"{row['reference']} {row['variation']} (ordered {row['ordered_date']}): {part}"


def _list_variation_programs(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "variation_programs", contract_id, "ordered_date, reference")


def _get_variation_programs(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "variation_programs", entry_id)


@archived_guard("contract", "create_variation_programs")
def _create_variation_programs(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        variation = _required(fields, "variation")
        ordered_date = _date(fields, "ordered_date", required=True)
        inclusion_state, program_reference, program_date = _inclusion(fields, ordered_date)
        refuse_duplicate_reference(_list_variation_programs(self, contract_id), reference)
        history = f"{variation} ordered {ordered_date}; inclusion {inclusion_state}"
        return insert_entry(
            self.conn,
            "variation_programs",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                variation,
                ordered_date,
                inclusion_state,
                program_reference,
                program_date,
                history,
            ),
        )


@archived_guard("variation_programs", "correct_variation_programs")
def _correct_variation_programs(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_variation_programs(self, entry_id), "variation program")
        inclusion_state, program_reference, program_date = _inclusion(fields, row["ordered_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected inclusion (was {row['inclusion_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "variation_programs",
            ("inclusion_state", "program_reference", "program_date", "history"),
            (inclusion_state, program_reference, program_date, history),
            entry_id,
        )


@archived_guard("variation_programs", "set_variation_programs_status")
def _set_variation_programs_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "variation_programs",
            _get_variation_programs(self, entry_id),
            status,
            reason,
            "variation program",
        )


def _variation_programs_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_variation_programs(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "included": sum(1 for r in rows if r["inclusion_state"] == "included"),
        "not_yet": sum(1 for r in rows if r["inclusion_state"] == "not_yet"),
    }

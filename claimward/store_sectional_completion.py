"""Sectional completion register (SPD GCC 2.2).

If sectional completion is specified in the PCC, references in
the GCC to the Works, the Completion Date and the Intended
Completion Date apply to any Section of the Works, other than
references to the Completion Date and the Intended Completion
Date for the whole of the Works (GCC 2.2).

Each entry is one Section of the Works: section name and scope
as typed, the PCC reference where sectional completion is
specified as typed (no PCC text is invented), and the section's
own Intended Completion Date.  A standing entry named as the
whole Works is refused naming GCC 2.2, because the whole-Works
dates are the clause's stated exception, not a Section.
Completion is chosen explicitly, never defaulted: completed
carries its Completion Date and certificate reference together,
not yet completed carries neither and is named as awaiting its
own Completion Date.  A completed section is named on time when
its date is on or before the intended date, and late by the
exact number of days after it; no damages figure is invented.
Correction of the completion state and cancel/restore need a
written reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store

_WHOLE_WORKS = {"whole works", "the whole works", "whole of the works", "the whole of the works"}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "section_name",
    "scope",
    "pcc_reference",
    "intended_completion_date",
    "completion_state",
    "completion_date",
    "certificate_reference",
)


def _completion(fields: dict[str, Any]) -> tuple[str, str, str]:
    state = str(fields.get("completion_state") or "").strip()
    if state not in ("completed", "not_yet"):
        raise ValueError(
            f"completion_state must be chosen explicitly as completed "
            f"or not_yet (got {state!r}); a Section's completion is "
            "never assumed — refused, nothing stored"
        )
    completion_date = _date(fields, "completion_date", required=False)
    certificate = str(fields.get("certificate_reference") or "").strip()
    if state == "completed" and (not completion_date or not certificate):
        raise ValueError(
            "completed requires completion_date and certificate_reference together — refused, nothing stored"
        )
    if state == "not_yet" and (completion_date or certificate):
        raise ValueError(
            "not yet completed carries no completion_date or "
            "certificate_reference; name it completed or clear both "
            "— refused, nothing stored"
        )
    too_long = name_too_long("certificate_reference", certificate) if certificate else None
    if too_long:
        raise ValueError(too_long)
    return state, completion_date, certificate


def _late_days(row: dict[str, Any]) -> int:
    if row["completion_state"] != "completed":
        return 0
    delta = date.fromisoformat(row["completion_date"]) - date.fromisoformat(row["intended_completion_date"])
    return max(delta.days, 0)


def sectional_completion_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["completion_state"] != "completed":
        return (
            f"not yet completed — awaiting its own Completion Date "
            f"(intended {row['intended_completion_date']}, GCC 2.2)"
        )
    late = _late_days(row)
    if late:
        return (
            f"completed {row['completion_date']}, late by {late} days "
            f"against intended {row['intended_completion_date']} "
            f"({row['certificate_reference']})"
        )
    return (
        f"completed {row['completion_date']} on time against intended "
        f"{row['intended_completion_date']} ({row['certificate_reference']})"
    )


def _list_sectional_completion(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "sectional_completion", contract_id, "reference")


def _get_sectional_completion(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "sectional_completion", entry_id)


@archived_guard("contract", "create_sectional_completion")
def _create_sectional_completion(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        section_name = _required(fields, "section_name")
        if identity_key(section_name) in _WHOLE_WORKS:
            raise ValueError(
                f"section_name {section_name!r} names the whole Works; "
                "GCC 2.2 applies the Works and completion-date "
                "references to any Section other than the whole-Works "
                "dates, so the whole Works is not a Section — "
                "refused, nothing stored"
            )
        scope = _required(fields, "scope")
        pcc_reference = _required(fields, "pcc_reference")
        intended = _date(fields, "intended_completion_date", required=True)
        state, completion_date, certificate = _completion(fields)
        for row in _list_sectional_completion(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
            if row["status"] == "standing" and identity_key(row["section_name"]) == identity_key(section_name):
                raise ValueError(
                    f"section {section_name} is already recorded as "
                    f"{row['reference']}; one standing entry per Section "
                    "— refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "sectional_completion",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                section_name,
                scope,
                pcc_reference,
                intended,
                state,
                completion_date,
                certificate,
                f"{section_name}, intended {intended}, "
                + (f"completed {completion_date} ({certificate})" if completion_date else "not yet completed"),
            ),
        )


@archived_guard("sectional_completion", "correct_sectional_completion")
def _correct_sectional_completion(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_sectional_completion(self, entry_id), "sectional completion")
        state, completion_date, certificate = _completion(fields)
        reason = _reason(str(fields.get("reason") or ""))
        was = (
            f"completed {row['completion_date']} ({row['certificate_reference']})"
            if row["completion_date"]
            else "not yet completed"
        )
        history = (row["history"] + f"\ncorrected (was {was}): {reason}").strip()
        update_entry(
            self.conn,
            "sectional_completion",
            ("completion_state", "completion_date", "certificate_reference", "history"),
            (state, completion_date, certificate, history),
            entry_id,
        )


@archived_guard("sectional_completion", "set_sectional_completion_status")
def _set_sectional_completion_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "sectional_completion",
            _get_sectional_completion(self, entry_id),
            status,
            reason,
            "sectional completion",
        )


def _sectional_completion_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_sectional_completion(self, contract_id) if r["status"] == "standing"]
    completed = [r for r in rows if r["completion_state"] == "completed"]
    return {
        "standing": len(rows),
        "completed": len(completed),
        "not_yet": len(rows) - len(completed),
        "on_time": sum(1 for r in completed if _late_days(r) == 0),
        "late": sum(1 for r in completed if _late_days(r) > 0),
        "late_days": sum(_late_days(r) for r in completed),
    }

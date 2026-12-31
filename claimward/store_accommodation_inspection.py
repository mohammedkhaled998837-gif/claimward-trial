"""Accommodation inspection register (Appendix B(f)(ii)).

Progress reports give, for worker accommodations, the date
of last inspection and highlights of inspection including
status of accommodations' compliance with national and
local law and good practice, including sanitation, space,
etc. (Appendix B(f)(ii)).

Each entry is one accommodation in one reporting period:
the reference, accommodation and reporting period are
recorded as typed and nothing is invented.  Inspection
state is chosen explicitly, never defaulted: inspected
carries the date of last inspection as typed, highlights
as typed, and a compliance state chosen explicitly as
compliant or issues_found; not_yet carries no date,
highlights or compliance state and is named accommodation
not yet inspected against Appendix B(f)(ii), and no period
is invented.  Correction of the inspection fields and
cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import inspected_date_highlights, reason_text, required_field
from .store_identity import reason_too_long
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

_STATES = ("inspected", "not_yet")
_COMPLIANCE = ("compliant", "issues_found")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "accommodation",
    "reporting_period",
    "inspection_state",
    "last_inspection_date",
    "highlights",
    "compliance_state",
)


def _inspection(fields: dict[str, Any]) -> tuple[str, str, str, str]:
    state = str(fields.get("inspection_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"inspection_state must be chosen explicitly as inspected "
            f"or not_yet (got {state!r}); the inspection standing is "
            "never assumed — refused, nothing stored"
        )
    last_date = str(fields.get("last_inspection_date") or "").strip()
    highlights = str(fields.get("highlights") or "").strip()
    compliance = str(fields.get("compliance_state") or "").strip()
    if state == "not_yet":
        if last_date or highlights or compliance:
            raise ValueError(
                "not_yet carries no last inspection date, highlights "
                "or compliance state; clear them or name inspected "
                "— refused, nothing stored"
            )
        return state, "", "", ""
    inspected_date_highlights(last_date, highlights)
    too_long = reason_too_long("highlights", highlights)
    if too_long:
        raise ValueError(too_long)
    if compliance not in _COMPLIANCE:
        raise ValueError(
            f"compliance_state must be chosen explicitly as compliant "
            f"or issues_found (got {compliance!r}); the compliance "
            "status is never assumed — refused, nothing stored"
        )
    return state, last_date, highlights, compliance


def accommodation_inspection_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['accommodation']} {row['reporting_period']}"
    if row["inspection_state"] == "not_yet":
        return f"{head} — accommodation not yet inspected (Appendix B(f)(ii))"
    return (
        f"{head} — last inspection {row['last_inspection_date']}, "
        f"{row['compliance_state']}: {row['highlights']} (Appendix B(f)(ii))"
    )


def _list_accommodation_inspection(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "accommodation_inspection", contract_id, "reference")


def _get_accommodation_inspection(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "accommodation_inspection", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_accommodation_inspection(self, entry_id), "accommodation inspection")


@archived_guard("contract", "create_accommodation_inspection")
def _create_accommodation_inspection(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        accommodation = _required(fields, "accommodation")
        reporting_period = _required(fields, "reporting_period")
        state, last_date, highlights, compliance = _inspection(fields)
        refuse_duplicate_reference(_list_accommodation_inspection(self, contract_id), reference)
        history = f"accommodation {accommodation}; period {reporting_period}; inspection {state}"
        return insert_entry(
            self.conn,
            "accommodation_inspection",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                accommodation,
                reporting_period,
                state,
                last_date,
                highlights,
                compliance,
                history,
            ),
        )


@archived_guard("accommodation_inspection", "correct_accommodation_inspection")
def _correct_accommodation_inspection(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        state, last_date, highlights, compliance = _inspection(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected inspection (was {row['inspection_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "accommodation_inspection",
            ("inspection_state", "last_inspection_date", "highlights", "compliance_state", "history"),
            (state, last_date, highlights, compliance, history),
            entry_id,
        )


@archived_guard("accommodation_inspection", "set_accommodation_inspection_status")
def _set_accommodation_inspection_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "accommodation_inspection",
            _get_accommodation_inspection(self, entry_id),
            status,
            reason,
            "accommodation inspection",
        )


def _accommodation_inspection_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_accommodation_inspection(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "inspected": sum(1 for r in rows if r["inspection_state"] == "inspected"),
        "not_yet": sum(1 for r in rows if r["inspection_state"] == "not_yet"),
        "compliant": sum(1 for r in rows if r["compliance_state"] == "compliant"),
        "issues_found": sum(1 for r in rows if r["compliance_state"] == "issues_found"),
    }

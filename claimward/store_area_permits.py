"""Area permits and consents register (SPD Appendix B(d)(ii)).

Progress reports list areas/facilities with permits required
(quarries, asphalt and batch plants), dates of application,
dates issued (actions to follow up if not issued), dates
submitted to the resident engineer and the status of the area
(Appendix B(d)(ii)).

Each entry is one area/facility permit: the area, the permit
required, the application date and the area status are
recorded as typed; nothing is invented.  Issued state is
chosen explicitly, never defaulted: issued carries the issued
date (not before the application) and an optional date
submitted to the resident engineer (not before the issued
date; blank is named not yet submitted and no date is
invented) and no follow-up text; not issued carries the
actions to follow up and no issued/submitted dates, named
against Appendix B(d)(ii).  Correction of the state and
cancel/restore need a written reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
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

_STATES = ("issued", "not_issued")


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "area",
    "permit_required",
    "application_date",
    "area_status",
    "issued_state",
    "issued_date",
    "submitted_date",
    "follow_up",
)


def _issued(fields: dict[str, Any], application_date: str) -> tuple[str, str, str, str]:
    state = str(fields.get("issued_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"issued_state must be chosen explicitly as issued or "
            f"not_issued (got {state!r}); issuing is never assumed "
            "— refused, nothing stored"
        )
    issued_date = str(fields.get("issued_date") or "").strip()
    submitted_date = str(fields.get("submitted_date") or "").strip()
    follow_up = str(fields.get("follow_up") or "").strip()
    if state == "not_issued":
        if issued_date or submitted_date:
            raise ValueError(
                "not issued carries no issued_date or submitted_date; "
                "name it issued or clear both — refused, nothing stored"
            )
        follow_up = _required(fields, "follow_up")
        return state, "", "", follow_up
    if follow_up:
        raise ValueError(
            "issued carries no follow_up actions; actions to follow "
            "up belong to a permit not issued (Appendix B(d)(ii)) "
            "— refused, nothing stored"
        )
    issued_date = _date(fields, "issued_date")
    if issued_date < application_date:
        raise ValueError(
            f"issued_date {issued_date} is before the application date {application_date} — refused, nothing stored"
        )
    if submitted_date:
        submitted_date = _date(fields, "submitted_date")
        if submitted_date < issued_date:
            raise ValueError(
                f"submitted_date {submitted_date} is before the issued date {issued_date} — refused, nothing stored"
            )
    return state, issued_date, submitted_date, ""


def area_permit_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['area']}: {row['permit_required']} "
        f"applied {row['application_date']}, area {row['area_status']}"
    )
    if row["issued_state"] == "issued":
        submitted = (
            f"submitted to the resident engineer {row['submitted_date']}"
            if row["submitted_date"]
            else "not yet submitted to the resident engineer"
        )
        return f"{head} — issued {row['issued_date']}, {submitted} (Appendix B(d)(ii))"
    return f"{head} — not issued: actions to follow up: {row['follow_up']} (Appendix B(d)(ii))"


def _list_area_permits(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "area_permits", contract_id, "reference")


def _get_area_permit(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "area_permits", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_area_permit(self, entry_id), "area permit")


@archived_guard("contract", "create_area_permit")
def _create_area_permit(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        area = _required(fields, "area")
        permit_required = _required(fields, "permit_required")
        application_date = _date(fields, "application_date")
        area_status = _required(fields, "area_status")
        state, issued_date, submitted_date, follow_up = _issued(fields, application_date)
        refuse_duplicate_reference(_list_area_permits(self, contract_id), reference)
        history = (
            f"area {area}; permit {permit_required}; applied {application_date}; area status {area_status}; {state}"
        )
        return insert_entry(
            self.conn,
            "area_permits",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                area,
                permit_required,
                application_date,
                area_status,
                state,
                issued_date,
                submitted_date,
                follow_up,
                history,
            ),
        )


@archived_guard("area_permit", "correct_area_permit")
def _correct_area_permit(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        state, issued_date, submitted_date, follow_up = _issued(fields, row["application_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected issued state (was {row['issued_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "area_permits",
            ("issued_state", "issued_date", "submitted_date", "follow_up", "history"),
            (state, issued_date, submitted_date, follow_up, history),
            entry_id,
        )


@archived_guard("area_permit", "set_area_permit_status")
def _set_area_permit_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "area_permits", _get_area_permit(self, entry_id), status, reason, "area permit")


def _area_permit_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_area_permits(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "issued": sum(1 for r in rows if r["issued_state"] == "issued"),
        "not_issued": sum(1 for r in rows if r["issued_state"] == "not_issued"),
        "submitted": sum(1 for r in rows if r["submitted_date"]),
    }

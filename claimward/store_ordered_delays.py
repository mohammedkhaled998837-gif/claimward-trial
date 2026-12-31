"""Delays ordered by the Project Manager register (SPD GCC 33.1).

The Project Manager may instruct the Contractor to delay the
start or progress of any activity within the Works.  The register
records each instruction exactly as given — which of start or
progress it delays is chosen explicitly, never defaulted — and,
once recorded, the resume instruction that ends it.  Ordered-delay
days are the plain calendar difference between the delayed-from
date and the resume date; an instruction with no resume yet is
named ongoing and its days so far are judged only at a chosen
as-of date.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

SCOPES = {
    "start": "delay the start",
    "progress": "delay the progress",
}


_required = required_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "instruction_date",
    "scope",
    "activity",
    "delayed_from",
)


def _list_ordered_delays(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "ordered_delays", contract_id, "delayed_from")


def _get_ordered_delay(self: Store, delay_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "ordered_delays", delay_id)


@archived_guard("contract", "create_ordered_delay")
def _create_ordered_delay(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        instruction_date = _date(fields, "instruction_date")
        scope = str(fields.get("scope") or "").strip()
        if scope not in SCOPES:
            raise ValueError(
                f"scope must be chosen explicitly as start or progress (got {scope!r}) — refused, nothing stored"
            )
        activity = _required(fields, "activity")
        delayed_from = _date(fields, "delayed_from")
        if delayed_from < instruction_date:
            raise ValueError(
                f"delayed_from {delayed_from} is before the instruction "
                f"date {instruction_date} of delay {reference} "
                "— refused, nothing stored"
            )
        for row in _list_ordered_delays(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"ordered delay {reference} is the same instruction as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one instruction) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "ordered_delays",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                instruction_date,
                scope,
                activity,
                delayed_from,
                f"instructed {reference} delay {scope} of {activity} from {delayed_from} on {instruction_date}",
            ),
        )


@archived_guard("ordered_delay", "record_ordered_delay_resume")
def _record_ordered_delay_resume(self: Store, delay_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_ordered_delay(self, delay_id)
        if not row:
            raise ValueError("ordered delay not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"ordered delay {row['reference']} is {row['status']}; "
                "a resume cannot be recorded on it — nothing changed"
            )
        if row["resume_date"]:
            raise ValueError(
                f"ordered delay {row['reference']} already resumed on "
                f"{row['resume_date']} ({row['resume_reference']}); withdraw it "
                "with a reason before recording another — nothing changed"
            )
        resume_date = _date(fields, "resume_date")
        resume_reference = _required(fields, "resume_reference")
        if resume_date < row["delayed_from"]:
            raise ValueError(
                f"resume_date {resume_date} is before the delayed-from "
                f"date {row['delayed_from']} of delay {row['reference']} "
                "— refused, nothing changed"
            )
        history = (row["history"] + f"\nresumed {resume_date} by {resume_reference}").strip()
        update_entry(
            self.conn,
            "ordered_delays",
            ("resume_date", "resume_reference", "history"),
            (resume_date, resume_reference, history),
            delay_id,
        )


@archived_guard("ordered_delay", "withdraw_ordered_delay_resume")
def _withdraw_ordered_delay_resume(self: Store, delay_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_ordered_delay(self, delay_id)
        if not row:
            raise ValueError("ordered delay not found — nothing changed")
        reason = _reason(reason)
        if not row["resume_date"]:
            raise ValueError(
                f"ordered delay {row['reference']} has no resume; there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\nresume withdrawn (was {row['resume_date']} by {row['resume_reference']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE ordered_delays SET resume_date=NULL, resume_reference=NULL, history=? WHERE id=?",
            (history, delay_id),
        )
        self.conn.commit()


@archived_guard("ordered_delay", "set_ordered_delay_status")
def _set_ordered_delay_status(self: Store, delay_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_ordered_delay(self, delay_id)
        if not row:
            raise ValueError("ordered delay not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"ordered delay {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "ordered_delays", ("status", "history"), (status, history), delay_id)


def ordered_delay_standing(row: dict[str, Any], as_of: date | None) -> tuple[str, int | None]:
    """(named standing, ordered-delay days or None when unjudged)."""
    if row["status"] != "standing":
        return f"instruction {row['status']} — days not counted", None
    delayed_from = date.fromisoformat(row["delayed_from"])
    if row["resume_date"]:
        days = (date.fromisoformat(row["resume_date"]) - delayed_from).days
        return f"resumed — {days} ordered-delay days (GCC 33.1)", days
    if as_of is None:
        return "ongoing — choose an as_of date to count days so far", None
    if as_of < delayed_from:
        return f"ongoing — not yet delayed at {as_of.isoformat()}", None
    days = (as_of - delayed_from).days
    return f"ongoing — {days} days so far at {as_of.isoformat()} (GCC 33.1)", days


def _ordered_delay_totals(self: Store, contract_id: int) -> dict[str, int]:
    totals = {"standing": 0, "resumed": 0, "ongoing": 0, "resumed_days": 0}
    for row in _list_ordered_delays(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if row["resume_date"]:
            totals["resumed"] += 1
            totals["resumed_days"] += (
                date.fromisoformat(row["resume_date"]) - date.fromisoformat(row["delayed_from"])
            ).days
        else:
            totals["ongoing"] += 1
    return totals

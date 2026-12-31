"""Appointment of the Adjudicator register (SPD GCC 23.1-23.2).

GCC 23.1: the Adjudicator is appointed jointly by the Employer
and the Contractor at the issuance of the Letter of Acceptance;
if the Employer does not agree in the Letter of Acceptance, the
Employer requests the Appointing Authority designated in the PCC
to appoint within 14 days of receipt of the request.  GCC 23.2:
if the Adjudicator resigns or dies, or both parties agree he is
not functioning, a new Adjudicator is jointly appointed; in case
of disagreement within 30 days, the Adjudicator is designated by
the Appointing Authority at either party's request within 14
days.

Each appointment occasion is recorded with its reference, the
occasion chosen explicitly (never defaulted) and its date.  A
request to the Appointing Authority is recorded with the
authority named in the PCC and the date the request was received;
its 14-day deadline is computed from that recorded date, and an
authority appointment after it is named late by its days.  An
occasion still awaiting the authority is judged past the
deadline only at a date the user chooses.  Every step can be
withdrawn or corrected from the screen with a written reason;
history is kept.
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, reason_field, required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import get_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

OCCASIONS = (
    "initial",
    "replacement_resigned",
    "replacement_died",
    "replacement_not_functioning",
)
APPOINTED_BY = ("jointly", "appointing_authority")
AUTHORITY_DAYS = 14
JOINT_WINDOW_DAYS = 30


_required = partial(required_field, check_length=False)


_reason = reason_field


_choice = partial(choice_field, style="tuple_slash_required")


def _list_adjudicator_appointments(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "adjudicator_appointments", contract_id, "occasion_date")


def _get_adjudicator_appointment(self: Store, appointment_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "adjudicator_appointments", appointment_id)


@archived_guard("contract", "create_adjudicator_appointment")
def _create_adjudicator_appointment(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        too_long = name_too_long("appointment reference", reference)
        if too_long:
            raise ValueError(too_long)
        occasion = _choice(fields, "occasion", OCCASIONS)
        occasion_date = field_date(fields, "occasion_date", required=True)
        occasion_date = present(occasion_date, "occasion_date")
        dup = next(
            (
                a
                for a in self.list_adjudicator_appointments(contract_id)
                if identity_key(a["reference"]) == identity_key(reference)
            ),
            None,
        )
        if dup:
            raise ValueError(
                f"appointment {reference} is the same occasion as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = f"{occasion} occasion {occasion_date.isoformat()}"
        cur = self.conn.execute(
            "INSERT INTO adjudicator_appointments"
            " (contract_id, reference, occasion, occasion_date, history)"
            " VALUES (?,?,?,?,?)",
            (contract_id, reference, occasion, occasion_date.isoformat(), history),
        )
        self.conn.commit()
        return cur.lastrowid


def _standing_appointment(self: Store, appointment_id: int, verb: str) -> dict[str, Any]:
    row = self.get_adjudicator_appointment(appointment_id)
    if not row:
        raise ValueError("adjudicator appointment not found — refused, nothing changed")
    if row["status"] != "standing":
        raise ValueError(
            f"appointment {row['reference']} is cancelled — restore it before {verb}; refused, nothing changed"
        )
    return row


@archived_guard("adjudicator", "record_adjudicator_request")
def _record_adjudicator_request(self: Store, appointment_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_appointment(self, appointment_id, "recording a request")
        if row["request_received_date"]:
            raise ValueError(
                f"a request for {row['reference']} was already received"
                f" {row['request_received_date']} — withdraw it with a written"
                " reason before recording another; refused, nothing changed"
            )
        authority = _required(fields, "appointing_authority")
        too_long = name_too_long("appointing authority", authority)
        if too_long:
            raise ValueError(too_long)
        received = field_date(fields, "request_received_date", required=True)
        received = present(received, "received")
        if received < date.fromisoformat(row["occasion_date"]):
            raise ValueError(
                f"request received {received.isoformat()} is before the occasion"
                f" date {row['occasion_date']} — refused, nothing changed"
            )
        deadline = received + timedelta(days=AUTHORITY_DAYS)
        history = (
            f"{row['history']}; request received by {authority}"
            f" {received.isoformat()}, appoint within {AUTHORITY_DAYS} days"
            f" by {deadline.isoformat()} (GCC 23)"
        )
        update_entry(
            self.conn,
            "adjudicator_appointments",
            ("appointing_authority", "request_received_date", "history"),
            (authority, received.isoformat(), history),
            appointment_id,
        )


@archived_guard("adjudicator", "withdraw_adjudicator_request")
def _withdraw_adjudicator_request(self: Store, appointment_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_adjudicator_appointment(appointment_id)
        if not row:
            raise ValueError("adjudicator appointment not found — refused, nothing changed")
        if not row["request_received_date"]:
            raise ValueError(
                f"appointment {row['reference']} has no recorded request"
                " — nothing to withdraw, refused, nothing changed"
            )
        reason = _reason(fields, "request withdrawal reason")
        history = (
            f"{row['history']}; request received {row['request_received_date']}"
            f" by {row['appointing_authority']} withdrawn: {reason}"
        )
        self.conn.execute(
            "UPDATE adjudicator_appointments SET appointing_authority=NULL,"
            " request_received_date=NULL, history=? WHERE id=?",
            (history, appointment_id),
        )
        self.conn.commit()


@archived_guard("adjudicator", "record_adjudicator_appointment")
def _record_adjudicator_appointment(self: Store, appointment_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_appointment(self, appointment_id, "recording an appointment")
        if row["adjudicator_name"]:
            raise ValueError(
                f"{row['reference']} already appointed {row['adjudicator_name']}"
                f" on {row['appointed_date']} — withdraw it with a written"
                " reason before recording another; refused, nothing changed"
            )
        name = _required(fields, "adjudicator_name")
        too_long = name_too_long("adjudicator name", name)
        if too_long:
            raise ValueError(too_long)
        appointed_by = _choice(fields, "appointed_by", APPOINTED_BY)
        appointed = field_date(fields, "appointed_date", required=True)
        appointed = present(appointed, "appointed")
        if appointed < date.fromisoformat(row["occasion_date"]):
            raise ValueError(
                f"appointed {appointed.isoformat()} is before the occasion"
                f" date {row['occasion_date']} — refused, nothing changed"
            )
        if appointed_by == "appointing_authority":
            if not row["request_received_date"]:
                raise ValueError(
                    f"{row['reference']} has no recorded request to the"
                    " Appointing Authority — record the request first;"
                    " refused, nothing changed"
                )
            received = date.fromisoformat(row["request_received_date"])
            if appointed < received:
                raise ValueError(
                    f"appointed {appointed.isoformat()} is before the request"
                    f" was received {row['request_received_date']}"
                    " — refused, nothing changed"
                )
            deadline = received + timedelta(days=AUTHORITY_DAYS)
            late = (appointed - deadline).days
            note = (
                f"{name} appointed by {row['appointing_authority']}"
                f" {appointed.isoformat()}, {late} day(s) late after the"
                f" {AUTHORITY_DAYS}-day deadline {deadline.isoformat()} (GCC 23)"
                if late > 0
                else f"{name} appointed by {row['appointing_authority']}"
                f" {appointed.isoformat()}, within {AUTHORITY_DAYS} days"
                f" of the request (deadline {deadline.isoformat()})"
            )
        else:
            note = f"{name} appointed jointly {appointed.isoformat()} (GCC 23)"
            if row["occasion"] != "initial":
                window_end = date.fromisoformat(row["occasion_date"]) + timedelta(days=JOINT_WINDOW_DAYS)
                if appointed > window_end:
                    note += f", after the {JOINT_WINDOW_DAYS}-day joint window ending {window_end.isoformat()}"
        history = f"{row['history']}; {note}"
        update_entry(
            self.conn,
            "adjudicator_appointments",
            ("adjudicator_name", "appointed_by", "appointed_date", "history"),
            (name, appointed_by, appointed.isoformat(), history),
            appointment_id,
        )


@archived_guard("adjudicator", "withdraw_adjudicator_appointment")
def _withdraw_adjudicator_appointment(self: Store, appointment_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_adjudicator_appointment(appointment_id)
        if not row:
            raise ValueError("adjudicator appointment not found — refused, nothing changed")
        if not row["adjudicator_name"]:
            raise ValueError(
                f"appointment {row['reference']} has nobody appointed — nothing to withdraw, refused, nothing changed"
            )
        reason = _reason(fields, "appointment withdrawal reason")
        history = (
            f"{row['history']}; appointment of {row['adjudicator_name']} on {row['appointed_date']} withdrawn: {reason}"
        )
        self.conn.execute(
            "UPDATE adjudicator_appointments SET adjudicator_name=NULL,"
            " appointed_by=NULL, appointed_date=NULL, history=? WHERE id=?",
            (history, appointment_id),
        )
        self.conn.commit()


@archived_guard("adjudicator", "correct_adjudicator_appointment")
def _correct_adjudicator_appointment(self: Store, appointment_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_adjudicator_appointment(appointment_id)
        if not row:
            raise ValueError("adjudicator appointment not found — refused, nothing changed")
        if not row["adjudicator_name"]:
            raise ValueError(
                f"appointment {row['reference']} has nobody appointed — nothing to correct, refused, nothing changed"
            )
        name = _required(fields, "adjudicator_name")
        too_long = name_too_long("adjudicator name", name)
        if too_long:
            raise ValueError(too_long)
        reason = _reason(fields, "appointment correction reason")
        history = f"{row['history']}; adjudicator name corrected from {row['adjudicator_name']!r} to {name!r}: {reason}"
        update_entry(
            self.conn, "adjudicator_appointments", ("adjudicator_name", "history"), (name, history), appointment_id
        )


@archived_guard("adjudicator", "set_adjudicator_appointment_status")
def _set_adjudicator_appointment_status(self: Store, appointment_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_adjudicator_appointment(appointment_id)
        if not row:
            raise ValueError("adjudicator appointment not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError(
                "a written reason is required to cancel or restore an appointment — refused, nothing changed"
            )
        too_long = reason_too_long("appointment status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"appointment {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"appointment {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "adjudicator_appointments", ("status", "history"), (status, history), appointment_id)


def _adjudicator_counts(self: Store, contract_id: int, as_of: date | None) -> dict[str, int]:
    """Standing occasions; the authority is overdue only at as_of.

    Appointed late (GCC 23): appointed by the Appointing Authority
    after the 14 days from the recorded request receipt.
    """
    counts = {
        "standing": 0,
        "appointed_jointly": 0,
        "appointed_by_authority": 0,
        "awaiting_appointment": 0,
        "awaiting_authority": 0,
        "authority_overdue": 0,
        "appointed_late": 0,
    }
    for row in self.list_adjudicator_appointments(contract_id):
        if row["status"] != "standing":
            continue
        counts["standing"] += 1
        if row["adjudicator_name"]:
            if row["appointed_by"] == "jointly":
                counts["appointed_jointly"] += 1
            else:
                counts["appointed_by_authority"] += 1
                deadline = date.fromisoformat(row["request_received_date"]) + timedelta(days=AUTHORITY_DAYS)
                if date.fromisoformat(row["appointed_date"]) > deadline:
                    counts["appointed_late"] += 1
        else:
            counts["awaiting_appointment"] += 1
            if row["request_received_date"]:
                counts["awaiting_authority"] += 1
                deadline = date.fromisoformat(row["request_received_date"]) + timedelta(days=AUTHORITY_DAYS)
                if as_of is not None and deadline < as_of:
                    counts["authority_overdue"] += 1
    return counts

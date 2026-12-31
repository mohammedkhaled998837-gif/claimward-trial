"""Possession of the site register (SPD GCC 20.1).

GCC 20.1: the Employer shall give possession of all parts of the
Site to the Contractor.  If possession of a part is not given by
the date stated in the PCC, the Employer shall be deemed to have
delayed the start of the relevant activities, and this shall be a
Compensation Event.

Each part is recorded with its reference, the part as named in the
contract and the PCC date read from the contract (never defaulted).
The date possession was actually given is recorded when it
happens: given after the PCC date is named late by its days and
counted a Compensation Event; a part still not given is judged
past its PCC date only at a date the user chooses.  Every step can
be withdrawn or corrected from the screen with a written reason;
history is kept.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_field, required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import get_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = partial(required_field, check_length=False)


_reason = reason_field


def _list_site_possessions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "site_possessions", contract_id, "pcc_date")


def _get_site_possession(self: Store, possession_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "site_possessions", possession_id)


@archived_guard("contract", "create_site_possession")
def _create_site_possession(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        too_long = name_too_long("possession reference", reference)
        if too_long:
            raise ValueError(too_long)
        part = _required(fields, "part")
        too_long = reason_too_long("site part", part)
        if too_long:
            raise ValueError(too_long)
        pcc_date = field_date(fields, "pcc_date", required=True)
        pcc_date = present(pcc_date, "pcc_date")
        dup = next(
            (
                p
                for p in self.list_site_possessions(contract_id)
                if identity_key(p["reference"]) == identity_key(reference)
            ),
            None,
        )
        if dup:
            raise ValueError(
                f"possession {reference} is the same part as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = f"part {part!r} to be given by the PCC date {pcc_date.isoformat()}"
        cur = self.conn.execute(
            "INSERT INTO site_possessions (contract_id, reference, part, pcc_date, history) VALUES (?,?,?,?,?)",
            (contract_id, reference, part, pcc_date.isoformat(), history),
        )
        self.conn.commit()
        return cur.lastrowid


def _standing_possession(self: Store, possession_id: int, verb: str) -> dict[str, Any]:
    row = self.get_site_possession(possession_id)
    if not row:
        raise ValueError("site possession not found — refused, nothing changed")
    if row["status"] != "standing":
        raise ValueError(
            f"possession {row['reference']} is cancelled — restore it before {verb}; refused, nothing changed"
        )
    return row


@archived_guard("site_possession", "record_possession_given")
def _record_possession_given(self: Store, possession_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_possession(self, possession_id, "recording possession given")
        if row["given_date"]:
            raise ValueError(
                f"possession of {row['reference']} was already given"
                f" {row['given_date']} — withdraw it with a written reason"
                " before recording another date; refused, nothing changed"
            )
        given = field_date(fields, "given_date", required=True)
        given = present(given, "given")
        late = (given - date.fromisoformat(row["pcc_date"])).days
        note = (
            f"possession given {given.isoformat()}, {late} day(s) after the"
            f" PCC date {row['pcc_date']} — a Compensation Event (GCC 20.1)"
            if late > 0
            else f"possession given {given.isoformat()}, on time (PCC date {row['pcc_date']})"
        )
        history = f"{row['history']}; {note}"
        update_entry(
            self.conn, "site_possessions", ("given_date", "history"), (given.isoformat(), history), possession_id
        )


@archived_guard("site_possession", "withdraw_possession_given")
def _withdraw_possession_given(self: Store, possession_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_site_possession(possession_id)
        if not row:
            raise ValueError("site possession not found — refused, nothing changed")
        if not row["given_date"]:
            raise ValueError(
                f"possession {row['reference']} has not been given — nothing to withdraw, refused, nothing changed"
            )
        reason = _reason(fields, "possession withdrawal reason")
        history = f"{row['history']}; possession given {row['given_date']} withdrawn: {reason}"
        self.conn.execute(
            "UPDATE site_possessions SET given_date=NULL, history=? WHERE id=?",
            (history, possession_id),
        )
        self.conn.commit()


@archived_guard("site_possession", "correct_site_possession")
def _correct_site_possession(self: Store, possession_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_site_possession(possession_id)
        if not row:
            raise ValueError("site possession not found — refused, nothing changed")
        part = _required(fields, "part")
        too_long = reason_too_long("site part", part)
        if too_long:
            raise ValueError(too_long)
        reason = _reason(fields, "possession correction reason")
        history = f"{row['history']}; part corrected from {row['part']!r} to {part!r}: {reason}"
        update_entry(self.conn, "site_possessions", ("part", "history"), (part, history), possession_id)


@archived_guard("site_possession", "set_site_possession_status")
def _set_site_possession_status(self: Store, possession_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_site_possession(possession_id)
        if not row:
            raise ValueError("site possession not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError(
                "a written reason is required to cancel or restore a possession — refused, nothing changed"
            )
        too_long = reason_too_long("possession status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"possession {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"possession {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "site_possessions", ("status", "history"), (status, history), possession_id)


def _site_possession_counts(self: Store, contract_id: int, as_of: date | None) -> dict[str, int]:
    """Standing parts; a not-given part is overdue only at as_of.

    Compensation Events (GCC 20.1): parts given after their PCC
    date, plus parts still not given past their PCC date at as_of.
    """
    counts = {
        "standing": 0,
        "given": 0,
        "not_given": 0,
        "given_late": 0,
        "overdue_not_given": 0,
        "compensation_events": 0,
    }
    for row in self.list_site_possessions(contract_id):
        if row["status"] != "standing":
            continue
        counts["standing"] += 1
        if row["given_date"]:
            counts["given"] += 1
            if row["given_date"] > row["pcc_date"]:
                counts["given_late"] += 1
                counts["compensation_events"] += 1
        else:
            counts["not_given"] += 1
            if as_of is not None and row["pcc_date"] < as_of.isoformat():
                counts["overdue_not_given"] += 1
                counts["compensation_events"] += 1
    return counts

"""Document transmittal register.

The engineer records every transmittal as sent — reference, subject,
recipient and sent date — and writes the acknowledgement period in
days on each transmittal.  No period is invented by the program and
none is preselected: a blank ``ack_days`` is refused by name.  The
acknowledgement due date is the sent date plus the written days.
Acknowledgement is recorded with its date and who acknowledged;
an acknowledgement dated before the transmittal was sent is refused,
and a second acknowledgement is refused naming the first.  Overdue
is judged only at an as-of date the user declares — there is no
hidden clock — and an acknowledgement after its due date is named
late by its days.  Correcting the sent date or the days, cancelling,
restoring and withdrawing an acknowledgement all need a reason and
keep the history.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "subject",
    "recipient",
    "sent_date",
    "ack_days",
    "notes",
)


def _ack_days(fields: dict[str, Any]) -> int:
    raw = str(fields.get("ack_days") or "").strip()
    if not raw:
        raise ValueError(
            "ack_days is required — write the acknowledgement period in "
            "days agreed for this transmittal; refused, nothing stored"
        )
    if not raw.isascii() or not raw.isdigit() or len(raw) > 18:
        raise ValueError(f"ack_days {raw!r} is not a whole number of days — refused, nothing stored")
    return int(raw)


def _due_date(sent_date: str, ack_days: int) -> date | None:
    """Sent plus written days; None when past the last displayable date."""
    try:
        return date.fromisoformat(sent_date) + timedelta(days=ack_days)
    except OverflowError:
        return None


def _decorate(rows: list[dict[str, Any]], as_of: str) -> list[dict[str, Any]]:
    as_of_date = date.fromisoformat(parse_date(as_of, "as_of")) if as_of else None
    for row in rows:
        due = _due_date(row["sent_date"], int(row["ack_days"]))
        row["ack_due_date"] = due.isoformat() if due else "after 9999-12-31"
        row["acknowledged"] = bool(row["ack_date"])
        row["days_overdue"] = None
        row["days_late"] = None
        if row["status"] != "standing":
            row["state"] = row["status"]
            continue
        if row["acknowledged"]:
            row["state"] = "acknowledged"
            if due is not None:
                row["days_late"] = max(0, (date.fromisoformat(row["ack_date"]) - due).days)
        elif as_of_date is not None and due is not None and as_of_date > due:
            row["state"] = "overdue"
            row["days_overdue"] = (as_of_date - due).days
        else:
            row["state"] = "awaiting"
            if as_of_date is not None:
                row["days_overdue"] = 0
    return rows


def _list_transmittals(self: Store, contract_id: int, as_of: str = "") -> list[dict[str, Any]]:
    return _decorate(list_entries(self.conn, "transmittals", contract_id, "sent_date"), as_of)


def _get_transmittal(self: Store, transmittal_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM transmittals WHERE id=?", (transmittal_id,)).fetchone()
    if not row:
        return None
    return next(r for r in _list_transmittals(self, int(row["contract_id"])) if r["id"] == transmittal_id)


def _standing_reference_taken(
    self: Store, contract_id: int, reference: str, exclude_id: int = 0
) -> dict[str, Any] | None:
    for row in _list_transmittals(self, contract_id):
        if (
            row["id"] != exclude_id
            and row["status"] == "standing"
            and identity_key(row["reference"]) == identity_key(reference)
        ):
            return row
    return None


@archived_guard("contract", "create_transmittal")
def _create_transmittal(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        subject = _required(fields, "subject")
        recipient = _required(fields, "recipient")
        sent_date = parse_date(_required(fields, "sent_date"), "sent_date")
        ack_days = _ack_days(fields)
        notes = str(fields.get("notes") or "").strip()
        too_long = name_too_long("notes", notes)
        if too_long:
            raise ValueError(too_long)
        taken = _standing_reference_taken(self, contract_id, reference)
        if taken:
            raise ValueError(
                f"reference {reference} is already standing as transmittal "
                f"{taken['reference']} sent {taken['sent_date']} to "
                f"{taken['recipient']} — same transmittal twice refused, "
                "nothing stored; correct the recorded transmittal instead"
            )
        return insert_entry(
            self.conn,
            "transmittals",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                subject,
                recipient,
                sent_date,
                ack_days,
                notes,
                f"sent {reference} to {recipient} on {sent_date}, acknowledgement due in {ack_days} day(s) as written",
            ),
        )


def _standing(self: Store, transmittal_id: int) -> dict[str, Any]:
    row = _get_transmittal(self, transmittal_id)
    if not row:
        raise ValueError("transmittal not found — nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"transmittal {row['reference']} is {row['status']}; it cannot change — nothing changed")
    return row


@archived_guard("transmittal", "acknowledge_transmittal")
def _acknowledge_transmittal(self: Store, transmittal_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing(self, transmittal_id)
        if row["acknowledged"]:
            raise ValueError(
                f"transmittal {row['reference']} is already acknowledged "
                f"on {row['ack_date']} by {row['ack_by']} — withdraw that "
                "acknowledgement with a reason first; nothing changed"
            )
        ack_date = parse_date(_required(fields, "ack_date"), "ack_date")
        ack_by = _required(fields, "ack_by")
        if ack_date < row["sent_date"]:
            raise ValueError(
                f"ack_date {ack_date} is before sent_date {row['sent_date']} "
                f"of transmittal {row['reference']} — refused, nothing stored"
            )
        history = (row["history"] + f"\nacknowledged {ack_date} by {ack_by}").strip()
        update_entry(
            self.conn, "transmittals", ("ack_date", "ack_by", "history"), (ack_date, ack_by, history), transmittal_id
        )


@archived_guard("transmittal", "withdraw_transmittal_ack")
def _withdraw_transmittal_ack(self: Store, transmittal_id: int, reason: str) -> None:
    with self.immediate():
        row = _standing(self, transmittal_id)
        reason = _reason(reason)
        if not row["acknowledged"]:
            raise ValueError(f"transmittal {row['reference']} has no acknowledgement to withdraw — nothing changed")
        history = (
            row["history"] + f"\nacknowledgement of {row['ack_date']} by {row['ack_by']} withdrawn: {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE transmittals SET ack_date='', ack_by='', history=? WHERE id=?",
            (history, transmittal_id),
        )
        self.conn.commit()


@archived_guard("transmittal", "correct_transmittal")
def _correct_transmittal(self: Store, transmittal_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing(self, transmittal_id)
        reason = _reason(str(fields.get("reason") or ""))
        sent_date = parse_date(_required(fields, "sent_date"), "sent_date")
        ack_days = _ack_days(fields)
        if row["acknowledged"] and sent_date > row["ack_date"]:
            raise ValueError(
                f"sent_date {sent_date} would be after the recorded "
                f"acknowledgement {row['ack_date']} of transmittal "
                f"{row['reference']} — refused, nothing changed"
            )
        history = (
            row["history"] + f"\ncorrected sent {row['sent_date']} -> {sent_date}, "
            f"ack_days {row['ack_days']} -> {ack_days}: {reason}"
        ).strip()
        update_entry(
            self.conn,
            "transmittals",
            ("sent_date", "ack_days", "history"),
            (sent_date, ack_days, history),
            transmittal_id,
        )


@archived_guard("transmittal", "set_transmittal_status")
def _set_transmittal_status(self: Store, transmittal_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_transmittal(self, transmittal_id)
        if not row:
            raise ValueError("transmittal not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"transmittal {row['reference']} is {row['status']}; it cannot move to {status} — nothing changed"
            )
        if status == "standing":
            taken = _standing_reference_taken(
                self, int(row["contract_id"]), row["reference"], exclude_id=transmittal_id
            )
            if taken:
                raise ValueError(
                    f"reference {row['reference']} is already standing as "
                    f"transmittal {taken['reference']} sent {taken['sent_date']} "
                    "— restoring would count it twice; nothing changed"
                )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "transmittals", ("status", "history"), (status, history), transmittal_id)


def _transmittal_totals(self: Store, contract_id: int, as_of: str = "") -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "acknowledged": 0,
        "awaiting": 0,
        "overdue": 0,
        "overdue_references": [],
        "acknowledged_late": 0,
        "cancelled": 0,
        "as_of": as_of,
    }
    for row in _list_transmittals(self, contract_id, as_of):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        if row["acknowledged"]:
            totals["acknowledged"] += 1
            if row["days_late"]:
                totals["acknowledged_late"] += 1
        else:
            totals["awaiting"] += 1
            if row["state"] == "overdue":
                totals["overdue"] += 1
                totals["overdue_references"].append(row["reference"])
    return totals

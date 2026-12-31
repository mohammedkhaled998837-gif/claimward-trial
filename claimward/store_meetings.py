"""Management meeting register (SPD GCC 34).

GCC 34.1: either the Project Manager or the Contractor may require
the other to attend a management meeting; its business is to review
the plans for remaining work and to deal with matters raised in
accordance with the early warning procedure.  GCC 34.2: the Project
Manager records the business of management meetings and provides
copies of the record to those attending and to the Employer; the
responsibility of the parties for actions to be taken is decided by
the Project Manager, at or after the meeting, and stated in writing
to all who attended.

Each meeting is recorded as held — reference, who required it
chosen explicitly (never defaulted), the date and the business.
The date the record copy was provided is recorded when it happens;
a meeting still awaiting its record copy is named, with the wait
counted only at a date the user chooses.  Actions decided by the
Project Manager carry the responsible party chosen explicitly, the
date the responsibility was decided in writing and the due date;
open, done and overdue-at-a-chosen-date counts follow from those
recorded dates alone.  Every step can be corrected or withdrawn
from the screen with a written reason; history is kept.

Each action also names its owner — the person who has to do it,
written by the user and never defaulted — and may link to one BOQ
item of the contract: the code must exist on the contract (an
unknown code is refused by name), and a blank link is recorded as
not linked, never guessed.  Owner, due date and BOQ link can be
corrected from the screen with a written reason, old -> new kept in
history.  Actions recorded before owner/link existed keep those
fields empty and are named as such; nothing is backfilled.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_field, required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import get_entry, insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

REQUIRED_BY = ("project_manager", "contractor")
RESPONSIBLE = ("project_manager", "contractor", "employer", "other_named")


_required = partial(required_field, check_length=False)


_reason = reason_field


ENTRY_FIELDS = (
    "reference",
    "required_by",
    "meeting_date",
    "business",
)


def _choice(fields: dict[str, Any], name: str, allowed: tuple[str, ...]) -> str:
    value = _required(fields, name)
    if value not in allowed:
        raise ValueError(
            f"{name} {value!r} is not one of {', '.join(allowed)} — choose explicitly; refused, nothing stored"
        )
    return value


def _list_meetings(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "management_meetings", contract_id, "meeting_date")


def _get_meeting(self: Store, meeting_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "management_meetings", meeting_id)


def _list_meeting_actions(self: Store, meeting_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM meeting_actions WHERE meeting_id=? ORDER BY due_date, id",
            (meeting_id,),
        )
    ]


def _get_meeting_action(self: Store, action_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "meeting_actions", action_id)


@archived_guard("contract", "create_meeting")
def _create_meeting(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        too_long = name_too_long("meeting reference", reference)
        if too_long:
            raise ValueError(too_long)
        required_by = _choice(fields, "required_by", REQUIRED_BY)
        meeting_date = field_date(fields, "meeting_date", required=True)
        meeting_date = present(meeting_date, "meeting_date")
        business = _required(fields, "business")
        too_long = reason_too_long("meeting business", business)
        if too_long:
            raise ValueError(too_long)
        dup = next(
            (m for m in self.list_meetings(contract_id) if identity_key(m["reference"]) == identity_key(reference)),
            None,
        )
        if dup:
            raise ValueError(
                f"meeting {reference} is the same meeting as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = f"held {meeting_date.isoformat()} required by {required_by}: {business}"
        return insert_entry(
            self.conn,
            "management_meetings",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                required_by,
                meeting_date.isoformat(),
                business,
                history,
            ),
        )


def _standing_meeting(self: Store, meeting_id: int, verb: str) -> dict[str, Any]:
    row = self.get_meeting(meeting_id)
    if not row:
        raise ValueError("meeting not found — refused, nothing changed")
    if row["status"] != "standing":
        raise ValueError(
            f"meeting {row['reference']} is cancelled — restore it before {verb}; refused, nothing changed"
        )
    return row


@archived_guard("meeting", "record_meeting_record")
def _record_meeting_record(self: Store, meeting_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_meeting(self, meeting_id, "recording the record copy")
        provided = field_date(fields, "record_provided_date", required=True)
        provided = present(provided, "provided")
        if provided.isoformat() < row["meeting_date"]:
            raise ValueError(
                f"record copy provided {provided.isoformat()} before the meeting"
                f" {row['meeting_date']} — refused, nothing changed"
            )
        history = f"{row['history']}; record copy provided to attendees and Employer {provided.isoformat()}"
        update_entry(
            self.conn,
            "management_meetings",
            ("record_provided_date", "history"),
            (provided.isoformat(), history),
            meeting_id,
        )


@archived_guard("meeting", "withdraw_meeting_record")
def _withdraw_meeting_record(self: Store, meeting_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_meeting(meeting_id)
        if not row:
            raise ValueError("meeting not found — refused, nothing changed")
        if not row["record_provided_date"]:
            raise ValueError(f"meeting {row['reference']} has no record copy to withdraw — refused, nothing changed")
        reason = _reason(fields, "record withdrawal reason")
        history = f"{row['history']}; record copy {row['record_provided_date']} withdrawn: {reason}"
        self.conn.execute(
            "UPDATE management_meetings SET record_provided_date=NULL, history=? WHERE id=?",
            (history, meeting_id),
        )
        self.conn.commit()


@archived_guard("meeting", "correct_meeting")
def _correct_meeting(self: Store, meeting_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_meeting(meeting_id)
        if not row:
            raise ValueError("meeting not found — refused, nothing changed")
        business = _required(fields, "business")
        too_long = reason_too_long("meeting business", business)
        if too_long:
            raise ValueError(too_long)
        reason = _reason(fields, "meeting correction reason")
        history = f"{row['history']}; business corrected: {reason}"
        update_entry(self.conn, "management_meetings", ("business", "history"), (business, history), meeting_id)


@archived_guard("meeting", "set_meeting_status")
def _set_meeting_status(self: Store, meeting_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_meeting(meeting_id)
        if not row:
            raise ValueError("meeting not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("a written reason is required to cancel or restore a meeting — refused, nothing changed")
        too_long = reason_too_long("meeting status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"meeting {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"meeting {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "management_meetings", ("status", "history"), (status, history), meeting_id)


def _owner_name(fields: dict[str, Any]) -> str:
    owner = str(fields.get("owner_name") or "").strip()
    if not owner:
        raise ValueError("owner_name is required — name the person who owns this action; refused, nothing stored")
    too_long = name_too_long("action owner", owner)
    if too_long:
        raise ValueError(too_long)
    return owner


def _boq_link(self: Store, contract_id: int, fields: dict[str, Any]) -> str | None:
    raw = str(fields.get("boq_item_code") or "").strip()
    if not raw:
        return None
    match = next(
        (i for i in self.list_items(contract_id) if identity_key(i["code"]) == identity_key(raw)),
        None,
    )
    if match is None:
        raise ValueError(f"boq_item_code {raw} is not a BOQ item of this contract — refused, nothing stored")
    return str(match["code"])


@archived_guard("meeting", "create_meeting_action")
def _create_meeting_action(self: Store, meeting_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        meeting = _standing_meeting(self, meeting_id, "recording an action")
        reference = _required(fields, "reference")
        too_long = name_too_long("action reference", reference)
        if too_long:
            raise ValueError(too_long)
        action = _required(fields, "action")
        too_long = reason_too_long("meeting action", action)
        if too_long:
            raise ValueError(too_long)
        responsible = _choice(fields, "responsible", RESPONSIBLE)
        owner = _owner_name(fields)
        boq_code = _boq_link(self, meeting["contract_id"], fields)
        decided = field_date(fields, "decided_date", required=True)
        due = field_date(fields, "due_date", required=True)
        decided = present(decided, "decided")
        due = present(due, "due")
        if decided.isoformat() < meeting["meeting_date"]:
            raise ValueError(
                f"responsibility decided {decided.isoformat()} before the meeting"
                f" {meeting['meeting_date']} — refused, nothing stored"
            )
        dup = next(
            (
                a
                for a in self.list_meeting_actions(meeting_id)
                if identity_key(a["reference"]) == identity_key(reference)
            ),
            None,
        )
        if dup:
            raise ValueError(
                f"action {reference} is the same action as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = (
            f"decided {decided.isoformat()} by the Project Manager in writing:"
            f" {responsible} to {action} by {due.isoformat()};"
            f" owner {owner}; BOQ item {boq_code or 'not linked'}"
        )
        return insert_entry(
            self.conn,
            "meeting_actions",
            (
                "meeting_id",
                "reference",
                "action",
                "responsible",
                "owner_name",
                "boq_item_code",
                "decided_date",
                "due_date",
                "history",
            ),
            (
                meeting_id,
                reference,
                action,
                responsible,
                owner,
                boq_code,
                decided.isoformat(),
                due.isoformat(),
                history,
            ),
        )


@archived_guard("meeting_action", "mark_meeting_action_done")
def _mark_meeting_action_done(self: Store, action_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_meeting_action(action_id)
        if not row:
            raise ValueError("meeting action not found — refused, nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"action {row['reference']} is cancelled — restore it before marking it done; refused, nothing changed"
            )
        if row["done_date"]:
            raise ValueError(f"action {row['reference']} is already done {row['done_date']} — refused, nothing changed")
        meeting = self.get_meeting(row["meeting_id"])
        done = field_date(fields, "done_date", required=True)
        done = present(done, "done")
        meeting = present(meeting, "meeting")
        if done.isoformat() < meeting["meeting_date"]:
            raise ValueError(
                f"done {done.isoformat()} before the meeting {meeting['meeting_date']} — refused, nothing changed"
            )
        history = f"{row['history']}; done {done.isoformat()}"
        update_entry(self.conn, "meeting_actions", ("done_date", "history"), (done.isoformat(), history), action_id)


@archived_guard("meeting_action", "withdraw_meeting_action_done")
def _withdraw_meeting_action_done(self: Store, action_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_meeting_action(action_id)
        if not row:
            raise ValueError("meeting action not found — refused, nothing changed")
        if not row["done_date"]:
            raise ValueError(f"action {row['reference']} is not done — nothing to withdraw, refused, nothing changed")
        reason = _reason(fields, "done withdrawal reason")
        history = f"{row['history']}; done {row['done_date']} withdrawn: {reason}"
        self.conn.execute(
            "UPDATE meeting_actions SET done_date=NULL, history=? WHERE id=?",
            (history, action_id),
        )
        self.conn.commit()


@archived_guard("meeting_action", "set_meeting_action_status")
def _set_meeting_action_status(self: Store, action_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_meeting_action(action_id)
        if not row:
            raise ValueError("meeting action not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("a written reason is required to cancel or restore an action — refused, nothing changed")
        too_long = reason_too_long("action status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"action {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"action {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "meeting_actions", ("status", "history"), (status, history), action_id)


@archived_guard("meeting_action", "correct_meeting_action")
def _correct_meeting_action(self: Store, action_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_meeting_action(action_id)
        if not row:
            raise ValueError("meeting action not found — refused, nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"action {row['reference']} is cancelled — restore it before correcting; refused, nothing changed"
            )
        meeting = self.get_meeting(row["meeting_id"])
        meeting = present(meeting, "meeting")
        owner = _owner_name(fields)
        boq_code = _boq_link(self, meeting["contract_id"], fields)
        due = field_date(fields, "due_date", required=True)
        due = present(due, "due")
        reason = _reason(fields, "action correction reason")
        history = (
            f"{row['history']}; corrected owner {row['owner_name'] or 'not recorded'} -> {owner},"
            f" BOQ item {row['boq_item_code'] or 'not linked'} -> {boq_code or 'not linked'},"
            f" due {row['due_date']} -> {due.isoformat()}: {reason}"
        )
        update_entry(
            self.conn,
            "meeting_actions",
            ("owner_name", "boq_item_code", "due_date", "history"),
            (owner, boq_code, due.isoformat(), history),
            action_id,
        )


def _meeting_action_owner_counts(self: Store, contract_id: int, as_of: date | None) -> list[dict[str, Any]]:
    """Open/done/overdue per named owner over standing meetings/actions."""
    by_owner: dict[str, dict[str, Any]] = {}
    for meeting in self.list_meetings(contract_id):
        if meeting["status"] != "standing":
            continue
        for action in self.list_meeting_actions(meeting["id"]):
            if action["status"] != "standing":
                continue
            owner = action["owner_name"] or "owner not recorded"
            entry = by_owner.setdefault(owner, {"owner": owner, "open": 0, "done": 0, "overdue": 0})
            if action["done_date"]:
                entry["done"] += 1
            else:
                entry["open"] += 1
                if as_of is not None and action["due_date"] < as_of.isoformat():
                    entry["overdue"] += 1
    return [by_owner[name] for name in sorted(by_owner)]


def _meeting_action_counts(self: Store, contract_id: int, as_of: date | None) -> dict[str, int]:
    """Open/done counts over standing meetings; overdue only at as_of."""
    counts = {"open": 0, "done": 0, "overdue": 0}
    for meeting in self.list_meetings(contract_id):
        if meeting["status"] != "standing":
            continue
        for action in self.list_meeting_actions(meeting["id"]):
            if action["status"] != "standing":
                continue
            if action["done_date"]:
                counts["done"] += 1
            else:
                counts["open"] += 1
                if as_of is not None and action["due_date"] < as_of.isoformat():
                    counts["overdue"] += 1
    return counts

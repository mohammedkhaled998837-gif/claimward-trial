"""Site access, PM instructions & Bank audit register.

SPD GCC 21.1: the Contractor allows the Project Manager and any
person authorized by the Project Manager (including Bank staff or
consultants, stakeholders and third parties) access to the Site
and to any place where work in connection with the Contract is
being carried out or is intended to be carried out, including to
carry out environmental and social audit.  GCC 22.1: the
Contractor carries out all instructions of the Project Manager
which comply with the applicable laws where the Site is located.
GCC 22.2: accurate and systematic accounts and records clearly
identifying relevant time changes and costs.  GCC 22.3: permit
the Bank and/or persons appointed by the Bank to inspect the site
and/or the accounts, records and other documents, and to have
them audited by auditors appointed by the Bank.

Each event is recorded with its reference, its kind chosen
explicitly (never defaulted), who came or instructed, the
purpose, the event date and the due date stated in the request
or instruction (entered, never invented).  Completion is an
explicit outcome matching the kind: access given or refused, an
instruction carried out or not carried out as unlawful, records
provided or refused.  Completion after the due date is a
recorded fact named late by its days; an event still awaiting
completion is judged overdue only at a date the user chooses.
Every step can be withdrawn or corrected from the screen with a
written reason; history is kept.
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

KINDS = ("site_access", "pm_instruction", "bank_audit")
OUTCOMES = {
    "site_access": ("access_given", "access_refused"),
    "pm_instruction": ("instruction_carried_out", "not_carried_out_unlawful"),
    "bank_audit": ("records_provided", "records_refused"),
}
REFUSED = ("access_refused", "records_refused")


_required = partial(required_field, check_length=False)


_reason = reason_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "party_name",
    "purpose",
    "event_date",
    "due_date",
)


def _list_site_access_events(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "site_access_events", contract_id, "event_date")


def _get_site_access_event(self: Store, event_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "site_access_events", event_id)


@archived_guard("contract", "create_site_access_event")
def _create_site_access_event(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        too_long = name_too_long("event reference", reference)
        if too_long:
            raise ValueError(too_long)
        kind = _required(fields, "kind")
        if kind not in KINDS:
            raise ValueError(
                f"kind {kind!r} is not one of {' / '.join(KINDS)} — choose explicitly, refused, nothing stored"
            )
        party_name = _required(fields, "party_name")
        too_long = name_too_long("party name", party_name)
        if too_long:
            raise ValueError(too_long)
        purpose = _required(fields, "purpose")
        too_long = reason_too_long("purpose", purpose)
        if too_long:
            raise ValueError(too_long)
        event_date = field_date(fields, "event_date", required=True)
        due_date = field_date(fields, "due_date", required=True)
        event_date = present(event_date, "event_date")
        due_date = present(due_date, "due_date")
        if due_date < event_date:
            raise ValueError(
                f"due date {due_date.isoformat()} is before the event date"
                f" {event_date.isoformat()} — refused, nothing stored"
            )
        dup = next(
            (
                e
                for e in self.list_site_access_events(contract_id)
                if identity_key(e["reference"]) == identity_key(reference)
            ),
            None,
        )
        if dup:
            raise ValueError(
                f"event {reference} is the same document as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = f"{kind} {event_date.isoformat()}, due {due_date.isoformat()}: {purpose}"
        return insert_entry(
            self.conn,
            "site_access_events",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                party_name,
                purpose,
                event_date.isoformat(),
                due_date.isoformat(),
                history,
            ),
        )


def _standing_event(self: Store, event_id: int, verb: str) -> dict[str, Any]:
    row = self.get_site_access_event(event_id)
    if not row:
        raise ValueError("site access event not found — refused, nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"event {row['reference']} is cancelled — restore it before {verb}; refused, nothing changed")
    return row


@archived_guard("site_access", "complete_site_access_event")
def _complete_site_access_event(self: Store, event_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_event(self, event_id, "recording a completion")
        if row["outcome"]:
            raise ValueError(
                f"{row['reference']} already completed as {row['outcome']}"
                f" on {row['completed_date']} — withdraw it with a written"
                " reason before recording another; refused, nothing changed"
            )
        outcome = _required(fields, "outcome")
        allowed = OUTCOMES[row["kind"]]
        if outcome not in allowed:
            raise ValueError(
                f"outcome {outcome!r} does not belong to a {row['kind']} event"
                f" ({' / '.join(allowed)}) — choose explicitly, refused,"
                " nothing changed"
            )
        completed = field_date(fields, "completed_date", required=True)
        completed = present(completed, "completed")
        if completed < date.fromisoformat(row["event_date"]):
            raise ValueError(
                f"completed {completed.isoformat()} is before the event date"
                f" {row['event_date']} — refused, nothing changed"
            )
        late = (completed - date.fromisoformat(row["due_date"])).days
        note = f"{outcome} {completed.isoformat()}"
        if late > 0:
            note += f", {late} day(s) late after the due date {row['due_date']}"
        history = f"{row['history']}; {note}"
        update_entry(
            self.conn,
            "site_access_events",
            ("outcome", "completed_date", "history"),
            (outcome, completed.isoformat(), history),
            event_id,
        )


@archived_guard("site_access", "withdraw_site_access_completion")
def _withdraw_site_access_completion(self: Store, event_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_site_access_event(event_id)
        if not row:
            raise ValueError("site access event not found — refused, nothing changed")
        if not row["outcome"]:
            raise ValueError(
                f"event {row['reference']} has no recorded completion — nothing to withdraw, refused, nothing changed"
            )
        reason = _reason(fields, "completion withdrawal reason")
        history = f"{row['history']}; completion {row['outcome']} on {row['completed_date']} withdrawn: {reason}"
        self.conn.execute(
            "UPDATE site_access_events SET outcome=NULL, completed_date=NULL, history=? WHERE id=?",
            (history, event_id),
        )
        self.conn.commit()


@archived_guard("site_access", "correct_site_access_event")
def _correct_site_access_event(self: Store, event_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_site_access_event(event_id)
        if not row:
            raise ValueError("site access event not found — refused, nothing changed")
        party_name = _required(fields, "party_name")
        too_long = name_too_long("party name", party_name)
        if too_long:
            raise ValueError(too_long)
        purpose = _required(fields, "purpose")
        too_long = reason_too_long("purpose", purpose)
        if too_long:
            raise ValueError(too_long)
        reason = _reason(fields, "event correction reason")
        history = (
            f"{row['history']}; party/purpose corrected from"
            f" {row['party_name']!r} / {row['purpose']!r} to"
            f" {party_name!r} / {purpose!r}: {reason}"
        )
        update_entry(
            self.conn,
            "site_access_events",
            ("party_name", "purpose", "history"),
            (party_name, purpose, history),
            event_id,
        )


@archived_guard("site_access", "set_site_access_event_status")
def _set_site_access_event_status(self: Store, event_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_site_access_event(event_id)
        if not row:
            raise ValueError("site access event not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("a written reason is required to cancel or restore an event — refused, nothing changed")
        too_long = reason_too_long("event status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"event {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"event {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "site_access_events", ("status", "history"), (status, history), event_id)


def _site_access_counts(self: Store, contract_id: int, as_of: date | None) -> dict[str, int]:
    """Standing events; overdue is judged only at as_of."""
    counts = {
        "standing": 0,
        "completed": 0,
        "awaiting": 0,
        "late": 0,
        "overdue": 0,
        "access_given": 0,
        "instruction_carried_out": 0,
        "unlawful_not_carried_out": 0,
        "records_provided": 0,
        "refused": 0,
    }
    for row in self.list_site_access_events(contract_id):
        if row["status"] != "standing":
            continue
        counts["standing"] += 1
        if row["outcome"]:
            counts["completed"] += 1
            if date.fromisoformat(row["completed_date"]) > date.fromisoformat(row["due_date"]):
                counts["late"] += 1
            if row["outcome"] in REFUSED:
                counts["refused"] += 1
            elif row["outcome"] == "not_carried_out_unlawful":
                counts["unlawful_not_carried_out"] += 1
            else:
                counts[row["outcome"]] += 1
        else:
            counts["awaiting"] += 1
            if as_of is not None and date.fromisoformat(row["due_date"]) < as_of:
                counts["overdue"] += 1
    return counts

"""Code of conduct register (SPD GCC 28.1).

The Contractor shall have a Code of Conduct for the
Contractor's Personnel, take all necessary measures to
ensure each person is made aware of it including specific
behaviors that are prohibited and understands the
consequences, provide instructions and documentation that
can be understood and seek the person's signature
acknowledging receipt, visibly display it in multiple
locations on the Site and any other place where the Works
will be carried out, as well as in areas outside the Site
accessible to the local community and project affected
people, in languages comprehensible to Contractor's
Personnel, Employer's Personnel and the local community;
the Management Strategy and Implementation Plans include
processes to verify compliance (GCC 28.1).

Each entry records one such fact: personnel made aware
(instructions given), a visible display, or a compliance
verification, chosen explicitly (never defaulted), with its
subject, the language used, and the date it happened.  The
acknowledging signature belongs only to an awareness entry
and is recorded when obtained; an unsigned awareness entry
is named awaiting signature, with its age judged only at a
chosen as-of date -- the source sets no deadline, so none
is invented.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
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

KINDS = {
    "personnel_awareness": "personnel made aware",
    "display": "visibly displayed",
    "compliance_verification": "compliance verification",
}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "subject",
    "language",
    "event_date",
    "description",
)


def _list_code_of_conduct_records(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "code_of_conduct_records", contract_id, "event_date")


def _get_code_of_conduct_record(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "code_of_conduct_records", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_code_of_conduct_record(self, entry_id), "code of conduct")


@archived_guard("contract", "create_code_of_conduct_record")
def _create_code_of_conduct_record(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        subject = _required(fields, "subject")
        language = _required(fields, "language")
        event = _date(fields, "event_date")
        description = _required(fields, "description")
        refuse_duplicate_reference(_list_code_of_conduct_records(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "code_of_conduct_records",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                subject,
                language,
                event,
                description,
                f"{kind} for {subject} in {language} on {event}: {description}",
            ),
        )


@archived_guard("code_of_conduct", "record_code_of_conduct_signature")
def _record_code_of_conduct_signature(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["kind"] != "personnel_awareness":
            raise ValueError(
                f"entry {row['reference']} is a {row['kind']} entry; an "
                "acknowledging signature belongs only to a personnel "
                "awareness entry — refused, nothing changed"
            )
        if row["signed_date"]:
            raise ValueError(
                f"entry {row['reference']} is already signed on "
                f"{row['signed_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        signed = _date(fields, "signed_date")
        if signed < row["event_date"]:
            raise ValueError(
                f"signed_date {signed} is before the instructions date "
                f"{row['event_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        history = (row["history"] + f"\nsignature acknowledging receipt {signed}").strip()
        update_entry(self.conn, "code_of_conduct_records", ("signed_date", "history"), (signed, history), entry_id)


@archived_guard("code_of_conduct", "withdraw_code_of_conduct_signature")
def _withdraw_code_of_conduct_signature(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_code_of_conduct_record(self, entry_id)
        if not row:
            raise ValueError("code of conduct entry not found — nothing changed")
        reason = _reason(reason)
        if not row["signed_date"]:
            raise ValueError(
                f"entry {row['reference']} has no signature recorded; there is nothing to withdraw — nothing changed"
            )
        history = (row["history"] + f"\nsignature withdrawn (was {row['signed_date']}): {reason}").strip()
        self.conn.execute(
            "UPDATE code_of_conduct_records SET signed_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("code_of_conduct", "correct_code_of_conduct_record")
def _correct_code_of_conduct_record(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        subject = _required(fields, "subject")
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected subject/description (was {row['subject']}: {row['description']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "code_of_conduct_records",
            ("subject", "description", "history"),
            (subject, description, history),
            entry_id,
        )


@archived_guard("code_of_conduct", "set_code_of_conduct_status")
def _set_code_of_conduct_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "code_of_conduct_records",
            _get_code_of_conduct_record(self, entry_id),
            status,
            reason,
            "code of conduct",
        )


def code_of_conduct_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one entry at the chosen as-of date."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["kind"] == "display":
        return f"visibly displayed {row['event_date']} in {row['language']} (GCC 28.1)"
    if row["kind"] == "compliance_verification":
        return f"compliance verified {row['event_date']} (GCC 28.1)"
    if row["signed_date"]:
        return f"made aware {row['event_date']}, signature acknowledging receipt {row['signed_date']} (GCC 28.1)"
    if as_of is None:
        return f"made aware {row['event_date']}, awaiting signature; choose an as_of date to judge its age (GCC 28.1)"
    days = (as_of - date.fromisoformat(row["event_date"])).days
    return f"made aware {row['event_date']}, awaiting signature {days} days at {as_of.isoformat()} (GCC 28.1)"


def _code_of_conduct_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, int]:
    totals = {
        "standing": 0,
        "awareness": 0,
        "displays": 0,
        "verifications": 0,
        "signed": 0,
        "awaiting_signature": 0,
    }
    rows = [r for r in _list_code_of_conduct_records(self, contract_id) if r["status"] == "standing"]
    for row in rows:
        totals["standing"] += 1
        if row["kind"] == "personnel_awareness":
            totals["awareness"] += 1
            if row["signed_date"]:
                totals["signed"] += 1
            else:
                totals["awaiting_signature"] += 1
        elif row["kind"] == "display":
            totals["displays"] += 1
        else:
            totals["verifications"] += 1
    return totals

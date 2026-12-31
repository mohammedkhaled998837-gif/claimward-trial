"""Security of the site register (SPD GCC 29.1).

GCC 29.1: the Contractor is responsible for the security of
the Site and for keeping unauthorized persons off it.
Authorized persons are limited to the Contractor's Personnel,
the Employer's Personnel, and any other personnel identified
as authorized (including the Employer's other contractors) by
a notice from the Employer or the Project Manager.  Subject
to GCC 16.2, the Contractor submits a security management
plan for the Project Manager's No-objection, conducts
background checks on security personnel, trains them (or
determines they are properly trained) in the use of force
(and firearms where applicable) and appropriate conduct, and
requires them to act within the applicable Laws and the
Specification.  No use of force by security personnel except
for preventive and defensive purposes in proportion to the
nature and extent of the threat; additional Specification
requirements also apply.

Each record's kind is chosen explicitly (never defaulted):
a security plan submission with the PM No-objection decision,
an authorized-personnel notice, a retained security person
with background-check and training dates, an
unauthorized-person incident, or a use-of-force incident
whose purpose is chosen explicitly so force that was not
preventive/defensive is named.  Every step can be withdrawn
or corrected from the screen with a written reason; history
is kept.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, reason_field, required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import get_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = (
    "security_plan",
    "authorized_notice",
    "security_personnel",
    "unauthorized_incident",
    "use_of_force",
)
DECISIONS = ("no_objection", "objection")
PURPOSES = ("preventive", "defensive", "other")


_required = partial(required_field, check_length=False)


_reason = reason_field


_choice = partial(choice_field, style="tuple_slash_required")


def _list_site_security_records(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "site_security_records", contract_id, "event_date")


def _get_site_security_record(self: Store, record_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "site_security_records", record_id)


@archived_guard("contract", "create_site_security_record")
def _create_site_security_record(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        too_long = name_too_long("record reference", reference)
        if too_long:
            raise ValueError(too_long)
        kind = _choice(fields, "kind", KINDS)
        subject = _required(fields, "subject")
        too_long = name_too_long("subject", subject)
        if too_long:
            raise ValueError(too_long)
        event = field_date(fields, "event_date", required=True)
        event = present(event, "event")
        description = _required(fields, "description")
        too_long = reason_too_long("description", description)
        if too_long:
            raise ValueError(too_long)
        purpose = ""
        if kind == "use_of_force":
            purpose = _choice(fields, "purpose", PURPOSES)
        elif str(fields.get("purpose") or "").strip():
            raise ValueError("purpose belongs only on a use-of-force incident (GCC 29.1) — refused, nothing stored")
        dup = next(
            (
                r
                for r in self.list_site_security_records(contract_id)
                if identity_key(r["reference"]) == identity_key(reference)
            ),
            None,
        )
        if dup:
            raise ValueError(
                f"record {reference} is the same document as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = f"{kind} {event.isoformat()}" + (f" purpose {purpose}" if purpose else "")
        cur = self.conn.execute(
            "INSERT INTO site_security_records"
            " (contract_id, reference, kind, subject, event_date, description, purpose, history)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (contract_id, reference, kind, subject, event.isoformat(), description, purpose, history),
        )
        self.conn.commit()
        return cur.lastrowid


def _standing_record(self: Store, record_id: int, verb: str) -> dict[str, Any]:
    row = self.get_site_security_record(record_id)
    if not row:
        raise ValueError("site security record not found — refused, nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"record {row['reference']} is cancelled — restore it before {verb}; refused, nothing changed")
    return row


@archived_guard("site_security", "record_site_security_decision")
def _record_site_security_decision(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_record(self, record_id, "recording a decision")
        if row["kind"] != "security_plan":
            raise ValueError(
                f"{row['reference']} is a {row['kind']} record, not a security"
                " plan — the PM No-objection belongs on the plan submission"
                " (GCC 29.1); refused, nothing changed"
            )
        if row["decision"]:
            raise ValueError(
                f"{row['reference']} already has the PM decision {row['decision']}"
                f" on {row['decision_date']} — withdraw it with a written"
                " reason before recording another; refused, nothing changed"
            )
        decision = _choice(fields, "decision", DECISIONS)
        decided = field_date(fields, "decision_date", required=True)
        decided = present(decided, "decided")
        if decided < date.fromisoformat(row["event_date"]):
            raise ValueError(
                f"decision date {decided.isoformat()} is before the submitted"
                f" date {row['event_date']} — refused, nothing changed"
            )
        history = f"{row['history']}; PM {decision} {decided.isoformat()} (GCC 29.1)"
        update_entry(
            self.conn,
            "site_security_records",
            ("decision", "decision_date", "history"),
            (decision, decided.isoformat(), history),
            record_id,
        )


@archived_guard("site_security", "withdraw_site_security_decision")
def _withdraw_site_security_decision(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_site_security_record(record_id)
        if not row:
            raise ValueError("site security record not found — refused, nothing changed")
        if not row["decision"]:
            raise ValueError(
                f"record {row['reference']} has no recorded PM decision — nothing to withdraw, refused, nothing changed"
            )
        reason = _reason(fields, "decision withdrawal reason")
        history = f"{row['history']}; PM {row['decision']} {row['decision_date']} withdrawn: {reason}"
        self.conn.execute(
            "UPDATE site_security_records SET decision=NULL, decision_date=NULL, history=? WHERE id=?",
            (history, record_id),
        )
        self.conn.commit()


_FACTS = {
    "check": ("check_date", "background check"),
    "training": ("training_date", "training"),
}


@archived_guard("site_security", "record_site_security_fact")
def _record_site_security_fact(self: Store, record_id: int, fact: str, fields: dict[str, Any]) -> None:
    column, label = _FACTS[fact]
    with self.immediate():
        row = _standing_record(self, record_id, f"recording the {label}")
        if row["kind"] != "security_personnel":
            raise ValueError(
                f"{row['reference']} is a {row['kind']} record, not security"
                f" personnel — the {label} belongs on the retained person"
                " (GCC 29.1); refused, nothing changed"
            )
        if row[column]:
            raise ValueError(
                f"{row['reference']} already has the {label} {row[column]}"
                " — withdraw it with a written reason before recording"
                " another; refused, nothing changed"
            )
        when = field_date(fields, "fact_date", required=True)
        when = present(when, "when")
        if when < date.fromisoformat(row["event_date"]):
            raise ValueError(
                f"{label} date {when.isoformat()} is before the retained"
                f" date {row['event_date']} — refused, nothing changed"
            )
        history = f"{row['history']}; {label} {when.isoformat()} (GCC 29.1)"
        update_entry(self.conn, "site_security_records", (column, "history"), (when.isoformat(), history), record_id)


@archived_guard("site_security", "withdraw_site_security_fact")
def _withdraw_site_security_fact(self: Store, record_id: int, fact: str, fields: dict[str, Any]) -> None:
    column, label = _FACTS[fact]
    with self.immediate():
        row = self.get_site_security_record(record_id)
        if not row:
            raise ValueError("site security record not found — refused, nothing changed")
        if not row[column]:
            raise ValueError(
                f"record {row['reference']} has no recorded {label} — nothing to withdraw, refused, nothing changed"
            )
        reason = _reason(fields, f"{label} withdrawal reason")
        history = f"{row['history']}; {label} {row[column]} withdrawn: {reason}"
        self.conn.execute(
            f"UPDATE site_security_records SET {column}=NULL, history=? WHERE id=?",
            (history, record_id),
        )
        self.conn.commit()


@archived_guard("site_security", "correct_site_security_record")
def _correct_site_security_record(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_site_security_record(record_id)
        if not row:
            raise ValueError("site security record not found — refused, nothing changed")
        description = _required(fields, "description")
        too_long = reason_too_long("description", description)
        if too_long:
            raise ValueError(too_long)
        reason = _reason(fields, "record correction reason")
        history = f"{row['history']}; description corrected from {row['description']!r} to {description!r}: {reason}"
        update_entry(self.conn, "site_security_records", ("description", "history"), (description, history), record_id)


@archived_guard("site_security", "set_site_security_record_status")
def _set_site_security_record_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_site_security_record(record_id)
        if not row:
            raise ValueError("site security record not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("a written reason is required to cancel or restore a record — refused, nothing changed")
        too_long = reason_too_long("record status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"record {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"record {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "site_security_records", ("status", "history"), (status, history), record_id)


def _site_security_counts(self: Store, contract_id: int, as_of: date | None) -> dict[str, int]:
    """Standing records; as_of only counts the No-objection wait
    on the page, never a guessed judgement here."""
    counts = {
        "standing": 0,
        "plans": 0,
        "awaiting_no_objection": 0,
        "no_objection": 0,
        "objected": 0,
        "authorized_notices": 0,
        "security_personnel": 0,
        "missing_check": 0,
        "missing_training": 0,
        "unauthorized_incidents": 0,
        "use_of_force": 0,
        "force_not_preventive_defensive": 0,
    }
    for row in self.list_site_security_records(contract_id):
        if row["status"] != "standing":
            continue
        counts["standing"] += 1
        if row["kind"] == "security_plan":
            counts["plans"] += 1
            if row["decision"] == "no_objection":
                counts["no_objection"] += 1
            elif row["decision"] == "objection":
                counts["objected"] += 1
            else:
                counts["awaiting_no_objection"] += 1
        elif row["kind"] == "authorized_notice":
            counts["authorized_notices"] += 1
        elif row["kind"] == "security_personnel":
            counts["security_personnel"] += 1
            if not row["check_date"]:
                counts["missing_check"] += 1
            if not row["training_date"]:
                counts["missing_training"] += 1
        elif row["kind"] == "unauthorized_incident":
            counts["unauthorized_incidents"] += 1
        elif row["kind"] == "use_of_force":
            counts["use_of_force"] += 1
            if row["purpose"] == "other":
                counts["force_not_preventive_defensive"] += 1
    return counts

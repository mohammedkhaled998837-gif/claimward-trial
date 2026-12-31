"""Mobilization approval & C-ESMP review register (SPD GCC 16.2).

GCC 16.2: the Contractor shall not carry out mobilization to the
Site unless the Project Manager gives approval to the measures
proposed to address environmental and social risks and impacts,
applying at a minimum the Management Strategies and
Implementation Plans (MSIPs) and Code of Conduct from the Bid.
Additional MSIPs necessary for ongoing Works are submitted for
PM approval; together they form the Contractor's Environmental
and Social Management Plan (C-ESMP).  The Contractor reviews the
C-ESMP periodically, not less than every six months, updates it
as required, and submits the updated C-ESMP for PM approval.

Each submission is recorded with its reference, the kind chosen
explicitly (never defaulted), the submitted date and a
description.  The PM decision (approved / rejected, chosen
explicitly) is recorded with its date.  A mobilization date can
only be recorded on a mobilization submission the PM approved,
and not before the approval date; the approval cannot be
withdrawn while a mobilization date stands.  The next C-ESMP
review falls due six calendar months after the latest standing
approved C-ESMP update approval; it is judged overdue only at a
date the user chooses.  Every step can be withdrawn or corrected
from the screen with a written reason; history is kept.
"""

from __future__ import annotations

import calendar
from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, reason_field, required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import get_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = ("mobilization", "additional_msip", "cesmp_update")
DECISIONS = ("approved", "rejected")
REVIEW_MONTHS = 6


_required = partial(required_field, check_length=False)


_reason = reason_field


_choice = partial(choice_field, style="tuple_slash_required")


def _add_months(day: date, months: int) -> date:
    total = day.year * 12 + (day.month - 1) + months
    year, month = divmod(total, 12)
    month += 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def _list_mobilization_submissions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "mobilization_submissions", contract_id, "submitted_date")


def _get_mobilization_submission(self: Store, submission_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "mobilization_submissions", submission_id)


@archived_guard("contract", "create_mobilization_submission")
def _create_mobilization_submission(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        too_long = name_too_long("submission reference", reference)
        if too_long:
            raise ValueError(too_long)
        kind = _choice(fields, "kind", KINDS)
        submitted = field_date(fields, "submitted_date", required=True)
        submitted = present(submitted, "submitted")
        description = _required(fields, "description")
        too_long = reason_too_long("description", description)
        if too_long:
            raise ValueError(too_long)
        dup = next(
            (
                s
                for s in self.list_mobilization_submissions(contract_id)
                if identity_key(s["reference"]) == identity_key(reference)
            ),
            None,
        )
        if dup:
            raise ValueError(
                f"submission {reference} is the same document as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = f"{kind} submitted {submitted.isoformat()}"
        cur = self.conn.execute(
            "INSERT INTO mobilization_submissions"
            " (contract_id, reference, kind, submitted_date, description, history)"
            " VALUES (?,?,?,?,?,?)",
            (contract_id, reference, kind, submitted.isoformat(), description, history),
        )
        self.conn.commit()
        return cur.lastrowid


def _standing_submission(self: Store, submission_id: int, verb: str) -> dict[str, Any]:
    row = self.get_mobilization_submission(submission_id)
    if not row:
        raise ValueError("mobilization submission not found — refused, nothing changed")
    if row["status"] != "standing":
        raise ValueError(
            f"submission {row['reference']} is cancelled — restore it before {verb}; refused, nothing changed"
        )
    return row


@archived_guard("mobilization", "record_mobilization_decision")
def _record_mobilization_decision(self: Store, submission_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_submission(self, submission_id, "recording a decision")
        if row["decision"]:
            raise ValueError(
                f"{row['reference']} already has the PM decision {row['decision']}"
                f" on {row['decision_date']} — withdraw it with a written"
                " reason before recording another; refused, nothing changed"
            )
        decision = _choice(fields, "decision", DECISIONS)
        decided = field_date(fields, "decision_date", required=True)
        decided = present(decided, "decided")
        if decided < date.fromisoformat(row["submitted_date"]):
            raise ValueError(
                f"decision date {decided.isoformat()} is before the submitted"
                f" date {row['submitted_date']} — refused, nothing changed"
            )
        history = f"{row['history']}; PM {decision} {decided.isoformat()} (GCC 16.2)"
        update_entry(
            self.conn,
            "mobilization_submissions",
            ("decision", "decision_date", "history"),
            (decision, decided.isoformat(), history),
            submission_id,
        )


@archived_guard("mobilization", "withdraw_mobilization_decision")
def _withdraw_mobilization_decision(self: Store, submission_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_mobilization_submission(submission_id)
        if not row:
            raise ValueError("mobilization submission not found — refused, nothing changed")
        if not row["decision"]:
            raise ValueError(
                f"submission {row['reference']} has no recorded PM decision"
                " — nothing to withdraw, refused, nothing changed"
            )
        if row["mobilized_date"]:
            raise ValueError(
                f"{row['reference']} mobilized {row['mobilized_date']} on this"
                " approval — withdraw the mobilization date with a written"
                " reason before withdrawing the approval; refused, nothing changed"
            )
        reason = _reason(fields, "decision withdrawal reason")
        history = f"{row['history']}; PM {row['decision']} {row['decision_date']} withdrawn: {reason}"
        self.conn.execute(
            "UPDATE mobilization_submissions SET decision=NULL, decision_date=NULL, history=? WHERE id=?",
            (history, submission_id),
        )
        self.conn.commit()


@archived_guard("mobilization", "record_mobilized")
def _record_mobilized(self: Store, submission_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_submission(self, submission_id, "recording mobilization")
        if row["kind"] != "mobilization":
            raise ValueError(
                f"{row['reference']} is a {row['kind']} submission, not a"
                " mobilization submission — a mobilization date belongs on"
                " the mobilization submission; refused, nothing changed"
            )
        if row["mobilized_date"]:
            raise ValueError(
                f"{row['reference']} already mobilized {row['mobilized_date']}"
                " — withdraw it with a written reason before recording"
                " another; refused, nothing changed"
            )
        if row["decision"] != "approved":
            state = (
                f"the PM {row['decision']} it {row['decision_date']}"
                if row["decision"]
                else "no PM approval is recorded"
            )
            raise ValueError(
                f"{row['reference']} shall not mobilize without the Project"
                f" Manager's approval (GCC 16.2) and {state}"
                " — refused, nothing changed"
            )
        mobilized = field_date(fields, "mobilized_date", required=True)
        mobilized = present(mobilized, "mobilized")
        if mobilized < date.fromisoformat(row["decision_date"]):
            raise ValueError(
                f"mobilized {mobilized.isoformat()} is before the PM approval"
                f" {row['decision_date']} — mobilization shall not precede"
                " approval (GCC 16.2); refused, nothing changed"
            )
        history = f"{row['history']}; mobilized {mobilized.isoformat()} after PM approval {row['decision_date']}"
        update_entry(
            self.conn,
            "mobilization_submissions",
            ("mobilized_date", "history"),
            (mobilized.isoformat(), history),
            submission_id,
        )


@archived_guard("mobilization", "withdraw_mobilized")
def _withdraw_mobilized(self: Store, submission_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_mobilization_submission(submission_id)
        if not row:
            raise ValueError("mobilization submission not found — refused, nothing changed")
        if not row["mobilized_date"]:
            raise ValueError(
                f"submission {row['reference']} has no recorded mobilization"
                " date — nothing to withdraw, refused, nothing changed"
            )
        reason = _reason(fields, "mobilization withdrawal reason")
        history = f"{row['history']}; mobilized {row['mobilized_date']} withdrawn: {reason}"
        self.conn.execute(
            "UPDATE mobilization_submissions SET mobilized_date=NULL, history=? WHERE id=?",
            (history, submission_id),
        )
        self.conn.commit()


@archived_guard("mobilization", "correct_mobilization_submission")
def _correct_mobilization_submission(self: Store, submission_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_mobilization_submission(submission_id)
        if not row:
            raise ValueError("mobilization submission not found — refused, nothing changed")
        description = _required(fields, "description")
        too_long = reason_too_long("description", description)
        if too_long:
            raise ValueError(too_long)
        reason = _reason(fields, "submission correction reason")
        history = f"{row['history']}; description corrected from {row['description']!r} to {description!r}: {reason}"
        update_entry(
            self.conn, "mobilization_submissions", ("description", "history"), (description, history), submission_id
        )


@archived_guard("mobilization", "set_mobilization_submission_status")
def _set_mobilization_submission_status(self: Store, submission_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_mobilization_submission(submission_id)
        if not row:
            raise ValueError("mobilization submission not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError(
                "a written reason is required to cancel or restore a submission — refused, nothing changed"
            )
        too_long = reason_too_long("submission status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"submission {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"submission {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "mobilization_submissions", ("status", "history"), (status, history), submission_id)


def _cesmp_review_due(self: Store, contract_id: int) -> date | None:
    """Six calendar months after the latest standing approved
    C-ESMP update approval (GCC 16.2 review period), or None when
    no approved C-ESMP update is recorded — never guessed."""
    approvals = [
        date.fromisoformat(row["decision_date"])
        for row in self.list_mobilization_submissions(contract_id)
        if row["status"] == "standing" and row["kind"] == "cesmp_update" and row["decision"] == "approved"
    ]
    if not approvals:
        return None
    return _add_months(max(approvals), REVIEW_MONTHS)


def _mobilization_counts(self: Store, contract_id: int, as_of: date | None) -> dict[str, int]:
    """Standing submissions; the review is overdue only at as_of."""
    counts = {
        "standing": 0,
        "awaiting_approval": 0,
        "approved": 0,
        "rejected": 0,
        "mobilized": 0,
        "review_overdue": 0,
    }
    for row in self.list_mobilization_submissions(contract_id):
        if row["status"] != "standing":
            continue
        counts["standing"] += 1
        if row["decision"] == "approved":
            counts["approved"] += 1
        elif row["decision"] == "rejected":
            counts["rejected"] += 1
        else:
            counts["awaiting_approval"] += 1
        if row["mobilized_date"]:
            counts["mobilized"] += 1
    due = self.cesmp_review_due(contract_id)
    if due is not None and as_of is not None and due < as_of:
        counts["review_overdue"] = 1
    return counts

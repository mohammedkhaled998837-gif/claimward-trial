"""Health and safety register (SPD GCC 18.1-18.2).

The Contractor shall be responsible for the safety of all
activities on the Site (GCC 18.1) and shall, among other
duties (GCC 18.2(a)-(l)), comply with health and safety
regulations, laws and Contract obligations, take care for
persons entitled to be on the Site, keep the Site clear of
unnecessary obstruction, provide fencing, lighting, safe
access, guarding and watching until the Contract Completion
Certificate, provide health and safety training and maintain
training records, engage Contractor's Personnel in health
and safety (including personal protective equipment without
expense to them), put in place workplace processes to report
work situations believed not safe or healthy and to remove
themselves from imminent and serious danger, not require
personnel who removed themselves to return until necessary
remedial action has been taken (and not retaliate), and
establish a system for regular (not less than six-monthly)
review of health and safety performance and the working
environment.  Subject to GCC 16.2, the Contractor submits
to the Project Manager for approval a health and safety
manual prepared for the Works and the Site.

Each entry is a manual, one lettered GCC 18.2 duty, or an
unsafe-situation report, chosen explicitly and never
defaulted.  Approval, completion/remedial action and return
to work are recorded facts with dates; a person who removed
themselves is never recorded as returned before the
remedial action is recorded (GCC 18.2(j)).
"""

from __future__ import annotations

import calendar
from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, optional_date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "manual": "health and safety manual",
    "duty": "GCC 18.2 duty",
    "unsafe_report": "unsafe situation report",
}

DUTIES = {
    "a": "(a) comply with health and safety regulations and Laws",
    "b": "(b) comply with Contract health and safety obligations",
    "c": "(c) care for persons entitled to be on the Site",
    "d": "(d) keep Site clear of unnecessary obstruction",
    "e": "(e) fencing, lighting, safe access, guarding and watching",
    "f": "(f) Temporary Works for public and adjacent owners",
    "g": "(g) health and safety training and training records",
    "h": "(h) engage personnel; PPE without expense to personnel",
    "i": "(i) report unsafe situations; remove from serious danger",
    "j": "(j) no return before remedial action; no retaliation",
    "k": "(k) collaborate where others work on or near the Site",
    "l": "(l) six-monthly health and safety review system",
}


_required = required_field


_reason = reason_text


_date = date_field


_optional_date = optional_date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "duty_code",
    "worker_removed",
    "place",
    "recorded_date",
    "due_date",
    "description",
    "responsible_person",
)


def _list_health_safety(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "health_safety_entries", contract_id, "recorded_date")


def _get_health_safety(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "health_safety_entries", entry_id)


@archived_guard("contract", "create_health_safety")
def _create_health_safety(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = str(fields.get("kind") or "").strip()
        if kind not in KINDS:
            raise ValueError(
                f"kind must be chosen explicitly as one of {sorted(KINDS)} (got {kind!r}) — refused, nothing stored"
            )
        duty_code = str(fields.get("duty_code") or "").strip()
        worker_removed = str(fields.get("worker_removed") or "").strip()
        if kind == "duty":
            if duty_code not in DUTIES:
                raise ValueError(
                    "duty_code must name the GCC 18.2 duty letter (a)-(l) explicitly "
                    f"(got {duty_code!r}) — refused, nothing stored"
                )
        elif duty_code:
            raise ValueError(
                f"duty_code {duty_code!r} belongs to a duty entry only; a {kind} "
                "names no letter — refused, nothing stored"
            )
        if kind == "unsafe_report":
            if worker_removed not in ("yes", "no"):
                raise ValueError(
                    "worker_removed must be chosen explicitly as yes or no: did the "
                    "person remove themselves from the situation (GCC 18.2(i))? "
                    "— refused, nothing stored"
                )
        elif worker_removed:
            raise ValueError(
                f"worker_removed belongs to an unsafe_report only; a {kind} records "
                "no removal — refused, nothing stored"
            )
        place = _required(fields, "place")
        recorded = _date(fields, "recorded_date")
        due = _optional_date(fields, "due_date")
        if due and due < recorded:
            raise ValueError(f"due_date {due} is before the recorded date {recorded} — refused, nothing stored")
        description = _required(fields, "description")
        responsible = _required(fields, "responsible_person")
        for row in _list_health_safety(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "health_safety_entries",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                duty_code or None,
                worker_removed or None,
                place,
                recorded,
                due,
                description,
                responsible,
                f"{kind} {duty_code} recorded {recorded} at {place}: {description}",
            ),
        )


@archived_guard("health_safety", "approve_health_safety_manual")
def _approve_health_safety_manual(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_health_safety(self, entry_id), "health and safety")
        if row["kind"] != "manual":
            raise ValueError(
                f"entry {row['reference']} is a {row['kind']}, not a health and "
                "safety manual; only the manual is submitted to the Project "
                "Manager for approval (GCC 18.2) — nothing changed"
            )
        if row["approval_date"]:
            raise ValueError(
                f"manual {row['reference']} was already approved on "
                f"{row['approval_date']} ({row['approval_reference']}); withdraw "
                "that approval with a reason before recording another — nothing changed"
            )
        approval_date = _date(fields, "approval_date")
        approval_reference = _required(fields, "approval_reference")
        if approval_date < row["recorded_date"]:
            raise ValueError(
                f"approval date {approval_date} is before the manual was "
                f"submitted {row['recorded_date']} — refused, nothing changed"
            )
        history = (row["history"] + f"\nmanual approved by PM {approval_date} ({approval_reference})").strip()
        update_entry(
            self.conn,
            "health_safety_entries",
            ("approval_date", "approval_reference", "history"),
            (approval_date, approval_reference, history),
            entry_id,
        )


@archived_guard("health_safety", "withdraw_health_safety_approval")
def _withdraw_health_safety_approval(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_health_safety(self, entry_id)
        if not row:
            raise ValueError("health and safety entry not found — nothing changed")
        reason = _reason(reason)
        if not row["approval_date"]:
            raise ValueError(f"entry {row['reference']} has no manual approval to withdraw — nothing changed")
        history = (
            row["history"] + f"\nmanual approval withdrawn (was {row['approval_date']}, "
            f"{row['approval_reference']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE health_safety_entries SET approval_date=NULL, approval_reference=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("health_safety", "complete_health_safety")
def _complete_health_safety(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_health_safety(self, entry_id), "health and safety")
        if row["kind"] == "manual":
            raise ValueError(
                f"manual {row['reference']} is completed by Project Manager "
                "approval (GCC 18.2), not by a completion fact — nothing changed"
            )
        if row["completed_date"]:
            raise ValueError(
                f"entry {row['reference']} was already completed on "
                f"{row['completed_date']}; withdraw that completion with a "
                "reason before recording another — nothing changed"
            )
        completed_date = _date(fields, "completed_date")
        completed_by = _required(fields, "completed_by")
        if completed_date < row["recorded_date"]:
            raise ValueError(
                f"completed date {completed_date} is before the recorded date "
                f"{row['recorded_date']} — refused, nothing changed"
            )
        history = (row["history"] + f"\ncompleted/remedial action {completed_date} by {completed_by}").strip()
        update_entry(
            self.conn,
            "health_safety_entries",
            ("completed_date", "completed_by", "history"),
            (completed_date, completed_by, history),
            entry_id,
        )


@archived_guard("health_safety", "withdraw_health_safety_completion")
def _withdraw_health_safety_completion(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_health_safety(self, entry_id)
        if not row:
            raise ValueError("health and safety entry not found — nothing changed")
        reason = _reason(reason)
        if row["returned_date"]:
            raise ValueError(
                f"entry {row['reference']} records a return to work on "
                f"{row['returned_date']}; withdraw the return before the "
                "remedial completion — nothing changed"
            )
        if not row["completed_date"]:
            raise ValueError(f"entry {row['reference']} has no completion to withdraw — nothing changed")
        history = (
            row["history"] + f"\ncompletion withdrawn (was {row['completed_date']} by {row['completed_by']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE health_safety_entries SET completed_date=NULL, completed_by=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("health_safety", "record_health_safety_return")
def _record_health_safety_return(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_health_safety(self, entry_id), "health and safety")
        if row["kind"] != "unsafe_report" or row["worker_removed"] != "yes":
            raise ValueError(
                f"entry {row['reference']} records nobody who removed "
                "themselves, so no return to work is recorded for it "
                "(GCC 18.2(i)-(j)) — nothing changed"
            )
        if row["returned_date"]:
            raise ValueError(
                f"entry {row['reference']} already records a return on "
                f"{row['returned_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        if not row["completed_date"]:
            raise ValueError(
                "personnel who removed themselves shall not be required to "
                "return to work until necessary remedial action to correct "
                f"the situation has been taken (GCC 18.2(j)); entry "
                f"{row['reference']} has no remedial completion recorded "
                "— refused, nothing changed"
            )
        returned_date = _date(fields, "returned_date")
        if returned_date < row["completed_date"]:
            raise ValueError(
                f"returned date {returned_date} is before the remedial "
                f"completion {row['completed_date']} (GCC 18.2(j)) — refused, nothing changed"
            )
        history = (row["history"] + f"\nreturned to work {returned_date} after remedial action").strip()
        update_entry(
            self.conn, "health_safety_entries", ("returned_date", "history"), (returned_date, history), entry_id
        )


@archived_guard("health_safety", "withdraw_health_safety_return")
def _withdraw_health_safety_return(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_health_safety(self, entry_id)
        if not row:
            raise ValueError("health and safety entry not found — nothing changed")
        reason = _reason(reason)
        if not row["returned_date"]:
            raise ValueError(f"entry {row['reference']} has no return to withdraw — nothing changed")
        history = (row["history"] + f"\nreturn withdrawn (was {row['returned_date']}): {reason}").strip()
        self.conn.execute(
            "UPDATE health_safety_entries SET returned_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("health_safety", "correct_health_safety")
def _correct_health_safety(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_health_safety(self, entry_id), "health and safety")
        if row["approval_date"] or row["completed_date"] or row["returned_date"]:
            raise ValueError(
                f"entry {row['reference']} has an approval/completion/return "
                "fact; withdraw it with a reason before correcting the entry "
                "— nothing changed"
            )
        description = _required(fields, "description")
        place = _required(fields, "place")
        responsible = _required(fields, "responsible_person")
        due = _optional_date(fields, "due_date")
        if due and due < row["recorded_date"]:
            raise ValueError(
                f"due_date {due} is before the recorded date {row['recorded_date']} — refused, nothing changed"
            )
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected (was {row['description']} at {row['place']}, "
            f"responsible {row['responsible_person']}, due {row['due_date']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "health_safety_entries",
            ("description", "place", "responsible_person", "due_date", "history"),
            (description, place, responsible, due, history),
            entry_id,
        )


@archived_guard("health_safety", "set_health_safety_status")
def _set_health_safety_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "health_safety_entries", _get_health_safety(self, entry_id), status, reason, "health and safety"
        )


def next_review_due(completed_date: str) -> str:
    """Six calendar months after a completed (l) review."""
    day = date.fromisoformat(completed_date)
    month = day.month + 6
    year = day.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last)).isoformat()


def health_safety_standing(row: dict[str, Any]) -> str:
    """Named standing of one health and safety entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["kind"] == "manual":
        if row["approval_date"]:
            return f"manual approved by PM {row['approval_date']} ({row['approval_reference']}) (GCC 18.2)"
        return "manual submitted, awaiting PM approval (GCC 18.2)"
    if row["kind"] == "unsafe_report":
        if row["returned_date"]:
            return f"remedial action {row['completed_date']}; returned to work {row['returned_date']}"
        if row["completed_date"]:
            away = "person still away; " if row["worker_removed"] == "yes" else ""
            return f"{away}remedial action completed {row['completed_date']} by {row['completed_by']}"
        if row["worker_removed"] == "yes":
            return (
                "awaiting remedial action; person removed themselves and "
                "shall not be required to return before it (GCC 18.2(j))"
            )
        return "awaiting remedial action (GCC 18.2(i))"
    duty = DUTIES[row["duty_code"]]
    if row["completed_date"]:
        text = f"duty {duty} completed {row['completed_date']} by {row['completed_by']}"
        if row["duty_code"] == "l":
            text += f"; next six-monthly review due {next_review_due(row['completed_date'])} (GCC 18.2(l))"
        return text
    due = f", due {row['due_date']}" if row["due_date"] else ", no due date recorded"
    return f"duty {duty} open{due}"


def _health_safety_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "manuals": 0,
        "manuals_approved": 0,
        "manuals_awaiting_approval": 0,
        "duties": 0,
        "duties_done": 0,
        "duties_open": 0,
        "unsafe_reports": 0,
        "unsafe_open": 0,
        "workers_away": 0,
        "returned": 0,
        "overdue": 0 if as_of else None,
    }
    for row in _list_health_safety(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if row["kind"] == "manual":
            totals["manuals"] += 1
            if row["approval_date"]:
                totals["manuals_approved"] += 1
            else:
                totals["manuals_awaiting_approval"] += 1
        elif row["kind"] == "duty":
            totals["duties"] += 1
            if row["completed_date"]:
                totals["duties_done"] += 1
            else:
                totals["duties_open"] += 1
        else:
            totals["unsafe_reports"] += 1
            if not row["completed_date"]:
                totals["unsafe_open"] += 1
            if row["worker_removed"] == "yes" and not row["returned_date"]:
                totals["workers_away"] += 1
            if row["returned_date"]:
                totals["returned"] += 1
        if (
            as_of
            and row["kind"] != "manual"
            and not row["completed_date"]
            and row["due_date"]
            and row["due_date"] < as_of
        ):
            totals["overdue"] += 1
    return totals

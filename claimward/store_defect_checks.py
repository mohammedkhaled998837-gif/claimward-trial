"""Defect check / search register (SPD GCC 36.1).

The Project Manager checks the Contractor's work and notifies
the Contractor of any Defects found; such checking does not
affect the Contractor's responsibilities.  The Project Manager
may also instruct the Contractor to search for a Defect and to
uncover and test any work the Project Manager considers may
have a Defect.  The register records each check notification
and each search instruction exactly as issued and, once known,
its outcome; a standing entry with no outcome yet is named
awaiting outcome.  Nothing is decided here: recording a check
does not change who is responsible for the work.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = ("check_notification", "search_instruction")
OUTCOMES = ("defect_found", "no_defect")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "kind",
    "check_date",
    "work_description",
)


def _list_defect_checks(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "defect_checks", contract_id, "check_date")


def _get_defect_check(self: Store, check_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "defect_checks", check_id)


@archived_guard("contract", "create_defect_check")
def _create_defect_check(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = str(fields.get("kind") or "").strip()
        if kind not in KINDS:
            raise ValueError(
                "kind must be chosen explicitly as check_notification or "
                f"search_instruction (got {kind!r}) — refused, nothing stored"
            )
        raw_date = str(fields.get("check_date") or "").strip()
        if not raw_date:
            raise ValueError("check_date is required — refused, nothing stored")
        check_date = parse_date(raw_date, "check_date")
        work_description = _required(fields, "work_description")
        for row in _list_defect_checks(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"defect check {reference} is the same check as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one check) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "defect_checks",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                check_date,
                work_description,
                f"{kind} {reference} on {check_date}",
            ),
        )


@archived_guard("defect_check", "record_defect_check_outcome")
def _record_defect_check_outcome(self: Store, check_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_defect_check(self, check_id)
        if not row:
            raise ValueError("defect check not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"defect check {row['reference']} is {row['status']}; "
                "an outcome cannot be recorded on it — nothing changed"
            )
        if row["outcome"]:
            raise ValueError(
                f"defect check {row['reference']} already has outcome "
                f"{row['outcome']} on {row['outcome_date']}; withdraw it "
                "with a reason before recording another — nothing changed"
            )
        outcome = str(fields.get("outcome") or "").strip()
        if outcome not in OUTCOMES:
            raise ValueError(
                "outcome must be chosen explicitly as defect_found or "
                f"no_defect (got {outcome!r}) — refused, nothing changed"
            )
        raw_date = str(fields.get("outcome_date") or "").strip()
        if not raw_date:
            raise ValueError("outcome_date is required — refused, nothing changed")
        outcome_date = parse_date(raw_date, "outcome_date")
        if outcome_date < row["check_date"]:
            raise ValueError(
                f"outcome_date {outcome_date} is before the check "
                f"date {row['check_date']} of check "
                f"{row['reference']} — refused, nothing changed"
            )
        history = (row["history"] + f"\noutcome {outcome} {outcome_date}").strip()
        update_entry(
            self.conn,
            "defect_checks",
            ("outcome", "outcome_date", "history"),
            (outcome, outcome_date, history),
            check_id,
        )


@archived_guard("defect_check", "withdraw_defect_check_outcome")
def _withdraw_defect_check_outcome(self: Store, check_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_defect_check(self, check_id)
        if not row:
            raise ValueError("defect check not found — nothing changed")
        reason = _reason(reason)
        if not row["outcome"]:
            raise ValueError(
                f"defect check {row['reference']} has no outcome; there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\noutcome withdrawn (was {row['outcome']} {row['outcome_date']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE defect_checks SET outcome=NULL, outcome_date=NULL, history=? WHERE id=?",
            (history, check_id),
        )
        self.conn.commit()


@archived_guard("defect_check", "set_defect_check_status")
def _set_defect_check_status(self: Store, check_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_defect_check(self, check_id)
        if not row:
            raise ValueError("defect check not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"defect check {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "defect_checks", ("status", "history"), (status, history), check_id)


def defect_check_standing(row: dict[str, Any]) -> str:
    """Named standing of one check row."""
    if row["status"] != "standing":
        return f"check {row['status']}"
    if not row["outcome"]:
        return "awaiting outcome — not recorded yet (GCC 36.1)"
    if row["outcome"] == "defect_found":
        return "defect found and notified (GCC 36.1)"
    return "no defect found (GCC 36.1)"


def _defect_check_totals(self: Store, contract_id: int) -> dict[str, int]:
    totals = {"standing": 0, "defect_found": 0, "no_defect": 0, "awaiting_outcome": 0}
    for row in _list_defect_checks(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if not row["outcome"]:
            totals["awaiting_outcome"] += 1
        elif row["outcome"] == "defect_found":
            totals["defect_found"] += 1
        else:
            totals["no_defect"] += 1
    return totals

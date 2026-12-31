"""Insurance alterations register (SPD GCC 13.3).

Alterations to the terms of an insurance shall not be made
without the approval of the Project Manager (GCC 13.3).

Each entry is one proposed alteration: the policy reference,
the alteration and its date are recorded as typed; nothing is
invented.  Approval state is chosen explicitly, never
defaulted: approved carries the Project Manager's approval
reference and date (not before the alteration date) and is
named may be made; not approved carries the decision
reference and date and is named shall not be made; not yet
carries neither and is named awaiting the Project Manager's
approval, shall not be made yet, against GCC 13.3 -- the
clause states no period for the approval and none is
invented.  Correction of the state and cancel/restore need a
written reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import name_too_long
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

_STATES = ("approved", "not_approved", "not_yet")


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "policy_reference",
    "alteration",
    "alteration_date",
    "approval_state",
    "decision_reference",
    "decision_date",
)


def _approval(fields: dict[str, Any], alteration_date: str) -> tuple[str, str, str]:
    state = str(fields.get("approval_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"approval_state must be chosen explicitly as approved, "
            f"not_approved or not_yet (got {state!r}); approval is "
            "never assumed — refused, nothing stored"
        )
    reference = str(fields.get("decision_reference") or "").strip()
    decision_date = str(fields.get("decision_date") or "").strip()
    if state == "not_yet":
        if reference or decision_date:
            raise ValueError(
                "not yet approved carries no decision_reference or "
                "decision_date; name it approved or not_approved or "
                "clear both — refused, nothing stored"
            )
        return state, "", ""
    if not reference:
        raise ValueError(f"{state} requires decision_reference — refused, nothing stored")
    too_long = name_too_long("decision_reference", reference)
    if too_long:
        raise ValueError(too_long)
    decision_date = _date(fields, "decision_date")
    if decision_date < alteration_date:
        raise ValueError(
            f"decision_date {decision_date} is before the alteration "
            f"date {alteration_date}; the Project Manager's decision "
            "follows the proposed alteration (GCC 13.3) — refused, "
            "nothing stored"
        )
    return state, reference, decision_date


def insurance_alteration_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} policy {row['policy_reference']}: {row['alteration']} ({row['alteration_date']})"
    if row["approval_state"] == "approved":
        return (
            f"{head} — approved by the Project Manager "
            f"({row['decision_reference']}, {row['decision_date']}): "
            "the alteration may be made (GCC 13.3)"
        )
    if row["approval_state"] == "not_approved":
        return (
            f"{head} — not approved by the Project Manager "
            f"({row['decision_reference']}, {row['decision_date']}): "
            "the alteration shall not be made (GCC 13.3)"
        )
    return (
        f"{head} — not yet approved: awaiting the Project Manager's "
        "approval, the alteration shall not be made yet against "
        "GCC 13.3"
    )


def _list_insurance_alterations(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "insurance_alterations", contract_id, "reference")


def _get_insurance_alteration(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "insurance_alterations", entry_id)


@archived_guard("contract", "create_insurance_alteration")
def _create_insurance_alteration(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        policy_reference = _required(fields, "policy_reference")
        alteration = _required(fields, "alteration")
        alteration_date = _date(fields, "alteration_date")
        state, decision_reference, decision_date = _approval(fields, alteration_date)
        refuse_duplicate_reference(_list_insurance_alterations(self, contract_id), reference)
        history = f"policy {policy_reference}; alteration {alteration} {alteration_date}; approval {state}"
        return insert_entry(
            self.conn,
            "insurance_alterations",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                policy_reference,
                alteration,
                alteration_date,
                state,
                decision_reference,
                decision_date,
                history,
            ),
        )


@archived_guard("insurance_alteration", "correct_insurance_alteration")
def _correct_insurance_alteration(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_insurance_alteration(self, entry_id), "insurance alteration")
        state, decision_reference, decision_date = _approval(fields, row["alteration_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected approval (was {row['approval_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "insurance_alterations",
            ("approval_state", "decision_reference", "decision_date", "history"),
            (state, decision_reference, decision_date, history),
            entry_id,
        )


@archived_guard("insurance_alteration", "set_insurance_alteration_status")
def _set_insurance_alteration_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "insurance_alterations",
            _get_insurance_alteration(self, entry_id),
            status,
            reason,
            "insurance alteration",
        )


def _insurance_alteration_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_insurance_alterations(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "approved": sum(1 for r in rows if r["approval_state"] == "approved"),
        "not_approved": sum(1 for r in rows if r["approval_state"] == "not_approved"),
        "not_yet": sum(1 for r in rows if r["approval_state"] == "not_yet"),
    }

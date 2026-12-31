"""Insurance conditions compliance register (SPD GCC 13.4).

Both parties shall comply with any conditions of the insurance
policies (GCC 13.4).

Each entry is one condition of one insurance policy for one
party.  The policy and the condition are recorded as typed and
the party is chosen explicitly, employer or contractor, never
defaulted.  Compliance state is chosen explicitly, never
defaulted: complied carries the checked date and the evidence
as typed; non_compliance carries the date found and the details
as typed and is named against GCC 13.4; not_yet carries neither
date nor evidence and is named awaiting the compliance check
against GCC 13.4, and the clause states no period for the check
and none is invented.  Correction of the compliance state and
cancel/restore need a written reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import reason_too_long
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

_PARTIES = ("employer", "contractor")
_STATES = ("complied", "not_yet", "non_compliance")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "policy",
    "condition_text",
    "party",
    "compliance_state",
    "state_date",
    "evidence",
)


def _compliance(fields: dict[str, Any]) -> tuple[str, str, str]:
    state = str(fields.get("compliance_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"compliance_state must be chosen explicitly as complied, "
            f"not_yet or non_compliance (got {state!r}); compliance is "
            "never assumed — refused, nothing stored"
        )
    state_date = str(fields.get("state_date") or "").strip()
    evidence = str(fields.get("evidence") or "").strip()
    if state == "not_yet":
        if state_date or evidence:
            raise ValueError(
                "not yet checked carries no state_date or evidence; "
                "name it complied or non_compliance or clear both — "
                "refused, nothing stored"
            )
        return state, "", ""
    if not state_date:
        raise ValueError(f"{state} requires state_date — refused, nothing stored")
    try:
        date.fromisoformat(state_date)
    except ValueError:
        raise ValueError(f"state_date {state_date!r} is not a YYYY-MM-DD date — refused, nothing stored") from None
    if not evidence:
        raise ValueError(f"{state} requires evidence as typed — refused, nothing stored")
    too_long = reason_too_long("evidence", evidence)
    if too_long:
        raise ValueError(too_long)
    return state, state_date, evidence


def insurance_conditions_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["compliance_state"] == "complied":
        standing = f"complied, checked {row['state_date']}: {row['evidence']}"
    elif row["compliance_state"] == "non_compliance":
        standing = f"non-compliance found {row['state_date']} against GCC 13.4: {row['evidence']}"
    else:
        standing = "not yet checked against GCC 13.4 — the clause states no period for the check and none is invented"
    return f"{row['reference']} {row['policy']} ({row['party']}): {row['condition_text']} — {standing}"


def _list_insurance_conditions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "insurance_conditions", contract_id, "reference")


def _get_insurance_conditions(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "insurance_conditions", entry_id)


@archived_guard("contract", "create_insurance_conditions")
def _create_insurance_conditions(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        policy = _required(fields, "policy")
        condition_text = _required(fields, "condition_text")
        party = str(fields.get("party") or "").strip()
        if party not in _PARTIES:
            raise ValueError(
                f"party must be chosen explicitly as employer or contractor "
                f"(got {party!r}); the party is never assumed — refused, "
                "nothing stored"
            )
        compliance_state, state_date, evidence = _compliance(fields)
        refuse_duplicate_reference(_list_insurance_conditions(self, contract_id), reference)
        history = f"{policy} ({party}): {condition_text}; compliance {compliance_state}"
        return insert_entry(
            self.conn,
            "insurance_conditions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                policy,
                condition_text,
                party,
                compliance_state,
                state_date,
                evidence,
                history,
            ),
        )


@archived_guard("insurance_conditions", "correct_insurance_conditions")
def _correct_insurance_conditions(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_insurance_conditions(self, entry_id), "insurance condition")
        compliance_state, state_date, evidence = _compliance(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected compliance (was {row['compliance_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "insurance_conditions",
            ("compliance_state", "state_date", "evidence", "history"),
            (compliance_state, state_date, evidence, history),
            entry_id,
        )


@archived_guard("insurance_conditions", "set_insurance_conditions_status")
def _set_insurance_conditions_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "insurance_conditions",
            _get_insurance_conditions(self, entry_id),
            status,
            reason,
            "insurance condition",
        )


def _insurance_conditions_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_insurance_conditions(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "employer": sum(1 for r in rows if r["party"] == "employer"),
        "contractor": sum(1 for r in rows if r["party"] == "contractor"),
        "complied": sum(1 for r in rows if r["compliance_state"] == "complied"),
        "not_yet": sum(1 for r in rows if r["compliance_state"] == "not_yet"),
        "non_compliance": sum(1 for r in rows if r["compliance_state"] == "non_compliance"),
    }

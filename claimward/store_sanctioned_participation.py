"""Sanctioned-party participation checks (Appendix A 2.2(d) fn 1).

For the avoidance of doubt, a sanctioned party's
ineligibility to be awarded a contract includes, without
limitation, (i) applying for pre-qualification, expressing
interest in a consultancy, and bidding, either directly or
as a nominated sub-contractor, nominated consultant,
nominated manufacturer or supplier, or nominated service
provider, in respect of such contract, and (ii) entering
into an addendum or amendment introducing a material
modification to any existing contract (Appendix A 2.2(d)
footnote 1).

Each entry is one participation check: the reference,
checked-on date and party name as typed.  The participation
kind and the outcome are chosen explicitly, never
defaulted.  A barred outcome carries the bar details as
typed and no clearance basis; a cleared outcome carries
the clearance basis as typed, named against Appendix A
2.2(d) footnote 1, and no bar details.  Cross-state fields
are refused.  Correction and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, reason_text, required_field, text_field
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

_PARTICIPATIONS = (
    "prequalification",
    "expression_of_interest",
    "bidding_direct",
    "bidding_nominated_subcontractor",
    "bidding_nominated_consultant",
    "bidding_nominated_manufacturer",
    "bidding_nominated_supplier",
    "bidding_nominated_service_provider",
    "addendum_material_modification",
)
_OUTCOMES = ("barred", "cleared")
_CLAUSE = "Appendix A 2.2(d) footnote 1"


_required = required_field


_optional = partial(text_field, required=False)


_reason = reason_text


_choice = partial(choice_field, style="tuple_slash_note", note=_CLAUSE)


ENTRY_FIELDS = (
    "reference",
    "checked_on",
    "party_name",
    "participation",
    "outcome",
    "bar_details",
    "clearance_basis",
)


def _check(fields: dict[str, Any]) -> tuple[str, str, str, str, str]:
    party_name = _required(fields, "party_name")
    participation = _choice(fields, "participation", _PARTICIPATIONS)
    outcome = _choice(fields, "outcome", _OUTCOMES)
    bar_details = _optional(fields, "bar_details")
    clearance_basis = _optional(fields, "clearance_basis")
    if outcome == "barred" and not bar_details:
        raise ValueError(f"bar_details is required when the party is barred ({_CLAUSE}) — refused, nothing stored")
    if outcome == "barred" and clearance_basis:
        raise ValueError(
            f"clearance_basis must be empty when the party is barred ({_CLAUSE}) — refused, nothing stored"
        )
    if outcome == "cleared" and not clearance_basis:
        raise ValueError(f"clearance_basis is required when the party is cleared ({_CLAUSE}) — refused, nothing stored")
    if outcome == "cleared" and bar_details:
        raise ValueError(f"bar_details must be empty when the party is cleared ({_CLAUSE}) — refused, nothing stored")
    return party_name, participation, outcome, bar_details, clearance_basis


def sanctioned_participation_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    detail = row["bar_details"] if row["outcome"] == "barred" else row["clearance_basis"]
    return (
        f"{row['reference']} {row['checked_on']} — {row['party_name']} "
        f"{row['participation']}: {row['outcome']} — {detail} ({_CLAUSE})"
    )


def _list_sanctioned_participation(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "sanctioned_participation", contract_id, "reference")


def _get_sanctioned_participation(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "sanctioned_participation", entry_id)


@archived_guard("contract", "create_sanctioned_participation")
def _create_sanctioned_participation(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        checked_on = _required(fields, "checked_on")
        party_name, participation, outcome, bar_details, clearance_basis = _check(fields)
        refuse_duplicate_reference(_list_sanctioned_participation(self, contract_id), reference)
        history = f"checked {checked_on}; participation {participation}; outcome {outcome}"
        return insert_entry(
            self.conn,
            "sanctioned_participation",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                checked_on,
                party_name,
                participation,
                outcome,
                bar_details,
                clearance_basis,
                history,
            ),
        )


@archived_guard("sanctioned_participation", "correct_sanctioned_participation")
def _correct_sanctioned_participation(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_sanctioned_participation(self, entry_id), "sanctioned participation")
        party_name, participation, outcome, bar_details, clearance_basis = _check(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected check (was outcome {row['outcome']}): {reason}").strip()
        update_entry(
            self.conn,
            "sanctioned_participation",
            ("party_name", "participation", "outcome", "bar_details", "clearance_basis", "history"),
            (party_name, participation, outcome, bar_details, clearance_basis, history),
            entry_id,
        )


@archived_guard("sanctioned_participation", "set_sanctioned_participation_status")
def _set_sanctioned_participation_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "sanctioned_participation",
            _get_sanctioned_participation(self, entry_id),
            status,
            reason,
            "sanctioned participation",
        )


def _sanctioned_participation_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_sanctioned_participation(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "barred": sum(1 for r in rows if r["outcome"] == "barred"),
        "cleared": sum(1 for r in rows if r["outcome"] == "cleared"),
    }

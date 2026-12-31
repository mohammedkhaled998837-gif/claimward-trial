"""Ethics requirement register (Appendix A 2.1).

The Bank requires Borrowers (including beneficiaries of
Bank financing); bidders (applicants/proposers),
consultants, contractors and suppliers; any
sub-contractors, sub-consultants, service providers or
suppliers; any agents (whether declared or not); and any
of their personnel, to observe the highest standard of
ethics during the procurement process, selection and
contract execution of Bank-financed contracts, and refrain
from Fraud and Corruption (Appendix A 2.1).

Each entry is one party undertaking: the reference, date
and party are recorded as typed and nothing is invented.
Party kind, phase and standing are chosen explicitly,
never defaulted: observed with the statement as typed and
no concern text, or concern with the concern details as
typed and no statement, named against Appendix A 2.1.
Crossed fields are refused.  Correction and cancel/restore
need a written reason and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field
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

_PARTY_KINDS = (
    "borrower",
    "beneficiary",
    "bidder",
    "consultant",
    "contractor",
    "supplier",
    "subcontractor",
    "subconsultant",
    "service_provider",
    "agent_declared",
    "agent_undeclared",
    "personnel",
)
_PHASES = ("procurement", "selection", "contract_execution")
_STANDINGS = ("observed", "concern")


_required = required_field


_text = text_field


ENTRY_FIELDS = (
    "reference",
    "recorded_on",
    "party",
    "party_kind",
    "phase",
    "standing_kind",
    "statement",
    "concern_detail",
)


def _blank(fields: dict[str, Any], name: str, standing: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value:
        raise ValueError(f"{name} must stay blank for a {standing} entry (Appendix A 2.1) — refused, nothing stored")
    return value


def _choice(fields: dict[str, Any], name: str, choices: tuple[str, ...]) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in choices:
        raise ValueError(
            f"{name} must be chosen explicitly as one of "
            f"{', '.join(choices)} (got {value!r}); the highest "
            "standard of ethics and refraining from Fraud and "
            "Corruption (Appendix A 2.1) — refused, nothing stored"
        )
    return value


_reason = reason_text


def _entry(fields: dict[str, Any]) -> tuple[str, str, str, str, str, str]:
    party = _required(fields, "party")
    party_kind = _choice(fields, "party_kind", _PARTY_KINDS)
    phase = _choice(fields, "phase", _PHASES)
    standing = _choice(fields, "standing_kind", _STANDINGS)
    if standing == "observed":
        statement = _text(fields, "statement")
        concern = _blank(fields, "concern_detail", standing)
    else:
        statement = _blank(fields, "statement", standing)
        concern = _text(fields, "concern_detail")
    return party, party_kind, phase, standing, statement, concern


def ethics_requirements_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    detail = row["statement"] if row["standing_kind"] == "observed" else row["concern_detail"]
    return (
        f"{row['reference']} {row['recorded_on']} — {row['party']} "
        f"({row['party_kind']}, {row['phase']}): {row['standing_kind']}: "
        f"{detail} (Appendix A 2.1)"
    )


def _list_ethics_requirements(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "ethics_requirements", contract_id, "reference")


def _get_ethics_requirements(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "ethics_requirements", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_ethics_requirements(self, entry_id), "ethics requirement")


@archived_guard("contract", "create_ethics_requirements")
def _create_ethics_requirements(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        recorded_on = _required(fields, "recorded_on")
        party, party_kind, phase, standing, statement, concern = _entry(fields)
        refuse_duplicate_reference(_list_ethics_requirements(self, contract_id), reference)
        history = f"party_kind {party_kind}; phase {phase}; standing {standing}"
        return insert_entry(
            self.conn,
            "ethics_requirements",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                recorded_on,
                party,
                party_kind,
                phase,
                standing,
                statement,
                concern,
                history,
            ),
        )


@archived_guard("ethics_requirements", "correct_ethics_requirements")
def _correct_ethics_requirements(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        party, party_kind, phase, standing, statement, concern = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected entry (was standing {row['standing_kind']}): {reason}").strip()
        update_entry(
            self.conn,
            "ethics_requirements",
            ("party", "party_kind", "phase", "standing_kind", "statement", "concern_detail", "history"),
            (party, party_kind, phase, standing, statement, concern, history),
            entry_id,
        )


@archived_guard("ethics_requirements", "set_ethics_requirements_status")
def _set_ethics_requirements_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "ethics_requirements",
            _get_ethics_requirements(self, entry_id),
            status,
            reason,
            "ethics requirement",
        )


def _ethics_requirements_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_ethics_requirements(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "observed": sum(1 for r in rows if r["standing_kind"] == "observed"),
        "concern": sum(1 for r in rows if r["standing_kind"] == "concern"),
    }

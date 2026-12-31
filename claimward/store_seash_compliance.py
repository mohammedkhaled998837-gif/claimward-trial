"""SEA/SH action plan compliance register (Appendix B(n)(iii)).

Progress reports give, under compliance, the compliance
status of SEA and SH prevention and response action plan requirements: statement of
compliance or listing of issues and actions taken (or to
be taken) to reach compliance (Appendix B(n)(iii)).

Each entry is one SEA/SH action plan requirement in a reporting
period: the reference, reporting period and requirement
are recorded as typed and nothing is invented.  Status is
chosen explicitly, never defaulted: compliant with the
statement of compliance as typed, or issues with the
listing of issues and the actions taken (or to be taken)
as typed, named against Appendix B(n)(iii).  Fields of the
other status are refused.  Correction of the requirement
and status fields and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import COMPLIANCE_FIELDS, blank_field, compliance_entry, reason_text, required_field, text_field
from .store_register import (
    correct_compliance_entry,
    create_incident_entry,
    get_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
)

if TYPE_CHECKING:
    from .store import Store

_STATUSES = ("compliant", "issues")


_required = required_field


_text = text_field


_blank = partial(blank_field, note="for this compliance status (Appendix B(n)(iii))")


_reason = reason_text
_entry = partial(compliance_entry, clause="Appendix B(n)(iii)")


ENTRY_FIELDS = COMPLIANCE_FIELDS


def seash_compliance_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}"
    if row["compliance_status"] == "compliant":
        return (
            f"{head} — SEA/SH action plan requirement: {row['requirement']}; "
            f"compliant: {row['compliance_statement']} "
            "(Appendix B(n)(iii))"
        )
    return (
        f"{head} — SEA/SH action plan requirement: {row['requirement']}; "
        f"issues: {row['issues']}; actions taken (or to be taken) "
        f"to reach compliance: {row['actions']} "
        "(Appendix B(n)(iii))"
    )


def _list_seash_compliance(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "seash_compliance", contract_id, "reference")


def _get_seash_compliance(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "seash_compliance", entry_id)


@archived_guard("contract", "create_seash_compliance")
def _create_seash_compliance(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        requirement, status, statement, issues, actions = _entry(fields)
        refuse_duplicate_reference(_list_seash_compliance(self, contract_id), reference)
        history = f"period {reporting_period}; compliance_status {status}"
        return create_incident_entry(
            self.conn,
            "seash_compliance",
            ENTRY_FIELDS,
            contract_id,
            reference,
            reporting_period,
            (requirement, status, statement, issues, actions),
            history,
        )


@archived_guard("seash_compliance", "correct_seash_compliance")
def _correct_seash_compliance(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        correct_compliance_entry(
            self.conn,
            "seash_compliance",
            standing_entry(_get_seash_compliance(self, entry_id), "SEA/SH action plan compliance"),
            fields,
            entry_id,
            "Appendix B(n)(iii)",
        )


@archived_guard("seash_compliance", "set_seash_compliance_status")
def _set_seash_compliance_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "seash_compliance",
            _get_seash_compliance(self, entry_id),
            status,
            reason,
            "SEA/SH action plan compliance",
        )


def _seash_compliance_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_seash_compliance(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "compliant": sum(1 for r in rows if r["compliance_status"] == "compliant"),
        "issues": sum(1 for r in rows if r["compliance_status"] == "issues"),
    }

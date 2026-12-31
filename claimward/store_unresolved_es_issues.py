"""Unresolved ES issues register (Appendix B(n)(v)).

Progress reports give, under compliance, other unresolved
issues from previous reporting periods related to
environmental and social: continued violations, continued
failure of equipment, continued lack of vehicle covers,
spills not dealt with, continued compensation or blasting
issues, etc., cross-referencing other sections as needed
(Appendix B(n)(v)).

Each entry is one unresolved issue carried from a previous
reporting period: the reference, reporting period, issue
and cross-reference are recorded as typed and nothing is
invented.  Kind is chosen explicitly, never defaulted: a
named kind from the clause, or other with the detail as
typed, named against Appendix B(n)(v).  Detail typed on a
named kind is refused.  Correction and cancel/restore need
a written reason and history is preserved.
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

_KINDS = (
    "continued_violation",
    "equipment_failure",
    "vehicle_covers",
    "spill_not_dealt",
    "compensation",
    "blasting",
    "other",
)


_required = required_field


_text = text_field


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "issue",
    "cross_reference",
    "issue_kind",
    "other_detail",
)


def _blank(fields: dict[str, Any], name: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value:
        raise ValueError(f"{name} must stay blank for a named issue kind (Appendix B(n)(v)) — refused, nothing stored")
    return value


_reason = reason_text


def _entry(fields: dict[str, Any]) -> tuple[str, str, str, str]:
    issue = _required(fields, "issue")
    cross_reference = _required(fields, "cross_reference")
    kind = str(fields.get("issue_kind") or "").strip()
    if kind not in _KINDS:
        raise ValueError(
            f"issue_kind must be chosen explicitly as one of "
            f"{', '.join(_KINDS)} (got {kind!r}); other unresolved "
            "issues from previous reporting periods "
            "(Appendix B(n)(v)) — refused, nothing stored"
        )
    if kind == "other":
        detail = _text(fields, "other_detail")
    else:
        detail = _blank(fields, "other_detail")
    return issue, cross_reference, kind, detail


def unresolved_es_issues_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}"
    detail = f": {row['other_detail']}" if row["issue_kind"] == "other" else ""
    return (
        f"{head} — unresolved issue: {row['issue']}; "
        f"kind {row['issue_kind']}{detail}; "
        f"cross-reference: {row['cross_reference']} "
        "(Appendix B(n)(v))"
    )


def _list_unresolved_es_issues(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "unresolved_es_issues", contract_id, "reference")


def _get_unresolved_es_issues(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "unresolved_es_issues", entry_id)


@archived_guard("contract", "create_unresolved_es_issues")
def _create_unresolved_es_issues(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        issue, cross_reference, kind, detail = _entry(fields)
        refuse_duplicate_reference(_list_unresolved_es_issues(self, contract_id), reference)
        history = f"period {reporting_period}; issue_kind {kind}"
        return insert_entry(
            self.conn,
            "unresolved_es_issues",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                issue,
                cross_reference,
                kind,
                detail,
                history,
            ),
        )


@archived_guard("unresolved_es_issues", "correct_unresolved_es_issues")
def _correct_unresolved_es_issues(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_unresolved_es_issues(self, entry_id), "unresolved ES issue")
        issue, cross_reference, kind, detail = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected issue (was issue_kind {row['issue_kind']}): {reason}").strip()
        update_entry(
            self.conn,
            "unresolved_es_issues",
            ("issue", "cross_reference", "issue_kind", "other_detail", "history"),
            (issue, cross_reference, kind, detail, history),
            entry_id,
        )


@archived_guard("unresolved_es_issues", "set_unresolved_es_issues_status")
def _set_unresolved_es_issues_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "unresolved_es_issues",
            _get_unresolved_es_issues(self, entry_id),
            status,
            reason,
            "unresolved ES issue",
        )


def _unresolved_es_issues_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_unresolved_es_issues(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "named_kind": sum(1 for r in rows if r["issue_kind"] != "other"),
        "other": sum(1 for r in rows if r["issue_kind"] == "other"),
    }

"""Consent/permit compliance register (Appendix B(n)(i)).

Progress reports give the compliance status for conditions
of all relevant consents/permits for the Work, including
quarries etc.: statement of compliance or listing of
issues and actions taken (or to be taken) to reach
compliance (Appendix B(n)(i)).

Each entry is one relevant consent/permit in a reporting
period: reference, reporting period, consent/permit and
scope are recorded as typed.  Compliance state is
explicit, never defaulted: compliant carries the statement
of compliance as typed; issues carries the listing of
issues and actions taken or to be taken to reach
compliance as typed and is named issues against
Appendix B(n)(i).  Correction and cancel/restore need a
written reason and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field
from .store_register import (
    get_entry,
    insert_metric_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_STATES = ("compliant", "issues")


_required = required_field


_long = text_field


_reason = reason_text


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    consent_permit = _required(fields, "consent_permit")
    scope = _required(fields, "scope")
    state = str(fields.get("compliance_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"compliance_state must be chosen explicitly as compliant or "
            f"issues (got {state!r}); it is never assumed — refused, "
            "nothing stored"
        )
    statement = str(fields.get("compliance_statement") or "").strip()
    issues_actions = str(fields.get("issues_actions") or "").strip()
    if state == "compliant":
        if issues_actions:
            raise ValueError(
                "compliance_state compliant carries no issues_actions text; "
                "name it issues, or clear the text — refused, nothing stored"
            )
        statement = _long(fields, "compliance_statement")
    else:
        if statement:
            raise ValueError(
                "compliance_state issues carries no compliance_statement "
                "text; name it compliant, or clear the text — refused, "
                "nothing stored"
            )
        issues_actions = _long(fields, "issues_actions")
    return {
        "consent_permit": consent_permit,
        "scope": scope,
        "compliance_state": state,
        "compliance_statement": statement,
        "issues_actions": issues_actions,
    }


def consent_permit_compliance_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}: {row['consent_permit']} for {row['scope']}"
    if row["compliance_state"] == "compliant":
        return f"{head} — compliant: {row['compliance_statement']} (Appendix B(n)(i))"
    return f"{head} — issues against Appendix B(n)(i): {row['issues_actions']}"


def _list_consent_permit_compliance(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "consent_permit_compliance", contract_id, "reference")


def _get_consent_permit_compliance(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "consent_permit_compliance", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_consent_permit_compliance(self, entry_id), "consent/permit compliance")


_COLUMNS = (
    "consent_permit",
    "scope",
    "compliance_state",
    "compliance_statement",
    "issues_actions",
)


@archived_guard("contract", "create_consent_permit_compliance")
def _create_consent_permit_compliance(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_consent_permit_compliance(self, contract_id), reference)
        history = (
            f"period {reporting_period}; consent/permit "
            f"{metric['consent_permit']}; compliance {metric['compliance_state']}"
        )
        return insert_metric_entry(
            self.conn, "consent_permit_compliance", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


@archived_guard("consent_permit_compliance", "correct_consent_permit_compliance")
def _correct_consent_permit_compliance(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected consent/permit {row['consent_permit']}"
            f"->{metric['consent_permit']}, compliance "
            f"(was {row['compliance_state']})->{metric['compliance_state']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "consent_permit_compliance", _COLUMNS, metric, history, entry_id)


@archived_guard("consent_permit_compliance", "set_consent_permit_compliance_status")
def _set_consent_permit_compliance_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "consent_permit_compliance",
            _get_consent_permit_compliance(self, entry_id),
            status,
            reason,
            "consent/permit compliance",
        )


def _consent_permit_compliance_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_consent_permit_compliance(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "compliant": sum(1 for r in rows if r["compliance_state"] == "compliant"),
        "issues": sum(1 for r in rows if r["compliance_state"] == "issues"),
    }

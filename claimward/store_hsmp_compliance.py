"""Health and Safety Management Plan compliance register
(SPD Appendix B(n)(iv)).

Progress reports include compliance: compliance status of
Health and Safety Management Plan: statement of compliance
or listing of issues and actions taken (or to be taken) to
reach compliance (Appendix B(n)(iv)).

Each entry is one plan requirement in a reporting period:
the reference, reporting period and requirement are recorded
as typed.  Compliance state is explicit, never defaulted:
compliant carries the statement of compliance as typed and
no issues text; issues carries the listing of issues and
actions taken (or to be taken) as typed, no statement, and
is named issues against Appendix B(n)(iv).  Correction and
cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, reason_text, required_field, text_field
from .store_register import (
    insert_metric_entry,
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


_choice = partial(choice_field, style="tuple_or_assumed")


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    requirement = _long(fields, "requirement")
    compliance_state = _choice(fields, "compliance_state", _STATES)
    statement = str(fields.get("statement") or "").strip()
    issues_actions = str(fields.get("issues_actions") or "").strip()
    if compliance_state == "compliant":
        statement = _long(fields, "statement")
        if issues_actions:
            raise ValueError(
                "compliance_state compliant carries no issues_actions "
                "text; name it issues, or clear the text — refused, "
                "nothing stored"
            )
    else:
        issues_actions = _long(fields, "issues_actions")
        if statement:
            raise ValueError(
                "compliance_state issues carries no statement text; "
                "name it compliant, or clear the text — refused, "
                "nothing stored"
            )
    return {
        "requirement": requirement,
        "compliance_state": compliance_state,
        "statement": statement,
        "issues_actions": issues_actions,
    }


def hsmp_compliance_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']}: Health and "
        f"Safety Management Plan requirement {row['requirement']}"
    )
    if row["compliance_state"] == "compliant":
        return f"{head} — compliant: {row['statement']} (Appendix B(n)(iv))"
    return f"{head} — issues against Appendix B(n)(iv): {row['issues_actions']}"


def _list_hsmp_compliance(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM hsmp_compliance WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_hsmp_compliance(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM hsmp_compliance WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_hsmp_compliance(self, entry_id), "HSMP compliance")


_COLUMNS = (
    "requirement",
    "compliance_state",
    "statement",
    "issues_actions",
)


def _create_hsmp_compliance(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_hsmp_compliance(self, contract_id), reference)
        history = (
            f"period {reporting_period}; requirement {metric['requirement']}; compliance {metric['compliance_state']}"
        )
        return insert_metric_entry(
            self.conn, "hsmp_compliance", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


def _correct_hsmp_compliance(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected requirement {row['requirement']}->{metric['requirement']}, "
            f"compliance (was {row['compliance_state']})"
            f"->{metric['compliance_state']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "hsmp_compliance", _COLUMNS, metric, history, entry_id)


def _set_hsmp_compliance_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "hsmp_compliance", _get_hsmp_compliance(self, entry_id), status, reason, "HSMP compliance"
        )


def _hsmp_compliance_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_hsmp_compliance(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "compliant": sum(1 for r in rows if r["compliance_state"] == "compliant"),
        "issues": sum(1 for r in rows if r["compliance_state"] == "issues"),
    }

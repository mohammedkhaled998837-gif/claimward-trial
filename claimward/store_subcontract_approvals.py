"""Subcontracting & assignment approval register (SPD GCC 7.1-7.2).

The Contractor may subcontract with the approval of the
Project Manager but may not assign the Contract without the
approval of the Employer in writing; subcontracting does not
alter the Contractor's obligations.  Submission for PM
approval of adding any Subcontractor not named in the
Contract shall also include the Subcontractor's SEA/SH
Performance Declaration (Appendix C).  The register records
each submission exactly as made — kind (subcontract or
assignment) and whether the party is named in the Contract
chosen explicitly, never defaulted — the declaration where
GCC 7.2 requires one, and the approver's written decision.
Approving a not-named Subcontractor whose declaration has
not been submitted is refused by name; rejecting one is a
recorded fact and needs no declaration.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = ("subcontract", "assignment")
DECISIONS = ("approve", "reject")
APPROVERS = {"subcontract": "Project Manager", "assignment": "Employer"}


_required = required_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "party_name",
    "work_scope",
    "named_in_contract",
    "submitted_date",
)


def _list_subcontract_approvals(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "subcontract_approvals", contract_id, "submitted_date")


def _get_subcontract_approval(self: Store, approval_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "subcontract_approvals", approval_id)


@archived_guard("contract", "create_subcontract_approval")
def _create_subcontract_approval(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = str(fields.get("kind") or "").strip()
        if kind not in KINDS:
            raise ValueError(
                "kind must be chosen explicitly as subcontract (PM approval, "
                "GCC 7.1) or assignment (Employer approval in writing, "
                f"GCC 7.1) (got {kind!r}) — refused, nothing stored"
            )
        party_name = _required(fields, "party_name")
        work_scope = _required(fields, "work_scope")
        named = str(fields.get("named_in_contract") or "").strip()
        if named not in ("yes", "no"):
            raise ValueError(
                f"named_in_contract must be chosen explicitly as yes or no (got {named!r}) — refused, nothing stored"
            )
        submitted_date = _date(fields, "submitted_date")
        for row in _list_subcontract_approvals(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"submission {reference} is the same submission as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "subcontract_approvals",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                party_name,
                work_scope,
                1 if named == "yes" else 0,
                submitted_date,
                f"{kind} submission {reference} ({party_name}) on {submitted_date}, named in Contract: {named}",
            ),
        )


@archived_guard("subcontract_approval", "record_subcontract_declaration")
def _record_subcontract_declaration(self: Store, approval_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_subcontract_approval(self, approval_id)
        if not row:
            raise ValueError("submission not found — nothing changed")
        if row["kind"] != "subcontract":
            raise ValueError(
                f"submission {row['reference']} is an assignment; the SEA/SH "
                "Performance Declaration (GCC 7.2) belongs to adding a "
                "Subcontractor, not to an assignment — refused, nothing changed"
            )
        if row["status"] != "standing":
            raise ValueError(
                f"submission {row['reference']} is {row['status']}; a declaration "
                "cannot be recorded on it — nothing changed"
            )
        if row["declaration_date"]:
            raise ValueError(
                f"submission {row['reference']} already has a declaration "
                f"recorded {row['declaration_date']} ({row['declaration_reference']}); "
                "withdraw it with a reason before recording another — nothing changed"
            )
        declaration_date = _date(fields, "declaration_date")
        if declaration_date < row["submitted_date"]:
            raise ValueError(
                f"declaration_date {declaration_date} is before the submission "
                f"date {row['submitted_date']} of {row['reference']} — refused, "
                "nothing changed"
            )
        declaration_reference = _required(fields, "declaration_reference")
        history = (
            row["history"] + f"\nSEA/SH declaration {declaration_reference} submitted {declaration_date} (GCC 7.2)"
        ).strip()
        update_entry(
            self.conn,
            "subcontract_approvals",
            ("declaration_date", "declaration_reference", "history"),
            (declaration_date, declaration_reference, history),
            approval_id,
        )


@archived_guard("subcontract_approval", "withdraw_subcontract_declaration")
def _withdraw_subcontract_declaration(self: Store, approval_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_subcontract_approval(self, approval_id)
        if not row:
            raise ValueError("submission not found — nothing changed")
        reason = _reason(reason)
        if not row["declaration_date"]:
            raise ValueError(
                f"submission {row['reference']} has no declaration recorded; "
                "there is nothing to withdraw — nothing changed"
            )
        if row["decision"] == "approve":
            raise ValueError(
                f"submission {row['reference']} stands approved on declaration "
                f"{row['declaration_reference']}; withdraw the approval first — "
                "nothing changed"
            )
        history = (
            row["history"] + f"\ndeclaration withdrawn (was {row['declaration_reference']} "
            f"{row['declaration_date']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE subcontract_approvals SET declaration_date=NULL, declaration_reference='', history=? WHERE id=?",
            (history, approval_id),
        )
        self.conn.commit()


@archived_guard("subcontract_approval", "record_subcontract_decision")
def _record_subcontract_decision(self: Store, approval_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_subcontract_approval(self, approval_id)
        if not row:
            raise ValueError("submission not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"submission {row['reference']} is {row['status']}; a decision "
                "cannot be recorded on it — nothing changed"
            )
        if row["decision"]:
            raise ValueError(
                f"submission {row['reference']} was already decided "
                f"({row['decision']} {row['decision_date']}, "
                f"{row['decision_reference']}); withdraw that decision with a "
                "reason before recording another — nothing changed"
            )
        decision = str(fields.get("decision") or "").strip()
        if decision not in DECISIONS:
            raise ValueError(
                f"decision must be chosen explicitly as approve or reject (got {decision!r}) — refused, nothing changed"
            )
        decision_date = _date(fields, "decision_date")
        if decision_date < row["submitted_date"]:
            raise ValueError(
                f"decision_date {decision_date} is before the submission date "
                f"{row['submitted_date']} of {row['reference']} — refused, nothing changed"
            )
        decision_reference = _required(fields, "decision_reference")
        if (
            decision == "approve"
            and row["kind"] == "subcontract"
            and not row["named_in_contract"]
            and not row["declaration_date"]
        ):
            raise ValueError(
                f"subcontractor {row['party_name']} ({row['reference']}) is not "
                "named in the Contract and no SEA/SH Performance Declaration "
                "is recorded; GCC 7.2 requires the declaration with the "
                "submission for approval — approval refused, nothing changed"
            )
        approver = APPROVERS[row["kind"]]
        history = (row["history"] + f"\n{approver} decision: {decision} {decision_date} ({decision_reference})").strip()
        update_entry(
            self.conn,
            "subcontract_approvals",
            ("decision", "decision_date", "decision_reference", "history"),
            (decision, decision_date, decision_reference, history),
            approval_id,
        )


@archived_guard("subcontract_approval", "withdraw_subcontract_decision")
def _withdraw_subcontract_decision(self: Store, approval_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_subcontract_approval(self, approval_id)
        if not row:
            raise ValueError("submission not found — nothing changed")
        reason = _reason(reason)
        if not row["decision"]:
            raise ValueError(
                f"submission {row['reference']} has no decision recorded; "
                "there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\ndecision withdrawn (was {row['decision']} "
            f"{row['decision_date']} {row['decision_reference']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE subcontract_approvals SET decision=NULL, decision_date=NULL, decision_reference='', history=? WHERE id=?",
            (history, approval_id),
        )
        self.conn.commit()


@archived_guard("subcontract_approval", "set_subcontract_approval_status")
def _set_subcontract_approval_status(self: Store, approval_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_subcontract_approval(self, approval_id)
        if not row:
            raise ValueError("submission not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"submission {row['reference']} is {row['status']}; it cannot "
                f"move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "subcontract_approvals", ("status", "history"), (status, history), approval_id)


def subcontract_approval_standing(row: dict[str, Any]) -> str:
    """Named standing of one submission row."""
    if row["status"] != "standing":
        return f"submission {row['status']}"
    approver = APPROVERS[row["kind"]]
    if row["decision"] == "approve":
        if row["kind"] == "subcontract":
            return (
                "approved by the Project Manager (GCC 7.1) — subcontracting does not alter the Contractor's obligations"
            )
        return "assignment approved by the Employer in writing (GCC 7.1)"
    if row["decision"] == "reject":
        return f"rejected by the {approver} (GCC 7.1)"
    if row["kind"] == "subcontract" and not row["named_in_contract"] and not row["declaration_date"]:
        return "awaiting decision — not named in the Contract and no SEA/SH declaration recorded yet (GCC 7.2)"
    return f"awaiting {approver} decision (GCC 7.1)"


def _subcontract_approval_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "subcontracts": 0,
        "assignments": 0,
        "approved": 0,
        "rejected": 0,
        "awaiting_decision": 0,
        "unnamed_without_declaration": 0,
    }
    for row in _list_subcontract_approvals(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        totals["subcontracts" if row["kind"] == "subcontract" else "assignments"] += 1
        if row["decision"] == "approve":
            totals["approved"] += 1
        elif row["decision"] == "reject":
            totals["rejected"] += 1
        else:
            totals["awaiting_decision"] += 1
        if row["kind"] == "subcontract" and not row["named_in_contract"] and not row["declaration_date"]:
            totals["unnamed_without_declaration"] += 1
    return totals

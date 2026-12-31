"""Bank inspection/audit register (Appendix A 2.2(e)).

Appendix A to the General Conditions (Fraud and
Corruption) 2.2(e) requires a clause in Bank-financed
contracts requiring bidders, contractors, subcontractors,
agents and their personnel to permit the Bank to inspect
all accounts, records and other documents relating to the
procurement process, selection and/or contract execution,
and have them audited by auditors appointed by the Bank.

Each entry is one Bank inspection/audit request: the
reference, requested-on date, auditor and subject party
are recorded as typed and nothing is invented.  Material
kind (accounts / records / other documents) and relation
(procurement / selection / contract execution) are chosen
explicitly, never defaulted.  Access is explicit:
permitted with the access details as typed, or refused
with the refusal reason as typed, named against
Appendix A 2.2(e).  Fields of the other access state are
refused.  Correction and cancel/restore need a written
reason and history is preserved.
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
)

if TYPE_CHECKING:
    from .store import Store

_MATERIAL_KINDS = ("accounts", "records", "other_documents")
_RELATIONS = ("procurement", "selection", "contract_execution")
_ACCESS = ("permitted", "refused")


_required = required_field


_text = text_field


ENTRY_FIELDS = (
    "reference",
    "requested_on",
    "auditor",
    "subject_party",
    "material_kind",
    "relation",
    "access_status",
    "access_details",
    "refusal_reason",
)


def _blank(fields: dict[str, Any], name: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value:
        raise ValueError(f"{name} must stay blank for this access state (Appendix A 2.2(e)) — refused, nothing stored")
    return value


def _choice(fields: dict[str, Any], name: str, allowed: tuple[str, ...], what: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in allowed:
        raise ValueError(
            f"{name} must be chosen explicitly as {' or '.join(allowed)} "
            f"(got {value!r}); {what} (Appendix A 2.2(e)) — refused, nothing stored"
        )
    return value


_reason = reason_text


def _entry(fields: dict[str, Any]) -> tuple[str, str, str, str, str, str, str, str]:
    requested_on = _required(fields, "requested_on")
    auditor = _required(fields, "auditor")
    subject = _required(fields, "subject_party")
    kind = _choice(fields, "material_kind", _MATERIAL_KINDS, "accounts, records or other documents")
    relation = _choice(
        fields,
        "relation",
        _RELATIONS,
        "relating to procurement, selection or contract execution",
    )
    access = _choice(fields, "access_status", _ACCESS, "inspection/audit access")
    if access == "permitted":
        details = _text(fields, "access_details")
        refusal = _blank(fields, "refusal_reason")
    else:
        details = _blank(fields, "access_details")
        refusal = _text(fields, "refusal_reason")
    return requested_on, auditor, subject, kind, relation, access, details, refusal


def bank_audit_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['requested_on']}"
    base = (
        f"{head} — Bank inspection/audit of {row['material_kind']} "
        f"relating to {row['relation']}, auditor {row['auditor']}, "
        f"subject {row['subject_party']}"
    )
    if row["access_status"] == "permitted":
        return f"{base}; permitted: {row['access_details']} (Appendix A 2.2(e))"
    return f"{base}; refused: {row['refusal_reason']} (Appendix A 2.2(e))"


def _list_bank_audits(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "bank_audits", contract_id, "reference")


def _get_bank_audit(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "bank_audits", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_bank_audit(self, entry_id), "Bank inspection/audit")


@archived_guard("contract", "create_bank_audit")
def _create_bank_audit(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        requested_on, auditor, subject, kind, relation, access, details, refusal = _entry(fields)
        refuse_duplicate_reference(_list_bank_audits(self, contract_id), reference)
        history = f"requested_on {requested_on}; access_status {access}"
        return insert_entry(
            self.conn,
            "bank_audits",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                requested_on,
                auditor,
                subject,
                kind,
                relation,
                access,
                details,
                refusal,
                history,
            ),
        )


@archived_guard("bank_audit", "correct_bank_audit")
def _correct_bank_audit(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        requested_on, auditor, subject, kind, relation, access, details, refusal = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected access (was access_status {row['access_status']}): {reason}").strip()
        self.conn.execute(
            "UPDATE bank_audits SET requested_on=?, auditor=?, "
            "subject_party=?, material_kind=?, relation=?, "
            "access_status=?, access_details=?, refusal_reason=?, "
            "history=? WHERE id=?",
            (
                requested_on,
                auditor,
                subject,
                kind,
                relation,
                access,
                details,
                refusal,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


@archived_guard("bank_audit", "set_bank_audit_status")
def _set_bank_audit_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "bank_audits", _get_bank_audit(self, entry_id), status, reason, "Bank inspection/audit"
        )


def _bank_audit_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_bank_audits(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "permitted": sum(1 for r in rows if r["access_status"] == "permitted"),
        "refused": sum(1 for r in rows if r["access_status"] == "refused"),
    }

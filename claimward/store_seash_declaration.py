"""SEA/SH Performance Declaration form register (Appendix C).

The Appendix C table is filled in by each subcontractor
proposed by the Contractor that was not named in the
Contract: subcontractor name, date, contract reference and
page, then one declaration: (a) not subject to
disqualification by the Bank for non-compliance with
SEA/SH obligations; (b) subject to disqualification;
(c) had been subject to disqualification and an arbitral
award on the case has been made in their favour, with
evidence of the award attached; (d) had been subject to
disqualification for two years and has subsequently
demonstrated adequate capacity and commitment; or
(e) had been subject to disqualification for two years and
has attached specific evidence of adequate capacity and
commitment.  For (d) and (e) the form asks the period of
disqualification, employer name, project name, contract
description, brief summary of the evidence and contact
information.  The person duly authorized to sign, their
title, the date signed and the Contractor countersignature
close the form (Appendix C).

Each entry is one declaration form as typed.  The kind is
explicit, never defaulted; fields belonging to another
kind are refused by name against Appendix C.  Correction
and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, text_field
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry, update_metric_entry

if TYPE_CHECKING:
    from .store import Store

_KINDS = (
    "not_disqualified",
    "disqualified",
    "disqualified_award_favour",
    "disqualified_capacity_demonstrated",
    "disqualified_evidence_attached",
)
_EVIDENCE_KINDS = ("disqualified_capacity_demonstrated", "disqualified_evidence_attached")
_EVIDENCE_FIELDS = (
    "disqualification_from",
    "disqualification_to",
    "employer_name",
    "project_name",
    "contract_description",
    "evidence_summary",
    "contact_information",
)


_required = required_field


_long = text_field


_reason = reason_text


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    kind = str(fields.get("declaration_kind") or "").strip()
    if kind not in _KINDS:
        raise ValueError(
            "declaration_kind must be chosen explicitly as one of "
            + ", ".join(_KINDS)
            + f" (got {kind!r}); it is never assumed — refused, nothing stored"
        )
    award = str(fields.get("award_evidence") or "").strip()
    if kind == "disqualified_award_favour":
        award = _long(fields, "award_evidence")
    elif award:
        raise ValueError(
            f"declaration_kind {kind} carries no award_evidence text; "
            "name it disqualified_award_favour, or clear the text — "
            "refused, nothing stored"
        )
    evidence: dict[str, str] = {}
    for name in _EVIDENCE_FIELDS:
        value = str(fields.get(name) or "").strip()
        if kind in _EVIDENCE_KINDS:
            evidence[name] = (
                _long(fields, name) if name.endswith(("description", "summary")) else _required(fields, name)
            )
        elif value:
            raise ValueError(
                f"declaration_kind {kind} carries no {name} text; the "
                "disqualification-period evidence belongs to Appendix C "
                "(d)/(e) only — refused, nothing stored"
            )
        else:
            evidence[name] = ""
    countersignature = str(fields.get("countersignature") or "").strip()
    if countersignature not in ("signed", "not_signed"):
        raise ValueError(
            "countersignature must be chosen explicitly as signed or "
            f"not_signed (got {countersignature!r}); it is never assumed "
            "— refused, nothing stored"
        )
    countersigner = str(fields.get("countersigner_name") or "").strip()
    if countersignature == "signed":
        countersigner = _required(fields, "countersigner_name")
    elif countersigner:
        raise ValueError(
            "countersignature not_signed carries no countersigner_name; "
            "name it signed, or clear the name — refused, nothing stored"
        )
    return {
        "subcontractor_name": _required(fields, "subcontractor_name"),
        "declaration_date": _required(fields, "declaration_date"),
        "contract_reference": _required(fields, "contract_reference"),
        "page_number": _required(fields, "page_number"),
        "declaration_kind": kind,
        "award_evidence": award,
        **evidence,
        "signer_name": _required(fields, "signer_name"),
        "signer_title": _required(fields, "signer_title"),
        "date_signed": _required(fields, "date_signed"),
        "countersignature": countersignature,
        "countersigner_name": countersigner,
    }


def seash_declaration_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['subcontractor_name']} {row['declaration_date']}"
    if row["declaration_kind"] == "not_disqualified":
        return f"{head} — not disqualified (Appendix C (a))"
    return (
        f"{head} — disqualified against Appendix C: "
        f"{row['declaration_kind']} countersignature {row['countersignature']}"
    )


def _list_seash_declarations(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM seash_declarations WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_seash_declaration(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM seash_declarations WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_seash_declaration(self, entry_id), "SEA/SH declaration")


_COLUMNS = (
    "subcontractor_name",
    "declaration_date",
    "contract_reference",
    "page_number",
    "declaration_kind",
    "award_evidence",
    *_EVIDENCE_FIELDS,
    "signer_name",
    "signer_title",
    "date_signed",
    "countersignature",
    "countersigner_name",
)


def _create_seash_declaration(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_seash_declarations(self, contract_id), reference)
        history = f"subcontractor {metric['subcontractor_name']}; declaration {metric['declaration_kind']}"
        cur = self.conn.execute(
            "INSERT INTO seash_declarations (contract_id, reference, "
            + ", ".join(_COLUMNS)
            + ", history) VALUES (?, ?, "
            + ", ".join("?" for _ in _COLUMNS)
            + ", ?)",
            (contract_id, reference, *(metric[c] for c in _COLUMNS), history),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_seash_declaration(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected subcontractor {row['subcontractor_name']}"
            f"->{metric['subcontractor_name']}, declaration "
            f"(was {row['declaration_kind']})->{metric['declaration_kind']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "seash_declarations", _COLUMNS, metric, history, entry_id)


def _set_seash_declaration_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "seash_declarations",
            _get_seash_declaration(self, entry_id),
            status,
            reason,
            "SEA/SH declaration",
        )


def _seash_declaration_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_seash_declarations(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "not_disqualified": sum(1 for r in rows if r["declaration_kind"] == "not_disqualified"),
        "disqualified_family": sum(1 for r in rows if r["declaration_kind"] != "not_disqualified"),
    }

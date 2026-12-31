"""As-built drawings & O&M manuals register (SPD GCC 60.1-60.2).

If required, the Contractor supplies "as built" Drawings and/or
operating and maintenance manuals by the PCC dates (GCC 60.1); if not
supplied by those dates or not approved by the Project Manager, the
PM withholds the PCC amount from payments due (GCC 60.2).  Each
required document is recorded exactly as the PCC states it: kind
chosen explicitly, due date, withholding amount written explicitly
(write 0 if the PCC states none) and its currency named.  Supply and
approval are recorded facts; lateness is judged only at an as-of date
the engineer chooses.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, withholding_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "as_built": "as-built drawings",
    "manuals": "operating and maintenance manuals",
    "other": "other",
}


_required = partial(required_field, label_in_message=True)


ENTRY_FIELDS = (
    "reference",
    "kind",
    "kind_other",
    "due_date",
    "withholding_amount",
    "currency",
)


def _date(raw: str, label: str) -> str:
    try:
        return parse_date(raw, label)
    except ValueError as exc:
        raise ValueError(f"{exc} — refused, nothing stored") from exc


_reason = reason_text


def _list_handover_documents(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM handover_documents WHERE contract_id=? ORDER BY due_date, id",
            (contract_id,),
        )
    ]


def _get_handover_document(self: Store, document_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM handover_documents WHERE id=?", (document_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_handover_document")
def _create_handover_document(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference", "reference")
        kind = str(fields.get("kind") or "").strip()
        if kind not in KINDS:
            raise ValueError(
                "kind is required: choose as-built drawings, operating and "
                "maintenance manuals, or other named kind explicitly — "
                "refused, nothing stored"
            )
        kind_other = str(fields.get("kind_other") or "").strip()
        if kind == "other" and not kind_other:
            raise ValueError("kind_other is required when kind is other: name the kind — refused, nothing stored")
        if kind_other:
            too_long = name_too_long("kind_other", kind_other)
            if too_long:
                raise ValueError(too_long)
        raw_due = str(fields.get("due_date") or "").strip()
        if not raw_due:
            raise ValueError("due_date is required: the PCC date — refused, nothing stored")
        due_date = _date(raw_due, "due_date")
        amount, currency = withholding_field(fields)
        for row in _list_handover_documents(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"handover document {reference} is the same document as "
                    f"recorded {row['reference']} (case/space/invisible "
                    "variants are one document) — same reference twice "
                    "refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "handover_documents",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                kind_other,
                due_date,
                str(amount),
                currency,
                f"recorded {reference} due {due_date}, PCC withholding {amount} {currency}",
            ),
        )


def _update(self: Store, row: dict[str, Any], assignments: str, values: tuple[Any, ...], note: str) -> None:
    history = (row["history"] + f"\n{note}").strip()
    self.conn.execute(
        f"UPDATE handover_documents SET {assignments}, history=? WHERE id=?",
        (*values, history, row["id"]),
    )
    self.conn.commit()


def _standing(self: Store, document_id: int) -> dict[str, Any]:
    row = _get_handover_document(self, document_id)
    if not row:
        raise ValueError("handover document not found — nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"handover document {row['reference']} is {row['status']} — nothing changed")
    return row


@archived_guard("handover", "supply_handover_document")
def _supply_handover_document(self: Store, document_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing(self, document_id)
        if row["approved_date"]:
            raise ValueError(
                f"{row['reference']} is already approved; withdraw the approval "
                "with a reason before correcting supply — nothing changed"
            )
        raw = str(fields.get("supplied_date") or "").strip()
        if not raw:
            raise ValueError("supplied_date is required — refused, nothing stored")
        supplied = _date(raw, "supplied_date")
        note = f"supplied {supplied}"
        if row["supplied_date"]:
            note += f" (corrected from {row['supplied_date']}: {_reason(fields.get('reason'))})"
        _update(self, row, "supplied_date=?", (supplied,), note)


@archived_guard("handover", "approve_handover_document")
def _approve_handover_document(self: Store, document_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing(self, document_id)
        if not row["supplied_date"]:
            raise ValueError(
                f"{row['reference']} has not been supplied yet; approval before supply refused, nothing stored"
            )
        raw = str(fields.get("approved_date") or "").strip()
        if not raw:
            raise ValueError("approved_date is required — refused, nothing stored")
        approved = _date(raw, "approved_date")
        if approved < row["supplied_date"]:
            raise ValueError(
                f"approved_date {approved} is before supplied_date {row['supplied_date']} — refused, nothing stored"
            )
        note = f"PM approved {approved}"
        if row["approved_date"]:
            note += f" (corrected from {row['approved_date']}: {_reason(fields.get('reason'))})"
        _update(self, row, "approved_date=?", (approved,), note)


@archived_guard("handover", "withdraw_handover_approval")
def _withdraw_handover_approval(self: Store, document_id: int, reason: str) -> None:
    with self.immediate():
        row = _standing(self, document_id)
        if not row["approved_date"]:
            raise ValueError(f"{row['reference']} has no approval to withdraw — nothing changed")
        _update(
            self,
            row,
            "approved_date=NULL",
            (),
            f"approval withdrawn (was {row['approved_date']}): {_reason(reason)}",
        )


@archived_guard("handover", "withdraw_handover_supply")
def _withdraw_handover_supply(self: Store, document_id: int, reason: str) -> None:
    with self.immediate():
        row = _standing(self, document_id)
        if not row["supplied_date"]:
            raise ValueError(f"{row['reference']} has no supply to withdraw — nothing changed")
        _update(
            self,
            row,
            "supplied_date=NULL, approved_date=NULL",
            (),
            f"supply withdrawn (was supplied {row['supplied_date']}, "
            f"approved {row['approved_date'] or 'not approved'}): {_reason(reason)}",
        )


@archived_guard("handover", "set_handover_document_status")
def _set_handover_document_status(self: Store, document_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_handover_document(self, document_id)
        if not row:
            raise ValueError("handover document not found — nothing changed")
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"handover document {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        _update(self, row, "status=?", (status,), f"{status}: {_reason(reason)}")


def handover_standing(row: dict[str, Any], as_of: date | None) -> tuple[str, bool]:
    """(named standing, counts toward GCC 60.2 withholding exposure)."""
    if row["status"] != "standing":
        return "cancelled with reason", False
    due = date.fromisoformat(row["due_date"])
    if row["approved_date"]:
        return "approved — released from withholding", False
    if row["supplied_date"]:
        supplied = date.fromisoformat(row["supplied_date"])
        late = (supplied - due).days
        late_text = f", late by {late} days" if late > 0 else ", supplied by the PCC date"
        return f"supplied {row['supplied_date']}{late_text}, awaiting PM approval", True
    if as_of is not None and as_of > due:
        return f"not supplied, overdue by {(as_of - due).days} days at {as_of.isoformat()}", True
    return "not supplied yet", False


def handover_exposure(rows: list[dict[str, Any]], as_of: date | None) -> dict[str, Decimal]:
    # One currency written in another case or spacing is one line in
    # the report, named as first recorded; currencies are never
    # converted into each other.
    labels: dict[str, str] = {}
    for row in sorted(rows, key=lambda r: int(r.get("id") or 0)):
        labels.setdefault(identity_key(row["currency"]), " ".join(str(row["currency"]).split()))
    totals: dict[str, Decimal] = {}
    for row in rows:
        _, counts = handover_standing(row, as_of)
        if counts:
            currency = labels[identity_key(row["currency"])]
            totals[currency] = totals.get(currency, ZERO) + Decimal(row["withholding_amount"])
    return totals

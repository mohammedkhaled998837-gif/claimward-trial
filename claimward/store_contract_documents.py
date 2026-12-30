"""Contract documents register (SPD GCC 2.3).

The documents forming the Contract are interpreted in the
following order of priority: (a) Agreement, (b) Letter of
Acceptance, (c) Contractor's Bid, (d) Particular Conditions
of Contract, (e) General Conditions of Contract, including
Appendices, (f) Specification, (g) Drawings, (h) Bill of
Quantities (Activity Schedule in lump-sum contracts), and
(i) any other document listed in the PCC as forming part of
the Contract (GCC 2.3).

Each entry records one document forming the Contract: its
kind chosen explicitly from that list, its reference, title,
date and description.  The priority letter is derived from
the kind, never typed.  An "other" document stands only
when the PCC listing that makes it part of the Contract is
named; a listing reference on any other kind is refused.
Kinds with no standing document are named missing, so the
engineer sees which part of the contract set is not held.
A conflict check between two standing documents names the
one that prevails by priority; two documents of the same
kind are named same rank -- GCC 2.3 gives no order within a
kind, so none is invented.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .store_fields import reason_text, required_field, text_field
from .store_identity import identity_key
from .store_register import correct_title_description, insert_entry, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

# kind -> (priority letter, label).  Order is GCC 2.3 order.
DOCUMENT_KINDS: dict[str, tuple[str, str]] = {
    "agreement": ("a", "Agreement — الاتفاقية"),
    "letter_of_acceptance": ("b", "Letter of Acceptance — خطاب القبول"),
    "contractor_bid": ("c", "Contractor's Bid — عطاء المقاول"),
    "pcc": ("d", "Particular Conditions of Contract — الشروط الخاصة"),
    "gcc": ("e", "General Conditions of Contract, including Appendices — الشروط العامة وملاحقها"),
    "specification": ("f", "Specification — المواصفات"),
    "drawings": ("g", "Drawings — الرسومات"),
    "boq": ("h", "Bill of Quantities (Activity Schedule in lump-sum contracts) — المقايسة"),
    "other_pcc_listed": ("i", "other document listed in the PCC — مستند تاني مذكور في الشروط الخاصة"),
}

_RANK = {kind: rank for rank, kind in enumerate(DOCUMENT_KINDS)}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "kind",
    "title",
    "document_date",
    "pcc_listing_reference",
    "description",
)


def _list_contract_documents(self: Store, contract_id: int) -> list[dict[str, Any]]:
    rows = [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM contract_documents WHERE contract_id=? ORDER BY id",
            (contract_id,),
        )
    ]
    rows.sort(key=lambda r: (_RANK[r["kind"]], r["reference"]))
    return rows


def _get_contract_document(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM contract_documents WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_contract_document(self, entry_id), "contract document")


def _create_contract_document(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = str(fields.get("kind") or "").strip()
        if kind not in DOCUMENT_KINDS:
            raise ValueError(
                f"kind must be chosen explicitly as one of {sorted(DOCUMENT_KINDS)} "
                f"(got {kind!r}) — refused, nothing stored"
            )
        title = _required(fields, "title")
        raw_date = str(fields.get("document_date") or "").strip()
        if not raw_date:
            raise ValueError("document_date is required — refused, nothing stored")
        document_date = parse_date(raw_date, "document_date")
        listing = _optional(fields, "pcc_listing_reference")
        if kind == "other_pcc_listed" and not listing:
            raise ValueError(
                "pcc_listing_reference is required when kind is "
                "other_pcc_listed; name where the PCC lists this "
                "document as forming part of the Contract (GCC 2.3(i)) "
                "— refused, nothing stored"
            )
        if kind != "other_pcc_listed" and listing:
            raise ValueError(
                f"pcc_listing_reference {listing!r} belongs only to an "
                f"other_pcc_listed document, not {kind} — refused, nothing stored"
            )
        description = _required(fields, "description")
        for row in _list_contract_documents(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        letter = DOCUMENT_KINDS[kind][0]
        return insert_entry(
            self.conn,
            "contract_documents",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                title,
                document_date,
                listing or None,
                description,
                f"{kind} ({letter}) {title} dated {document_date}"
                + (f", listed in the PCC at {listing}" if listing else "")
                + f": {description}",
            ),
        )


def _correct_contract_document(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        correct_title_description(self.conn, "contract_documents", _standing_row(self, entry_id), fields, entry_id)


def _set_contract_document_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "contract_documents", _get_contract_document(self, entry_id), status, reason, "contract document"
        )


def document_priority(row: dict[str, Any]) -> str:
    """Named GCC 2.3 priority of one document."""
    letter, label = DOCUMENT_KINDS[row["kind"]]
    return f"({letter}) {label} (GCC 2.3)"


def _resolve_document_conflict(self: Store, first_id: int, second_id: int) -> str:
    if first_id == second_id:
        raise ValueError("a document cannot conflict with itself; choose two different documents — nothing changed")
    first = _standing_row(self, first_id)
    second = _standing_row(self, second_id)
    if first["contract_id"] != second["contract_id"]:
        raise ValueError(
            f"{first['reference']} and {second['reference']} belong to "
            "different contracts; GCC 2.3 priority applies within one "
            "Contract — nothing changed"
        )
    first_letter = DOCUMENT_KINDS[first["kind"]][0]
    if _RANK[first["kind"]] == _RANK[second["kind"]]:
        return (
            f"{first['reference']} and {second['reference']} are both "
            f"{first['kind']} ({first_letter}) — same rank under GCC 2.3, "
            "which gives no order within a kind; the Project Manager "
            "clarifies queries about the GCC (GCC 2.1)"
        )
    winner, loser = (first, second) if _RANK[first["kind"]] < _RANK[second["kind"]] else (second, first)
    winner_letter = DOCUMENT_KINDS[winner["kind"]][0]
    loser_letter = DOCUMENT_KINDS[loser["kind"]][0]
    return (
        f"{winner['reference']} ({winner['kind']}, ({winner_letter})) prevails over "
        f"{loser['reference']} ({loser['kind']}, ({loser_letter})) "
        "in the GCC 2.3 order of priority"
    )


def _contract_document_totals(self: Store, contract_id: int) -> dict[str, Any]:
    per_kind = {kind: 0 for kind in DOCUMENT_KINDS}
    standing = 0
    for row in _list_contract_documents(self, contract_id):
        if row["status"] == "standing":
            standing += 1
            per_kind[row["kind"]] += 1
    missing = [kind for kind in DOCUMENT_KINDS if per_kind[kind] == 0]
    return {
        "standing": standing,
        "kinds_present": len(DOCUMENT_KINDS) - len(missing),
        "kinds_total": len(DOCUMENT_KINDS),
        "missing_kinds": missing,
        "per_kind": per_kind,
    }

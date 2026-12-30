"""Advance payment use register (SPD GCC 53.2).

The Contractor is to use the advance payment only to pay for
Equipment, Plant, Materials, and mobilization expenses
required specifically for execution of the Contract.  The
Contractor shall demonstrate that advance payment has been
used in this way by supplying copies of invoices or other
documents to the Project Manager (GCC 53.2).

Purpose, whether the expense is required specifically for
execution of the Contract, and the evidence supplied are
chosen explicitly, never defaulted.  A use outside the
GCC 53.2 list, or a listed use that is not required
specifically for the Contract, is recorded as a fact and named
not permitted; no permission is invented.  A permitted use
with no invoice copy or other document supplied yet is named
not yet demonstrated.  Money is Decimal in a named currency;
currencies are never mixed in totals.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_fields import choice_field, reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, update_entry

if TYPE_CHECKING:
    from .store import Store

PURPOSES: dict[str, str] = {
    "equipment": "Equipment — معدات (GCC 53.2)",
    "plant": "Plant — آلات ومحطات (GCC 53.2)",
    "materials": "Materials — خامات (GCC 53.2)",
    "mobilization": "mobilization expenses — مصاريف تعبئة (GCC 53.2)",
    "other": "other use — استخدام آخر (outside the GCC 53.2 list)",
}

SPECIFIC: dict[str, str] = {
    "specifically_required": (
        "required specifically for execution of the Contract — مطلوب خصيصًا لتنفيذ العقد (GCC 53.2)"
    ),
    "not_specifically_required": (
        "not required specifically for execution of the Contract — مش مطلوب خصيصًا لتنفيذ العقد"
    ),
}

EVIDENCE: dict[str, str] = {
    "invoice_copy": "copy of invoice supplied to the Project Manager — صورة فاتورة اتسلمت لمدير المشروع (GCC 53.2)",
    "other_document": "other document supplied to the Project Manager — مستند آخر اتسلم لمدير المشروع (GCC 53.2)",
    "none_yet": "no invoice or document supplied yet — لسه مفيش فاتورة أو مستند اتسلم",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_choice = choice_field


ENTRY_FIELDS = (
    "reference",
    "use_date",
    "description",
    "purpose",
    "purpose_other_name",
    "specifically_required",
    "amount",
    "currency",
    "evidence",
    "evidence_other_name",
    "evidence_reference",
    "supplied_date",
)


def use_category(row: dict[str, Any]) -> str:
    """demonstrated / not_demonstrated / not_permitted (GCC 53.2)."""
    if row["purpose"] == "other" or row["specifically_required"] != "specifically_required":
        return "not_permitted"
    if row["evidence"] == "none_yet":
        return "not_demonstrated"
    return "demonstrated"


def use_standing(row: dict[str, Any]) -> str:
    """Named standing of one advance payment use."""
    purpose = PURPOSES[row["purpose"]]
    if row["purpose"] == "other":
        purpose = f"{purpose}: {row['purpose_other_name']}"
    category = use_category(row)
    if category == "not_permitted":
        if row["purpose"] == "other":
            why = "the advance payment is to be used only for Equipment, Plant, Materials and mobilization expenses"
        else:
            why = "the expense is not required specifically for execution of the Contract"
        return f"{row['amount']} {row['currency']} on {purpose} is not permitted under GCC 53.2: {why}"
    if category == "not_demonstrated":
        return (
            f"{row['amount']} {row['currency']} on {purpose}, required "
            "specifically for the Contract, but not yet demonstrated: no "
            "copy of an invoice or other document has been supplied to the "
            "Project Manager (GCC 53.2)"
        )
    evidence = EVIDENCE[row["evidence"]]
    if row["evidence"] == "other_document":
        evidence = f"{evidence}: {row['evidence_other_name']}"
    return (
        f"{row['amount']} {row['currency']} on {purpose}, required "
        f"specifically for the Contract, demonstrated by {evidence} "
        f"{row['evidence_reference']} supplied {row['supplied_date']} (GCC 53.2)"
    )


def _list_advance_use(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM advance_use WHERE contract_id=? ORDER BY id",
            (contract_id,),
        )
    ]


def _get_advance_use(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM advance_use WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _create_advance_use(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        raw_date = _required(fields, "use_date")
        use_date = parse_date(raw_date, "use_date")
        description = _required(fields, "description")
        purpose = _choice(fields, "purpose", PURPOSES)
        purpose_other_name = _optional(fields, "purpose_other_name")
        if purpose == "other" and not purpose_other_name:
            raise ValueError(
                "purpose_other_name is required for an other use; the use "
                "must be named (GCC 53.2) — refused, nothing stored"
            )
        if purpose != "other" and purpose_other_name:
            raise ValueError(
                "purpose_other_name names a use but a listed GCC 53.2 purpose was chosen — refused, nothing stored"
            )
        specifically_required = _choice(fields, "specifically_required", SPECIFIC)
        amount = parse_decimal(_required(fields, "amount"), "amount")
        if amount <= 0:
            raise ValueError(
                f"amount {amount} is not above zero; an advance payment "
                "use is a payment (GCC 53.2) — refused, nothing stored"
            )
        currency = _required(fields, "currency")
        evidence = _choice(fields, "evidence", EVIDENCE)
        evidence_other_name = _optional(fields, "evidence_other_name")
        evidence_reference = _optional(fields, "evidence_reference")
        raw_supplied = _optional(fields, "supplied_date")
        supplied_date = parse_date(raw_supplied, "supplied_date") if raw_supplied else None
        if evidence == "other_document" and not evidence_other_name:
            raise ValueError(
                "evidence_other_name is required for an other document; "
                "the document must be named (GCC 53.2) "
                "— refused, nothing stored"
            )
        if evidence != "other_document" and evidence_other_name:
            raise ValueError(
                "evidence_other_name names a document but the evidence "
                "is not an other document (GCC 53.2) "
                "— refused, nothing stored"
            )
        if evidence == "none_yet" and (evidence_reference or supplied_date):
            raise ValueError(
                "no evidence supplied yet carries no evidence reference "
                "or supplied date; the use is not yet demonstrated "
                "(GCC 53.2) — refused, nothing stored"
            )
        if evidence != "none_yet" and not (evidence_reference and supplied_date):
            raise ValueError(
                "evidence_reference and supplied_date are required once "
                "an invoice copy or other document has been supplied "
                "to the Project Manager (GCC 53.2) "
                "— refused, nothing stored"
            )
        refuse_duplicate_reference(_list_advance_use(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "advance_use",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                use_date,
                description,
                purpose,
                purpose_other_name,
                specifically_required,
                str(amount),
                currency,
                evidence,
                evidence_other_name,
                evidence_reference,
                supplied_date,
                f"{purpose} {amount} {currency} on {use_date}: {description}",
            ),
        )


def _correct_advance_use(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_advance_use(self, entry_id)
        if not row:
            raise ValueError("advance use entry not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"entry {row['reference']} is {row['status']} — nothing changed")
        amount = parse_decimal(_required(fields, "amount"), "amount")
        if amount <= 0:
            raise ValueError(f"amount {amount} is not above zero — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected amount (was {row['amount']}): {reason}").strip()
        update_entry(self.conn, "advance_use", ("amount", "history"), (str(amount), history), entry_id)


def _set_advance_use_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "advance_use", _get_advance_use(self, entry_id), status, reason, "advance use")


def _advance_use_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "demonstrated": 0,
        "not_demonstrated": 0,
        "not_permitted": 0,
        "by_currency": {},
    }
    for row in _list_advance_use(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        category = use_category(row)
        totals[category] += 1
        bucket = totals["by_currency"].setdefault(
            row["currency"],
            {
                "total": Decimal("0"),
                "demonstrated": Decimal("0"),
                "not_demonstrated": Decimal("0"),
                "not_permitted": Decimal("0"),
            },
        )
        bucket["total"] += Decimal(row["amount"])
        bucket[category] += Decimal(row["amount"])
    return totals

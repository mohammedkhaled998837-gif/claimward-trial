"""Price-index correction register (SPD GCC 49.2).

If the value of an index is changed after it has been used in a
calculation, the calculation shall be corrected and an adjustment
made in the next payment certificate (GCC 49.2).  With the GCC 49.1
factor Pc = Ac + Bc x Imc/Ioc, the correction on an amount payable
in currency c is amount x Bc x (corrected - original) / Io, in
exact Decimal.  Every input is typed explicitly -- currency, index
name, invoiced month, base amount, coefficient Bc from the PCC,
base/original/corrected index values -- never defaulted.  A
corrected index equal to the original is refused naming GCC 49.2:
nothing changed, so there is nothing to correct.  Settlement is
chosen explicitly: pending the next payment certificate, or
included in it, in which case the certificate reference and date
are required (and refused while pending).  Totals are per currency,
pending and included apart, never mixed.  Correction and
cancel/restore need a written reason and history is preserved.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import name_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, update_entry

if TYPE_CHECKING:
    from .store import Store

SETTLEMENTS = {
    "pending": "pending next payment certificate (GCC 49.2)",
    "included": "included in next payment certificate (GCC 49.2)",
}

_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_DATE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "currency",
    "index_name",
    "invoiced_month",
    "base_amount",
    "coefficient_b",
    "base_index",
    "original_index",
    "corrected_index",
    "settlement",
    "certificate_reference",
    "certificate_date",
)


def _decimal(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required, typed explicitly and never defaulted — refused, nothing stored")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"{name} {raw!r} is not a plain number — refused, nothing stored") from None
    if not value.is_finite():
        raise ValueError(f"{name} {raw!r} is not a plain number — refused, nothing stored")
    return value


def _positive(fields: dict[str, Any], name: str) -> Decimal:
    value = _decimal(fields, name)
    if value <= 0:
        raise ValueError(f"{name} must be above 0 (got {value}) — refused, nothing stored")
    return value


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


def correction_amount(row: dict[str, Any]) -> Decimal:
    """Exact Decimal correction: base x Bc x (corrected-original)/Io."""
    return (
        Decimal(row["base_amount"])
        * Decimal(row["coefficient_b"])
        * (Decimal(row["corrected_index"]) - Decimal(row["original_index"]))
        / Decimal(row["base_index"])
    )


def correction_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry, direction included."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    amount = correction_amount(row)
    direction = "due to the Contractor" if amount > 0 else "due back from the Contractor"
    return (
        f"{row['currency']} {_fmt(amount)} {direction}; index "
        f"{row['index_name']} for {row['invoiced_month']} corrected "
        f"{row['original_index']} -> {row['corrected_index']} after "
        f"use, adjustment in the next payment certificate (GCC 49.2); "
        f"{SETTLEMENTS[row['settlement']]}"
        + (f" {row['certificate_reference']} {row['certificate_date']}" if row["settlement"] == "included" else "")
    )


def _settlement(fields: dict[str, Any]) -> tuple[str, str, str]:
    settlement = str(fields.get("settlement") or "").strip()
    if settlement not in SETTLEMENTS:
        raise ValueError(
            f"settlement must be chosen explicitly as one of "
            f"{sorted(SETTLEMENTS)} (got {settlement!r}); whether the "
            "GCC 49.2 adjustment already entered the next payment "
            "certificate is never guessed — refused, nothing stored"
        )
    cert_ref = str(fields.get("certificate_reference") or "").strip()
    cert_date = str(fields.get("certificate_date") or "").strip()
    if settlement == "included":
        if not cert_ref or not cert_date:
            raise ValueError(
                "certificate_reference and certificate_date are "
                "required: the adjustment is recorded as included in "
                "the next payment certificate (GCC 49.2), so that "
                "certificate must be named — refused, nothing stored"
            )
        if not _DATE.match(cert_date):
            raise ValueError(f"certificate_date {cert_date!r} is not YYYY-MM-DD — refused, nothing stored")
        too_long = name_too_long("certificate_reference", cert_ref)
        if too_long:
            raise ValueError(too_long)
    elif cert_ref or cert_date:
        raise ValueError(
            "certificate_reference/certificate_date named but the "
            "settlement is pending the next payment certificate "
            "(GCC 49.2); choose included if it already entered a "
            "certificate — refused, nothing stored"
        )
    return settlement, cert_ref, cert_date


def _corrected(fields: dict[str, Any], original: Decimal) -> Decimal:
    corrected = _positive(fields, "corrected_index")
    if corrected == original:
        raise ValueError(
            f"corrected_index {_fmt(corrected)} equals the original "
            "index already used; GCC 49.2 corrects a calculation "
            "only when the index value changed after use, so there "
            "is nothing to correct — refused, nothing stored"
        )
    return corrected


def _list_index_corrections(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM index_corrections WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_index_correction(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM index_corrections WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_index_correction")
def _create_index_correction(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        currency = _required(fields, "currency")
        index_name = _required(fields, "index_name")
        month = _required(fields, "invoiced_month")
        if not _MONTH.match(month):
            raise ValueError(f"invoiced_month {month!r} is not YYYY-MM — refused, nothing stored")
        base_amount = _positive(fields, "base_amount")
        coefficient = _decimal(fields, "coefficient_b")
        if coefficient <= 0 or coefficient > 1:
            raise ValueError(
                f"coefficient_b must be above 0 and at most 1, typed "
                f"from the PCC (got {coefficient}) — refused, nothing stored"
            )
        base_index = _positive(fields, "base_index")
        original = _positive(fields, "original_index")
        corrected = _corrected(fields, original)
        settlement, cert_ref, cert_date = _settlement(fields)
        refuse_duplicate_reference(_list_index_corrections(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "index_corrections",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                currency,
                index_name,
                month,
                _fmt(base_amount),
                _fmt(coefficient),
                _fmt(base_index),
                _fmt(original),
                _fmt(corrected),
                settlement,
                cert_ref,
                cert_date,
                f"{currency} {index_name} {month}: index {_fmt(original)} -> {_fmt(corrected)} ({settlement})",
            ),
        )


@archived_guard("index_correction", "correct_index_correction")
def _correct_index_correction(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_index_correction(self, entry_id)
        if not row:
            raise ValueError("index correction entry not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"entry {row['reference']} is {row['status']} — nothing changed")
        corrected = _corrected(fields, Decimal(row["original_index"]))
        settlement, cert_ref, cert_date = _settlement(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected index to {_fmt(corrected)} ({settlement})"
            + (f", certificate {cert_ref} {cert_date}" if settlement == "included" else "")
            + f" (was {row['corrected_index']} {row['settlement']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "index_corrections",
            ("corrected_index", "settlement", "certificate_reference", "certificate_date", "history"),
            (_fmt(corrected), settlement, cert_ref, cert_date, history),
            entry_id,
        )


@archived_guard("index_correction", "set_index_correction_status")
def _set_index_correction_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "index_corrections", _get_index_correction(self, entry_id), status, reason, "index correction"
        )


def _index_correction_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_index_corrections(self, contract_id) if r["status"] == "standing"]
    by_currency: dict[str, dict[str, Decimal]] = {}
    for row in rows:
        bucket = by_currency.setdefault(row["currency"], {"pending": Decimal("0"), "included": Decimal("0")})
        bucket[row["settlement"]] += correction_amount(row)
    return {
        "standing": len(rows),
        "pending": sum(1 for r in rows if r["settlement"] == "pending"),
        "included": sum(1 for r in rows if r["settlement"] == "included"),
        "by_currency": by_currency,
    }

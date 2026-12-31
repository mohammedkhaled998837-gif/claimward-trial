"""Liquidated damages overpayment register (SPD GCC 51.2).

If the Intended Completion Date is extended after liquidated
damages have been paid, the Project Manager shall correct any
overpayment of liquidated damages by adjusting the next
payment certificate, and the Contractor shall be paid
interest on the overpayment from the date of payment to the
date of repayment at the GCC 45.1 rates (GCC 51.2).

Each entry is one such overpayment.  The extension reference
is recorded as typed, the extension date is not before the
date the damages were paid, and the overpayment is Decimal
money in a named currency; nothing is invented.  Correction
state is chosen explicitly, never defaulted: corrected
carries the next-certificate reference, the repayment date
(not before the extension date), the GCC 45.1 interest rate
percent as typed -- a zero rate is typed as zero, never
assumed -- and the day basis chosen explicitly as 365 or
360; interest is amount x rate/100 x days from payment to
repayment / basis, Decimal, rounded half-up to two places.
Not yet corrected carries none of those and is named awaiting
correction in the next payment certificate with interest
against GCC 51.2.  Correction of the state and cancel/restore
need a written reason and history is preserved.  Money is
Decimal end to end, stored as TEXT, and totals are per
currency, never mixed.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, money_field, reason_text, required_field
from .store_identity import name_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_STATES = ("corrected", "not_yet")
_CENT = Decimal("0.01")


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")
_decimal = money_field


ENTRY_FIELDS = (
    "reference",
    "extension_reference",
    "damages_paid_date",
    "extension_date",
    "amount",
    "currency",
    "correction_state",
    "certificate_reference",
    "repayment_date",
    "interest_rate_percent",
    "day_basis",
)


def ld_interest(row: dict[str, Any]) -> Decimal:
    """GCC 51.2 interest on one corrected entry, Decimal exact."""
    if row["correction_state"] != "corrected":
        return Decimal("0")
    days = (date.fromisoformat(row["repayment_date"]) - date.fromisoformat(row["damages_paid_date"])).days
    interest = (
        Decimal(row["amount"]) * Decimal(row["interest_rate_percent"]) / Decimal(100) * days / int(row["day_basis"])
    )
    return interest.quantize(_CENT, rounding=ROUND_HALF_UP)


def _correction(fields: dict[str, Any], paid_date: str, extension_date: str) -> tuple[str, str, str, str, str]:
    state = str(fields.get("correction_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"correction_state must be chosen explicitly as corrected or "
            f"not_yet (got {state!r}); correction is never assumed — "
            "refused, nothing stored"
        )
    certificate = str(fields.get("certificate_reference") or "").strip()
    repayment = str(fields.get("repayment_date") or "").strip()
    rate = str(fields.get("interest_rate_percent") or "").strip()
    basis = str(fields.get("day_basis") or "").strip()
    if state == "not_yet":
        if certificate or repayment or rate or basis:
            raise ValueError(
                "not yet corrected carries no certificate_reference, "
                "repayment_date, interest_rate_percent or day_basis; "
                "name it corrected or clear all four — refused, "
                "nothing stored"
            )
        return state, "", "", "", ""
    if not certificate:
        raise ValueError("corrected requires certificate_reference — refused, nothing stored")
    too_long = name_too_long("certificate_reference", certificate)
    if too_long:
        raise ValueError(too_long)
    repayment = _date(fields, "repayment_date")
    if repayment < extension_date:
        raise ValueError(
            f"repayment_date {repayment} is before the extension date "
            f"{extension_date}; the correction follows the extension "
            "(GCC 51.2) — refused, nothing stored"
        )
    rate_value = _decimal(fields, "interest_rate_percent")
    if rate_value < 0:
        raise ValueError(
            f"interest_rate_percent {rate_value} is negative; the GCC 45.1 "
            "rate is stated as typed and a zero rate is typed as zero — "
            "refused, nothing stored"
        )
    if basis not in ("365", "360"):
        raise ValueError(
            f"day_basis must be chosen explicitly as 365 or 360 (got "
            f"{basis!r}); the basis is never assumed — refused, "
            "nothing stored"
        )
    return state, certificate, repayment, str(rate_value), basis


def ld_overpayment_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} extension {row['extension_reference']} "
        f"{row['extension_date']}: overpayment {row['amount']} "
        f"{row['currency']} (damages paid {row['damages_paid_date']})"
    )
    if row["correction_state"] == "corrected":
        days = (date.fromisoformat(row["repayment_date"]) - date.fromisoformat(row["damages_paid_date"])).days
        return (
            f"{head} — corrected in {row['certificate_reference']}, repaid "
            f"{row['repayment_date']}, interest {ld_interest(row)} "
            f"{row['currency']} ({row['interest_rate_percent']}% for {days} "
            f"days / {row['day_basis']}, GCC 51.2)"
        )
    return (
        f"{head} — not yet corrected: awaiting correction in the next "
        "payment certificate with interest against GCC 51.2"
    )


def _list_ld_overpayments(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM ld_overpayments WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_ld_overpayment(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM ld_overpayments WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_ld_overpayment(self, entry_id), "liquidated damages overpayment")


@archived_guard("contract", "create_ld_overpayment")
def _create_ld_overpayment(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        extension_reference = _required(fields, "extension_reference")
        paid_date = _date(fields, "damages_paid_date")
        extension_date = _date(fields, "extension_date")
        if extension_date < paid_date:
            raise ValueError(
                f"extension_date {extension_date} is before the damages "
                f"paid date {paid_date}; GCC 51.2 applies when the date "
                "is extended after liquidated damages have been paid — "
                "refused, nothing stored"
            )
        amount = _decimal(fields, "amount")
        if amount <= 0:
            raise ValueError(f"amount {amount} is not positive — refused, nothing stored")
        currency = _required(fields, "currency")
        state, certificate, repayment, rate, basis = _correction(fields, paid_date, extension_date)
        refuse_duplicate_reference(_list_ld_overpayments(self, contract_id), reference)
        history = (
            f"extension {extension_reference} {extension_date}; overpayment "
            f"{amount} {currency} paid {paid_date}; correction {state}"
        )
        return insert_entry(
            self.conn,
            "ld_overpayments",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                extension_reference,
                paid_date,
                extension_date,
                str(amount),
                currency,
                state,
                certificate,
                repayment,
                rate,
                basis,
                history,
            ),
        )


@archived_guard("ld_overpayment", "correct_ld_overpayment")
def _correct_ld_overpayment(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        state, certificate, repayment, rate, basis = _correction(
            fields, row["damages_paid_date"], row["extension_date"]
        )
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected correction (was {row['correction_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "ld_overpayments",
            (
                "correction_state",
                "certificate_reference",
                "repayment_date",
                "interest_rate_percent",
                "day_basis",
                "history",
            ),
            (state, certificate, repayment, rate, basis, history),
            entry_id,
        )


@archived_guard("ld_overpayment", "set_ld_overpayment_status")
def _set_ld_overpayment_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "ld_overpayments",
            _get_ld_overpayment(self, entry_id),
            status,
            reason,
            "liquidated damages overpayment",
        )


def _ld_overpayment_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_ld_overpayments(self, contract_id) if r["status"] == "standing"]
    currencies: dict[str, dict[str, Decimal]] = {}
    for row in rows:
        bucket = currencies.setdefault(
            row["currency"],
            {
                "overpayment": Decimal("0"),
                "interest": Decimal("0"),
                "corrected_due": Decimal("0"),
            },
        )
        bucket["overpayment"] += Decimal(row["amount"])
        if row["correction_state"] == "corrected":
            interest = ld_interest(row)
            bucket["interest"] += interest
            bucket["corrected_due"] += Decimal(row["amount"]) + interest
    return {
        "standing": len(rows),
        "corrected": sum(1 for r in rows if r["correction_state"] == "corrected"),
        "not_yet": sum(1 for r in rows if r["correction_state"] == "not_yet"),
        "currencies": currencies,
    }

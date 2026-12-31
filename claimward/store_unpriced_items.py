"""Unpriced items register (SPD GCC 45.4).

Items of the Works for which no rate or price has been
entered shall not be paid for by the Employer and shall be
deemed covered by other rates and prices in the Contract
(GCC 45.4).

Each entry is one item claimed in the month.  The item is
recorded as typed, the claimed amount is Decimal money with a
named currency, and no amount or currency is invented.  Rate
state is chosen explicitly, never defaulted: no_rate carries
no rate reference and is named shall not be paid, deemed
covered by other rates and prices against GCC 45.4, with its
claimed amount counted not-paid per currency; rate_entered
carries the rate reference as typed and is named outside the
GCC 45.4 bar -- the program records the entered rate
reference, it does not pay the item.  Correction of the rate
state and cancel/restore need a written reason and history is
preserved.  Money is Decimal end to end, stored as TEXT, and
totals are per currency, never mixed.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import money_field, reason_text, required_field
from .store_identity import name_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "item",
    "claimed_amount",
    "currency",
    "claim_date",
    "rate_state",
    "rate_reference",
)


def _claim_date(fields: dict[str, Any]) -> str:
    value = str(fields.get("claim_date") or "").strip()
    if not value:
        raise ValueError("claim_date is required — refused, nothing stored")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"claim_date {value!r} is not a YYYY-MM-DD date — refused, nothing stored") from None
    return value


_money = money_field


def _rate(fields: dict[str, Any]) -> tuple[str, str]:
    state = str(fields.get("rate_state") or "").strip()
    if state not in ("no_rate", "rate_entered"):
        raise ValueError(
            f"rate_state must be chosen explicitly as no_rate or "
            f"rate_entered (got {state!r}); an entered rate is never "
            "assumed — refused, nothing stored"
        )
    reference = str(fields.get("rate_reference") or "").strip()
    if state == "no_rate":
        if reference:
            raise ValueError(
                "no_rate carries no rate_reference; name it "
                "rate_entered or clear the reference — refused, "
                "nothing stored"
            )
        return state, ""
    if not reference:
        raise ValueError("rate_entered requires rate_reference — refused, nothing stored")
    too_long = name_too_long("rate_reference", reference)
    if too_long:
        raise ValueError(too_long)
    return state, reference


def unpriced_items_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    claimed = Decimal(row["claimed_amount"])
    currency = row["currency"]
    if row["rate_state"] == "no_rate":
        standing = (
            f"no rate or price entered: the claimed {currency} "
            f"{format(claimed, 'f')} shall not be paid and is deemed "
            "covered by other rates and prices in the Contract "
            "against GCC 45.4"
        )
    else:
        standing = (
            f"rate entered ({row['rate_reference']}): outside the "
            f"GCC 45.4 bar; the claimed {currency} "
            f"{format(claimed, 'f')} is recorded, not paid here"
        )
    return f"{row['reference']} {row['item']}: {standing}"


def _list_unpriced_items(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM unpriced_items WHERE contract_id=? ORDER BY claim_date, reference, id",
            (contract_id,),
        )
    ]


def _get_unpriced_items(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM unpriced_items WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_unpriced_items(self, entry_id), "unpriced item")


@archived_guard("contract", "create_unpriced_items")
def _create_unpriced_items(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        item = _required(fields, "item")
        claimed = _money(fields, "claimed_amount")
        if claimed <= 0:
            raise ValueError(f"claimed_amount {format(claimed, 'f')} is not positive — refused, nothing stored")
        currency = _required(fields, "currency")
        claim_date = _claim_date(fields)
        rate_state, rate_reference = _rate(fields)
        refuse_duplicate_reference(_list_unpriced_items(self, contract_id), reference)
        history = f"{item} claimed {currency} {format(claimed, 'f')} {claim_date}; rate {rate_state}"
        return insert_entry(
            self.conn,
            "unpriced_items",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                item,
                format(claimed, "f"),
                currency,
                claim_date,
                rate_state,
                rate_reference,
                history,
            ),
        )


@archived_guard("unpriced_items", "correct_unpriced_items")
def _correct_unpriced_items(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        rate_state, rate_reference = _rate(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected rate (was {row['rate_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "unpriced_items",
            ("rate_state", "rate_reference", "history"),
            (rate_state, rate_reference, history),
            entry_id,
        )


@archived_guard("unpriced_items", "set_unpriced_items_status")
def _set_unpriced_items_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "unpriced_items", _get_unpriced_items(self, entry_id), status, reason, "unpriced item"
        )


def _unpriced_items_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_unpriced_items(self, contract_id) if r["status"] == "standing"]
    claimed_by: dict[str, Decimal] = {}
    not_paid_by: dict[str, Decimal] = {}
    for row in rows:
        claimed_by[row["currency"]] = claimed_by.get(row["currency"], Decimal(0)) + Decimal(row["claimed_amount"])
        if row["rate_state"] == "no_rate":
            not_paid_by[row["currency"]] = not_paid_by.get(row["currency"], Decimal(0)) + Decimal(row["claimed_amount"])
    return {
        "standing": len(rows),
        "no_rate": sum(1 for r in rows if r["rate_state"] == "no_rate"),
        "rate_entered": sum(1 for r in rows if r["rate_state"] == "rate_entered"),
        "claimed_by_currency": claimed_by,
        "not_paid_by_currency": not_paid_by,
    }

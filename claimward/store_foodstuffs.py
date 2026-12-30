"""Supply of foodstuffs register (SPD GCC 9.4.8).

The Contractor shall arrange for the provision of a sufficient
supply of suitable food as may be stated in the Specification at
reasonable prices for the Contractor's Personnel for the purposes
of or in connection with the Contract (GCC 9.4.8).

Each entry is one food-supply arrangement: the Specification
reference and the food as stated there are recorded as typed (no
Specification content is invented), the personnel group, place
and supplier are named, and the supply state is chosen
explicitly with no default.  An arranged supply names its date,
unit, Decimal price and named currency; a not-yet arrangement
carries none of those and is named as not yet arranged under
GCC 9.4.8.  No price is judged reasonable or unreasonable by
the program: the clause gives no number and none is invented.
Correction and cancel/restore need a written reason and history
is preserved.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_fields import date_field, reason_text, required_field, text_field
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

SUPPLY_STATES = {
    "arranged": "Arranged — اترتبت",
    "not_yet": "Not yet arranged — لسه ما اترتبتش",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_date = date_field


def _supply(fields: dict[str, Any]) -> dict[str, str]:
    state = str(fields.get("supply_state") or "").strip()
    if state not in SUPPLY_STATES:
        raise ValueError(
            f"supply_state must be chosen explicitly as one of {sorted(SUPPLY_STATES)} "
            f"(got {state!r}); it is never guessed — refused, nothing stored"
        )
    arranged_date = _date(fields, "arranged_date", required=False)
    unit = _optional(fields, "unit")
    price_raw = str(fields.get("price_amount") or "").strip()
    currency = _optional(fields, "currency")
    if state == "arranged":
        if not arranged_date or not unit or not price_raw or not currency:
            raise ValueError(
                "arranged_date, unit, price_amount and currency are "
                "required for an arranged supply (GCC 9.4.8: suitable "
                "food at reasonable prices) — refused, nothing stored"
            )
        price = parse_decimal(price_raw, "price_amount")
        if price <= 0:
            raise ValueError(f"price_amount {format(price, 'f')} must be above zero — refused, nothing stored")
        price_text = format(price.normalize(), "f") if price == price.to_integral() else format(price, "f")
    else:
        if arranged_date or unit or price_raw or currency:
            raise ValueError(
                "arranged_date/unit/price_amount/currency named but the "
                "supply is not_yet arranged — refused, nothing stored"
            )
        price_text = ""
    return {
        "supply_state": state,
        "arranged_date": arranged_date,
        "unit": unit,
        "price_amount": price_text,
        "currency": currency,
    }


def foodstuffs_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["supply_state"] == "arranged":
        price = Decimal(row["price_amount"])
        return (
            f"{row['reference']} {row['food_description']}: arranged "
            f"{row['arranged_date']} by {row['supplier']} at "
            f"{row['currency']} {format(price, 'f')} per {row['unit']}"
        )
    return (
        f"{row['reference']} {row['food_description']}: not yet arranged "
        "(GCC 9.4.8 requires the Contractor to arrange a sufficient "
        "supply of suitable food as stated in the Specification)"
    )


def _list_foodstuffs(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM foodstuffs WHERE contract_id=? ORDER BY start_date, reference, id",
            (contract_id,),
        )
    ]


def _get_foodstuffs(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM foodstuffs WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_foodstuffs(self, entry_id), "foodstuffs")


def _create_foodstuffs(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        specification_reference = _required(fields, "specification_reference")
        food_description = _required(fields, "food_description")
        personnel_group = _required(fields, "personnel_group")
        place = _required(fields, "place")
        supplier = _required(fields, "supplier")
        start = _date(fields, "start_date")
        end = _date(fields, "end_date", required=False)
        if end and date.fromisoformat(end) < date.fromisoformat(start):
            raise ValueError(f"end_date {end} is before start_date {start} — refused, nothing stored")
        values = _supply(fields)
        refuse_duplicate_reference(_list_foodstuffs(self, contract_id), reference)
        columns = [
            "contract_id",
            "reference",
            "specification_reference",
            "food_description",
            "personnel_group",
            "place",
            "supplier",
            "start_date",
            "end_date",
            *values.keys(),
            "history",
        ]
        history = (
            f"{food_description} for {personnel_group} at {place} "
            f"from {start}; supply {values['supply_state']}"
            + (
                f" {values['currency']} {values['price_amount']} per {values['unit']}"
                if values["supply_state"] == "arranged"
                else ""
            )
        )
        cur = self.conn.execute(
            f"INSERT INTO foodstuffs ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            (
                contract_id,
                reference,
                specification_reference,
                food_description,
                personnel_group,
                place,
                supplier,
                start,
                end,
                *values.values(),
                history,
            ),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_foodstuffs(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        values = _supply(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected supply (was {row['supply_state']}"
            + (
                f" {row['currency']} {row['price_amount']} per {row['unit']}"
                if row["supply_state"] == "arranged"
                else ""
            )
            + f"): {reason}"
        ).strip()
        assignments = ", ".join(f"{name}=?" for name in values)
        self.conn.execute(
            f"UPDATE foodstuffs SET {assignments}, history=? WHERE id=?",
            (*values.values(), history, entry_id),
        )
        self.conn.commit()


def _set_foodstuffs_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "foodstuffs", _get_foodstuffs(self, entry_id), status, reason, "foodstuffs")


def _foodstuffs_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_foodstuffs(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "arranged": sum(1 for r in rows if r["supply_state"] == "arranged"),
        "not_yet": sum(1 for r in rows if r["supply_state"] == "not_yet"),
    }

"""Supply of water register (SPD GCC 9.4.9).

The Contractor shall, having regard to local conditions,
provide on the Site an adequate supply of drinking and other
water for the use of the Contractor's Personnel (GCC 9.4.9).

Each entry is one supply point: the kind chosen explicitly
from the clause's two words (drinking / other, never
defaulted), the source and place as typed, and the local
conditions had regard to, written as they are -- no local
condition is invented.  Supply state is chosen explicitly:
provided carries the date it was provided from, a positive
Decimal quantity and its named unit; not yet provided carries
none of those and is named as such, because the clause states
no quantity that counts as adequate and none is invented.
Provided quantities total per named unit, never mixed.
Correction and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

WATER_KINDS = {
    "drinking": "drinking water — مياه شرب",
    "other": "other water — مياه أخرى",
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "kind",
    "source",
    "place",
    "local_conditions",
    "supply_state",
    "provided_date",
    "quantity",
    "unit",
)


def _supply(fields: dict[str, Any]) -> tuple[str, str, str, str]:
    state = str(fields.get("supply_state") or "").strip()
    if state not in ("provided", "not_yet"):
        raise ValueError(
            f"supply_state must be chosen explicitly as provided or "
            f"not_yet (got {state!r}); GCC 9.4.9 supply is never "
            "assumed — refused, nothing stored"
        )
    provided_date = str(fields.get("provided_date") or "").strip()
    quantity = str(fields.get("quantity") or "").strip()
    unit = str(fields.get("unit") or "").strip()
    if state == "not_yet" and (provided_date or quantity or unit):
        raise ValueError(
            "not yet provided carries no provided_date, quantity or "
            "unit; name it provided or clear all three — refused, "
            "nothing stored"
        )
    if state == "provided":
        if not provided_date or not quantity or not unit:
            raise ValueError("provided requires provided_date, quantity and unit together — refused, nothing stored")
        try:
            date.fromisoformat(provided_date)
        except ValueError:
            raise ValueError(
                f"provided_date {provided_date!r} is not a YYYY-MM-DD date — refused, nothing stored"
            ) from None
        try:
            amount = Decimal(quantity)
        except InvalidOperation:
            raise ValueError(f"quantity {quantity!r} is not a number — refused, nothing stored") from None
        if not amount.is_finite() or amount <= 0:
            raise ValueError(f"quantity {quantity!r} must be above zero — refused, nothing stored")
        quantity = format(amount.normalize(), "f")
        too_long = name_too_long("unit", unit)
        if too_long:
            raise ValueError(too_long)
    return state, provided_date, quantity, unit


def water_supply_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["supply_state"] == "provided":
        return f"provided since {row['provided_date']}: {row['quantity']} {row['unit']}"
    return (
        "not yet provided — GCC 9.4.9 requires an adequate supply "
        "on the Site; no quantity that counts as adequate is "
        "stated in the clause"
    )


def _list_water_supply(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM water_supply WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_water_supply(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM water_supply WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_water_supply(self, entry_id), "water supply")


def _create_water_supply(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = str(fields.get("kind") or "").strip()
        if kind not in WATER_KINDS:
            raise ValueError(
                f"kind must be chosen explicitly as one of "
                f"{sorted(WATER_KINDS)} (got {kind!r}); the clause's "
                "two words are never guessed — refused, nothing stored"
            )
        source = _required(fields, "source")
        place = _required(fields, "place")
        local_conditions = _required(fields, "local_conditions")
        supply_state, provided_date, quantity, unit = _supply(fields)
        for row in _list_water_supply(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "water_supply",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                source,
                place,
                local_conditions,
                supply_state,
                provided_date,
                quantity,
                unit,
                f"{source} ({kind}, {place})"
                + (
                    f"; provided {provided_date}: {quantity} {unit}"
                    if supply_state == "provided"
                    else "; not_yet provided"
                ),
            ),
        )


def _correct_water_supply(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        supply_state, provided_date, quantity, unit = _supply(fields)
        reason = _reason(str(fields.get("reason") or ""))
        was = (
            f"provided {row['provided_date']}: {row['quantity']} {row['unit']}"
            if row["supply_state"] == "provided"
            else "not_yet provided"
        )
        history = (row["history"] + f"\ncorrected (was {was}): {reason}").strip()
        update_entry(
            self.conn,
            "water_supply",
            ("supply_state", "provided_date", "quantity", "unit", "history"),
            (supply_state, provided_date, quantity, unit, history),
            entry_id,
        )


def _set_water_supply_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "water_supply", _get_water_supply(self, entry_id), status, reason, "water supply")


def _water_supply_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_water_supply(self, contract_id) if r["status"] == "standing"]
    by_unit: dict[str, Decimal] = {}
    for row in rows:
        if row["supply_state"] == "provided":
            by_unit[row["unit"]] = by_unit.get(row["unit"], Decimal(0)) + Decimal(row["quantity"])
    return {
        "standing": len(rows),
        "provided": sum(1 for r in rows if r["supply_state"] == "provided"),
        "not_yet": sum(1 for r in rows if r["supply_state"] != "provided"),
        "drinking": sum(1 for r in rows if r["kind"] == "drinking"),
        "other": sum(1 for r in rows if r["kind"] == "other"),
        "quantity_by_unit": {unit: format(amount.normalize(), "f") for unit, amount in sorted(by_unit.items())},
    }

"""Variation rate basis register (SPD GCC 42.6).

If the work in the Variation corresponds to an item description
in the Bill of Quantities and if, in the opinion of the Project
Manager, the quantity of work above the limit stated in GCC
Sub-Clause 41.1 or the timing of its execution do not cause the
cost per unit of quantity to change, the rate in the Bill of
Quantities shall be used to calculate the value of the
Variation.  If the cost per unit of quantity changes, or if the
nature or timing of the work in the Variation does not
correspond with items in the Bill of Quantities, the quotation
by the Contractor shall be in the form of new rates for the
relevant items of work (GCC 42.6).

Each entry is one Variation rate decision.  The basis is chosen
explicitly, never defaulted: boq_rate carries the BOQ item and
the Project Manager's opinion as typed; new_rates carries the
explicit cause and the quotation reference.  Quantity and rate
are positive Decimals in a named currency; value is quantity
times rate, totalled per currency and never mixed.  Correction
of the basis and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import positive_decimal_field, reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

CAUSES = {
    "unit_cost_changes": "cost per unit of quantity changes — تكلفة الوحدة بتتغير",
    "nature_timing_not_correspond": (
        "nature or timing does not correspond with BOQ items — طبيعة أو توقيت الشغل مش مطابق لبنود المقايسة"
    ),
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text
_decimal = positive_decimal_field


ENTRY_FIELDS = (
    "reference",
    "variation",
    "basis_state",
    "boq_item",
    "pm_opinion",
    "cause",
    "quotation_reference",
    "quantity",
    "unit",
    "rate",
    "currency",
)


def _basis(fields: dict[str, Any]) -> tuple[str, str, str, str, str, Decimal, str, Decimal, str]:
    state = str(fields.get("basis_state") or "").strip()
    if state not in ("boq_rate", "new_rates"):
        raise ValueError(
            f"basis_state must be chosen explicitly as boq_rate or new_rates "
            f"(got {state!r}); the rate basis is never guessed — refused, nothing stored"
        )
    boq_item = _optional(fields, "boq_item")
    pm_opinion = _optional(fields, "pm_opinion")
    cause = str(fields.get("cause") or "").strip()
    quotation_reference = _optional(fields, "quotation_reference")
    if state == "boq_rate":
        if not boq_item or not pm_opinion:
            raise ValueError(
                "boq_rate requires boq_item and pm_opinion together: the work "
                "corresponds to that BOQ item and the Project Manager's "
                "opinion is that quantity or timing do not change unit cost "
                "under GCC 42.6 — refused, nothing stored"
            )
        if cause or quotation_reference:
            raise ValueError(
                "boq_rate carries no cause or quotation_reference; the BOQ "
                "rate is used under GCC 42.6 — refused, nothing stored"
            )
    else:
        if cause not in CAUSES:
            raise ValueError(
                f"cause must be chosen explicitly as one of {sorted(CAUSES)} "
                f"(got {cause!r}) for new rates under GCC 42.6 — refused, nothing stored"
            )
        if not quotation_reference:
            raise ValueError(
                "new_rates requires quotation_reference: the quotation is in "
                "the form of new rates under GCC 42.6 — refused, nothing stored"
            )
        if boq_item or pm_opinion:
            raise ValueError(
                "new_rates carries no boq_item or pm_opinion; name boq_rate "
                "if the BOQ rate is used — refused, nothing stored"
            )
    quantity = _decimal(fields, "quantity")
    unit = _required(fields, "unit")
    rate = _decimal(fields, "rate")
    currency = _required(fields, "currency")
    return state, boq_item, pm_opinion, cause, quotation_reference, quantity, unit, rate, currency


def variation_rates_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    value = Decimal(row["quantity"]) * Decimal(row["rate"])
    if row["basis_state"] == "boq_rate":
        part = f"BOQ rate used for {row['boq_item']}; Project Manager opinion: {row['pm_opinion']} (GCC 42.6)"
    else:
        part = f"new rates quoted in {row['quotation_reference']} because {CAUSES[row['cause']]} (GCC 42.6)"
    return (
        f"{row['reference']} {row['variation']}: {part}; "
        f"{row['quantity']} {row['unit']} x {row['rate']} = {value} {row['currency']}"
    )


def _list_variation_rates(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM variation_rates WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_variation_rates(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM variation_rates WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_variation_rates(self, entry_id), "variation rate")


def _create_variation_rates(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        variation = _required(fields, "variation")
        basis = _basis(fields)
        refuse_duplicate_reference(_list_variation_rates(self, contract_id), reference)
        state, boq_item, pm_opinion, cause, quotation_reference, quantity, unit, rate, currency = basis
        history = f"{variation}: basis {state}, {quantity} {unit} x {rate} {currency}"
        return insert_entry(
            self.conn,
            "variation_rates",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                variation,
                state,
                boq_item,
                pm_opinion,
                cause,
                quotation_reference,
                str(quantity),
                unit,
                str(rate),
                currency,
                history,
            ),
        )


def _correct_variation_rates(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        basis = _basis(fields)
        reason = _reason(str(fields.get("reason") or ""))
        state, boq_item, pm_opinion, cause, quotation_reference, quantity, unit, rate, currency = basis
        history = (row["history"] + f"\ncorrected basis (was {row['basis_state']}): {reason}").strip()
        self.conn.execute(
            "UPDATE variation_rates SET basis_state=?, boq_item=?, pm_opinion=?, "
            "cause=?, quotation_reference=?, quantity=?, unit=?, rate=?, "
            "currency=?, history=? WHERE id=?",
            (
                state,
                boq_item,
                pm_opinion,
                cause,
                quotation_reference,
                str(quantity),
                unit,
                str(rate),
                currency,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


def _set_variation_rates_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "variation_rates", _get_variation_rates(self, entry_id), status, reason, "variation rate"
        )


def _variation_rates_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_variation_rates(self, contract_id) if r["status"] == "standing"]
    by_currency: dict[str, Decimal] = {}
    for row in rows:
        value = Decimal(row["quantity"]) * Decimal(row["rate"])
        by_currency[row["currency"]] = by_currency.get(row["currency"], Decimal(0)) + value
    return {
        "standing": len(rows),
        "boq_rate": sum(1 for r in rows if r["basis_state"] == "boq_rate"),
        "new_rates": sum(1 for r in rows if r["basis_state"] == "new_rates"),
        "value_by_currency": by_currency,
    }

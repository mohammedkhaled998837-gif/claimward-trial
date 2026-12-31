"""Variation rate build-up components (SPD GCC 42.6).

A new rate quoted for a Variation is built up from the resources
one unit of the work consumes: labour, material and plant.  Each
component is entered by the engineer — kind chosen explicitly,
description, quantity per unit of the variation work, its unit and
its unit rate — and its amount is quantity times unit rate, in
Decimal.  The build-up rate is the sum of the standing components,
split by kind; the difference between the entry's quoted rate and
the build-up rate is named, never hidden or forced to zero.  No
component quantity, price, overhead or profit percent is invented
or defaulted.  Correction and cancel/restore need a written reason
and history is preserved.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import positive_decimal_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "labour": "labour",
    "material": "material",
    "plant": "plant",
}


_required = required_field


_reason = reason_text
_positive = positive_decimal_field


def _component(fields: dict[str, Any]) -> tuple[str, str, Decimal, str, Decimal]:
    kind = str(fields.get("kind") or "").strip()
    if kind not in KINDS:
        raise ValueError(
            f"kind must be chosen explicitly as one of {sorted(KINDS)} "
            f"(got {kind!r}); the component kind is never guessed — "
            "refused, nothing stored"
        )
    description = _required(fields, "description")
    quantity = _positive(fields, "quantity_per_unit")
    unit = _required(fields, "unit")
    unit_rate = _positive(fields, "unit_rate")
    return kind, description, quantity, unit, unit_rate


def _entry(self: Store, entry_id: int) -> dict[str, Any]:
    row = self.conn.execute("SELECT * FROM variation_rates WHERE id=?", (entry_id,)).fetchone()
    if not row:
        raise ValueError("variation rate entry not found — nothing changed")
    return dict(row)


def _standing_entry(self: Store, entry_id: int) -> dict[str, Any]:
    row = _entry(self, entry_id)
    if row["status"] != "standing":
        raise ValueError(
            f"entry {row['reference']} is {row['status']}; its rate "
            "build-up cannot change while cancelled — nothing changed"
        )
    return row


def _list_rate_components(self: Store, entry_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM variation_rate_components WHERE entry_id=? ORDER BY kind, description, id",
            (entry_id,),
        )
    ]


def _get_rate_component(self: Store, component_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM variation_rate_components WHERE id=?", (component_id,)).fetchone()
    return dict(row) if row else None


def _check_duplicate(self: Store, entry_id: int, kind: str, description: str, exclude_id: int | None) -> None:
    for row in _list_rate_components(self, entry_id):
        if row["status"] != "standing" or row["id"] == exclude_id:
            continue
        if row["kind"] == kind and identity_key(row["description"]) == identity_key(description):
            raise ValueError(
                f"{kind} component {description} is already standing on "
                "this entry (case/space/invisible variants are one "
                "component) — same component twice refused, nothing stored"
            )


@archived_guard("variation_rate_entry", "create_rate_component")
def _create_rate_component(self: Store, entry_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        entry = _standing_entry(self, entry_id)
        kind, description, quantity, unit, unit_rate = _component(fields)
        _check_duplicate(self, entry_id, kind, description, None)
        history = f"{entry['reference']}: {kind} {description} {quantity} {unit} x {unit_rate}"
        return insert_entry(
            self.conn,
            "variation_rate_components",
            ("entry_id", "contract_id", "kind", "description", "quantity_per_unit", "unit", "unit_rate", "history"),
            (
                entry_id,
                entry["contract_id"],
                kind,
                description,
                str(quantity),
                unit,
                str(unit_rate),
                history,
            ),
        )


@archived_guard("rate_component", "correct_rate_component")
def _correct_rate_component(self: Store, component_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_rate_component(self, component_id)
        if not row:
            raise ValueError("rate component not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"component {row['description']} is {row['status']} — nothing changed")
        _standing_entry(self, row["entry_id"])
        kind, description, quantity, unit, unit_rate = _component(fields)
        reason = _reason(str(fields.get("reason") or ""))
        _check_duplicate(self, row["entry_id"], kind, description, component_id)
        history = (
            row["history"] + f"\ncorrected {kind} {description} {quantity} {unit} x {unit_rate} "
            f"(was {row['kind']} {row['description']} {row['quantity_per_unit']} "
            f"{row['unit']} x {row['unit_rate']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "variation_rate_components",
            ("kind", "description", "quantity_per_unit", "unit", "unit_rate", "history"),
            (kind, description, str(quantity), unit, str(unit_rate), history),
            component_id,
        )


@archived_guard("rate_component", "set_rate_component_status")
def _set_rate_component_status(self: Store, component_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_rate_component(self, component_id)
        if not row:
            raise ValueError("rate component not found — nothing changed")
        _standing_entry(self, row["entry_id"])
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"component {row['description']} is {row['status']}; it "
                f"cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            _check_duplicate(self, row["entry_id"], row["kind"], row["description"], component_id)
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "variation_rate_components", ("status", "history"), (status, history), component_id)


def component_amount(row: dict[str, Any]) -> Decimal:
    return Decimal(row["quantity_per_unit"]) * Decimal(row["unit_rate"])


def _rate_buildup_totals(self: Store, entry_id: int) -> dict[str, Any]:
    entry = _entry(self, entry_id)
    by_kind: dict[str, Decimal] = {kind: Decimal(0) for kind in KINDS}
    standing = 0
    for row in _list_rate_components(self, entry_id):
        if row["status"] != "standing":
            continue
        standing += 1
        by_kind[row["kind"]] += component_amount(row)
    buildup = sum(by_kind.values(), Decimal(0))
    quoted = Decimal(entry["rate"])
    quantity = Decimal(entry["quantity"])
    return {
        "standing": standing,
        "by_kind": by_kind,
        "buildup_rate": buildup,
        "quoted_rate": quoted,
        "difference": quoted - buildup,
        "value_at_buildup": quantity * buildup,
        "quoted_value": quantity * quoted,
        "currency": entry["currency"],
        "unit": entry["unit"],
    }

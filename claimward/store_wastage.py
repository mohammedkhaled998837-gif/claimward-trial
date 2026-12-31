"""Material wastage reconciliation: theoretical vs actual usage.

For each material on a BOQ item over a period the engineer writes
the theoretical quantity (from the measured work and the mix or
consumption rate), the actual quantity issued or used, the wastage
allowance percent the estimate carries, and the unit price.  The
program invents no allowance and no price: a blank allowance or
price is refused by name.  Allowed quantity is theoretical times
one plus the allowance; actual beyond that is excess wastage, named
and valued at the written unit price in Decimal.  Actual at or
under the allowed quantity is within allowance.
"""

from __future__ import annotations

from decimal import Decimal, localcontext
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "material",
    "boq_code",
    "unit",
    "period_from",
    "period_to",
    "theoretical_qty",
    "actual_qty",
    "allowance_pct",
    "unit_price",
)


def _qty(fields: dict[str, Any], name: str, *, positive: bool = False) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — write it as recorded; refused, nothing stored")
    value = parse_decimal(raw, name)
    if value < ZERO or (positive and value == ZERO):
        kind = "positive" if positive else "zero or more"
        raise ValueError(f"{name} {value} must be {kind} — refused, nothing stored")
    return value


def _decorate(row: dict[str, Any]) -> dict[str, Any]:
    theoretical = Decimal(row["theoretical_qty"])
    actual = Decimal(row["actual_qty"])
    allowance = Decimal(row["allowance_pct"])
    price = Decimal(row["unit_price"])
    # Precision sized to the written operands: a tiny theoretical
    # quantity against a huge actual one gives a variance percent
    # with more digits than the default context, and quantizing it
    # there raises InvalidOperation on a record already stored.
    digits = sum(len(v.as_tuple().digits) for v in (theoretical, actual, allowance, price))
    spread = actual.adjusted() - theoretical.adjusted() if actual else 0
    with localcontext() as ctx:
        ctx.prec = max(50, digits + max(0, spread) + 10)
        row["allowed_qty"] = theoretical * (1 + allowance / 100)
        row["variance_qty"] = actual - theoretical
        row["variance_pct"] = ((actual - theoretical) / theoretical * 100).quantize(Decimal("0.01"))
        row["excess_qty"] = max(ZERO, actual - row["allowed_qty"])
        row["excess_value"] = row["excess_qty"] * price
    row["verdict"] = "over" if row["excess_qty"] > ZERO else "within"
    return row


def _list_wastage(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _decorate(dict(r))
        for r in self.conn.execute(
            "SELECT * FROM wastage_records WHERE contract_id=? ORDER BY period_from, id",
            (contract_id,),
        )
    ]


def _get_wastage(self: Store, record_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM wastage_records WHERE id=?", (record_id,)).fetchone()
    return _decorate(dict(row)) if row else None


@archived_guard("contract", "create_wastage")
def _create_wastage(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        material = _required(fields, "material")
        boq_code = _required(fields, "boq_code")
        unit = _required(fields, "unit")
        period_from = parse_date(_required(fields, "period_from"), "period_from")
        period_to = parse_date(_required(fields, "period_to"), "period_to")
        if period_to < period_from:
            raise ValueError(f"period_to {period_to} is before period_from {period_from} — refused, nothing stored")
        codes = {str(item["code"]) for item in self.list_items(contract_id)}
        if boq_code not in codes:
            raise ValueError(
                f"BOQ item {boq_code} is not in this contract's bill of quantities — refused, nothing stored"
            )
        theoretical = _qty(fields, "theoretical_qty", positive=True)
        actual = _qty(fields, "actual_qty")
        allowance = _qty(fields, "allowance_pct")
        price = _qty(fields, "unit_price")
        for row in _list_wastage(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"wastage record {reference} is the same record as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one record) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "wastage_records",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                material,
                boq_code,
                unit,
                period_from,
                period_to,
                str(theoretical),
                str(actual),
                str(allowance),
                str(price),
                f"recorded {reference} {material} item {boq_code} "
                f"theoretical {theoretical} actual {actual} {unit} "
                f"allowance {allowance}% price {price}",
            ),
        )


@archived_guard("wastage", "correct_wastage")
def _correct_wastage(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_wastage(self, record_id)
        if not row:
            raise ValueError("wastage record not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"wastage record {row['reference']} is {row['status']}; it cannot be corrected")
        actual = _qty(fields, "actual_qty")
        history = (
            row["history"] + f"\nactual corrected {row['actual_qty']} -> {actual} {row['unit']}: {reason}"
        ).strip()
        update_entry(self.conn, "wastage_records", ("actual_qty", "history"), (str(actual), history), record_id)


@archived_guard("wastage", "set_wastage_status")
def _set_wastage_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_wastage(self, record_id)
        if not row:
            raise ValueError("wastage record not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"wastage record {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "wastage_records", ("status", "history"), (status, history), record_id)


def _wastage_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "over": 0,
        "within": 0,
        "cancelled": 0,
        "over_refs": [],
        "excess_value": ZERO,
        "by_item": {},
    }
    for row in _list_wastage(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        bucket = totals["by_item"].setdefault(row["boq_code"], {"standing": 0, "over": 0})
        bucket["standing"] += 1
        if row["verdict"] == "over":
            totals["over"] += 1
            totals["over_refs"].append(row["reference"])
            bucket["over"] += 1
        else:
            totals["within"] += 1
        totals["excess_value"] += row["excess_value"]
    return totals

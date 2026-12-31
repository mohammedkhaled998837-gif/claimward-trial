"""BOQ tender rate against the actual unit cost the engineer writes.

For each bill item the engineer records the actual unit cost from
his own cost records, as of a date he writes.  The program invents
no cost: a blank actual cost is refused by name, and an item with
no standing record is named not recorded, never treated as zero.
Variance per unit is the tender rate minus the actual cost, the
margin percent is that variance over the tender rate, and the
measured quantity is the latest claim cumulative for the item, so
the margin on measured work follows the quantities already
claimed.  All money is Decimal end to end, stored as TEXT.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "boq_code",
    "actual_unit_cost",
    "as_of",
    "note",
)


def _actual_cost(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("actual_unit_cost") or "").strip()
    if not raw:
        raise ValueError("actual_unit_cost is required — write it from your cost records; refused, nothing stored")
    value = parse_decimal(raw, "actual_unit_cost")
    if value < ZERO:
        raise ValueError(f"actual_unit_cost {value} is negative — refused, nothing stored")
    return value


def _records(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM rate_variances WHERE contract_id=? ORDER BY boq_code, id",
            (contract_id,),
        )
    ]


def _get_rate_variance_record(self: Store, record_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM rate_variances WHERE id=?", (record_id,)).fetchone()
    return dict(row) if row else None


def _latest_measured(self: Store, contract_id: int) -> dict[int, Decimal]:
    latest: dict[int, tuple[int, int, Decimal]] = {}
    for r in self.conn.execute(
        "SELECT cl.item_id, c.number, c.version, cl.cum_qty FROM claim_lines cl "
        "JOIN claims c ON c.id = cl.claim_id WHERE c.contract_id=?",
        (contract_id,),
    ):
        candidate = (r["number"], r["version"], Decimal(r["cum_qty"]))
        if r["item_id"] not in latest or candidate[:2] > latest[r["item_id"]][:2]:
            latest[r["item_id"]] = candidate
    return {item_id: value[2] for item_id, value in latest.items()}


def _rate_variance(self: Store, contract_id: int) -> list[dict[str, Any]]:
    """One row per BOQ item: tender rate vs recorded actual cost."""
    records = _records(self, contract_id)
    standing = {identity_key(r["boq_code"]): r for r in records if r["status"] == "standing"}
    cancelled = {identity_key(r["boq_code"]): r for r in records if r["status"] != "standing"}
    measured = _latest_measured(self, contract_id)
    rows = []
    for item in self.list_items(contract_id):
        tender = Decimal(item["rate"])
        record = standing.get(identity_key(item["code"]))
        withdrawn = None if record else cancelled.get(identity_key(item["code"]))
        qty = measured.get(item["id"])
        row: dict[str, Any] = {
            "code": item["code"],
            "description": item["description"],
            "unit": item["unit"],
            "boq_qty": Decimal(item["boq_qty"]),
            "tender_rate": tender,
            "record_id": record["id"] if record else (withdrawn["id"] if withdrawn else None),
            "record_status": record["status"] if record else (withdrawn["status"] if withdrawn else ""),
            "actual_unit_cost": Decimal(record["actual_unit_cost"]) if record else None,
            "as_of": record["as_of"] if record else "",
            "note": record["note"] if record else "",
            "history": record["history"] if record else (withdrawn["history"] if withdrawn else ""),
            "measured_qty": qty,
            "variance_per_unit": None,
            "margin_percent": None,
            "tender_value_measured": None,
            "actual_cost_measured": None,
            "margin_measured": None,
        }
        if record:
            actual = Decimal(record["actual_unit_cost"])
            variance = tender - actual
            row["variance_per_unit"] = variance
            row["margin_percent"] = (variance / tender * 100).quantize(Decimal("0.01")) if tender != ZERO else None
            if qty is not None:
                row["tender_value_measured"] = tender * qty
                row["actual_cost_measured"] = actual * qty
                row["margin_measured"] = variance * qty
        rows.append(row)
    return rows


def _rate_variance_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "recorded": 0,
        "not_recorded": 0,
        "losing": [],
        "tender_value_measured": ZERO,
        "actual_cost_measured": ZERO,
        "margin_measured": ZERO,
    }
    for row in _rate_variance(self, contract_id):
        if row["actual_unit_cost"] is None:
            totals["not_recorded"] += 1
            continue
        totals["recorded"] += 1
        if row["variance_per_unit"] is not None and row["variance_per_unit"] < ZERO:
            totals["losing"].append(row["code"])
        if row["margin_measured"] is not None:
            totals["tender_value_measured"] += row["tender_value_measured"]
            totals["actual_cost_measured"] += row["actual_cost_measured"]
            totals["margin_measured"] += row["margin_measured"]
    return totals


@archived_guard("contract", "create_rate_variance")
def _create_rate_variance(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        boq_code = _required(fields, "boq_code")
        actual = _actual_cost(fields)
        as_of = parse_date(_required(fields, "as_of"), "as_of")
        note = str(fields.get("note") or "").strip()
        too_long = name_too_long("note", note)
        if too_long:
            raise ValueError(too_long)
        items = {identity_key(item["code"]): item for item in self.list_items(contract_id)}
        item = items.get(identity_key(boq_code))
        if item is None:
            raise ValueError(
                f"BOQ item {boq_code} is not in this contract's bill of quantities — refused, nothing stored"
            )
        for record in _records(self, contract_id):
            if record["status"] == "standing" and identity_key(record["boq_code"]) == identity_key(boq_code):
                raise ValueError(
                    f"BOQ item {item['code']} already has a standing actual "
                    f"unit cost {record['actual_unit_cost']} as of "
                    f"{record['as_of']}; correct it with a reason instead "
                    "— refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "rate_variances",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                item["code"],
                str(actual),
                as_of,
                note,
                f"recorded actual unit cost {actual} for item {item['code']} "
                f"(tender rate {item['rate']}) as of {as_of}" + (f": {note}" if note else ""),
            ),
        )


@archived_guard("rate_variance", "correct_rate_variance")
def _correct_rate_variance(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        record = _get_rate_variance_record(self, record_id)
        if not record:
            raise ValueError("rate variance record not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if record["status"] != "standing":
            raise ValueError(
                f"actual cost record for item {record['boq_code']} is "
                f"{record['status']}; it cannot be corrected — nothing changed"
            )
        actual = _actual_cost(fields)
        history = (
            record["history"] + f"\nactual unit cost corrected {record['actual_unit_cost']} -> {actual}: {reason}"
        ).strip()
        update_entry(self.conn, "rate_variances", ("actual_unit_cost", "history"), (str(actual), history), record_id)


@archived_guard("rate_variance", "set_rate_variance_status")
def _set_rate_variance_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        record = _get_rate_variance_record(self, record_id)
        if not record:
            raise ValueError("rate variance record not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if record["status"] != allowed.get(status):
            raise ValueError(
                f"actual cost record for item {record['boq_code']} is "
                f"{record['status']}; it cannot move to {status} from "
                "there — nothing changed"
            )
        if status == "standing":
            for other in _records(self, record["contract_id"]):
                if (
                    other["id"] != record_id
                    and other["status"] == "standing"
                    and identity_key(other["boq_code"]) == identity_key(record["boq_code"])
                ):
                    raise ValueError(
                        f"BOQ item {record['boq_code']} already has a standing "
                        f"actual unit cost {other['actual_unit_cost']} as of "
                        f"{other['as_of']}; cancel it first — nothing changed"
                    )
        history = (record["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "rate_variances", ("status", "history"), (status, history), record_id)

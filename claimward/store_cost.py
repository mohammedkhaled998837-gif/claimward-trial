"""Cost position: actual cost, cost to complete, commitments.

Completes the cash-flow forecast page (GCC 43.1) in place: beside
forecast receipts vs certified net, the engineer records what the
work has actually cost, what finishing it is expected to cost, and
what is already committed (subcontract, purchase, other).  Every
figure is entered by the user as Decimal; no rate or margin is
invented.  Commitments are obligations already placed toward the
cost to complete as entered, so they are compared with the
remaining contract value and never added to cost to complete a
second time.  Remaining value = revised contract value (original
plus approved applied variations) minus cumulative certified gross.
A position in another currency is converted only at the standing
Contract exchange rate recorded for the pair (GCC 43.1); with none
recorded it is shown unconverted and named.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import from_jsonable
from .importing_table import parse_date
from .money import ZERO, Rounding, parse_decimal
from .store_archive_guard import archived_guard
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status

if TYPE_CHECKING:
    from .store import Store

MONEY_FIELDS = (
    "actual_cost",
    "cost_to_complete",
    "commitments_subcontract",
    "commitments_purchase",
    "commitments_other",
)


ENTRY_FIELDS = (
    "reference",
    "as_of_date",
    "currency",
    "actual_cost",
    "cost_to_complete",
    "commitments_subcontract",
    "commitments_purchase",
    "commitments_other",
)


def _validated(fields: dict[str, Any]) -> tuple[str, str, str, dict[str, Decimal]]:
    reference = str(fields.get("reference") or "").strip()
    if not reference:
        raise ValueError("reference is required — refused, nothing stored")
    too_long = name_too_long("reference", reference)
    if too_long:
        raise ValueError(too_long)
    raw_date = str(fields.get("as_of_date") or "").strip()
    if not raw_date:
        raise ValueError("as_of_date is required — refused, nothing stored")
    as_of_date = parse_date(raw_date, "as_of_date")
    currency = str(fields.get("currency") or "").strip()
    if not currency:
        raise ValueError("currency is required: name the position currency explicitly — refused, nothing stored")
    too_long = name_too_long("currency", currency)
    if too_long:
        raise ValueError(too_long)
    amounts: dict[str, Decimal] = {}
    for field in MONEY_FIELDS:
        raw = str(fields.get(field) or "").strip()
        if not raw:
            raise ValueError(f"{field} is required: enter the figure as known, 0 if none — refused, nothing stored")
        amount = parse_decimal(raw, field)
        if amount < 0:
            raise ValueError(f"{field} {amount} is negative — refused, nothing stored")
        amounts[field] = amount
    return reference, as_of_date, currency, amounts


def _list_cost_positions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM cost_positions WHERE contract_id=? ORDER BY as_of_date, id",
            (contract_id,),
        )
    ]


def _get_cost_position(self: Store, position_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM cost_positions WHERE id=?", (position_id,)).fetchone()
    return dict(row) if row else None


def _current_cost_position(self: Store, contract_id: int) -> dict[str, Any] | None:
    standing = [r for r in _list_cost_positions(self, contract_id) if r["status"] == "standing"]
    return standing[-1] if standing else None


@archived_guard("contract", "create_cost_position")
def _create_cost_position(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference, as_of_date, currency, amounts = _validated(fields)
        for row in _list_cost_positions(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"cost position {reference} is the same position as recorded "
                    f"{row['reference']} (case/space/invisible variants are one "
                    "position) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "cost_positions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                as_of_date,
                currency,
                str(amounts["actual_cost"]),
                str(amounts["cost_to_complete"]),
                str(amounts["commitments_subcontract"]),
                str(amounts["commitments_purchase"]),
                str(amounts["commitments_other"]),
                f"recorded {reference} {currency} as of {as_of_date}",
            ),
        )


@archived_guard("cost_position", "set_cost_position_status")
def _set_cost_position_status(self: Store, position_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "cost_positions",
            _get_cost_position(self, position_id),
            status,
            reason,
            "cost position",
            subject="cost position",
        )


def _certified_gross_cum(self: Store, contract_id: int) -> Decimal:
    row = self.conn.execute(
        "SELECT certified_snapshot_json FROM claims WHERE contract_id=? "
        "AND status='certified' AND certified_snapshot_json IS NOT NULL "
        "ORDER BY period_to DESC, id DESC LIMIT 1",
        (contract_id,),
    ).fetchone()
    if not row:
        return ZERO
    summary = from_jsonable(json.loads(row["certified_snapshot_json"])).get("summary", {})
    return Decimal(summary.get("gross_cum", ZERO))


def _cost_position_summary(self: Store, contract_id: int) -> dict[str, Any]:
    contract = self.get_contract(contract_id)
    revised = self.revised_contract_value(contract) if contract else ZERO
    certified = _certified_gross_cum(self, contract_id)
    summary: dict[str, Any] = {
        "current": _current_cost_position(self, contract_id),
        "revised_value": revised,
        "certified_gross": certified,
        "remaining_value": (
            Rounding(contract["rounding_rule"]).money(revised - certified) if contract else revised - certified
        ),
        "converted": True,
        "conversion_reference": "",
        "actual_cost": None,
        "cost_to_complete": None,
        "forecast_final_cost": None,
        "margin": None,
        "commitments_total": None,
        "commitments_headroom": None,
    }
    current = summary["current"]
    if current is None or contract is None:
        return summary
    rounding = Rounding(contract["rounding_rule"])
    amounts = {f: rounding.money(Decimal(current[f])) for f in MONEY_FIELDS}
    if " ".join(current["currency"].split()).casefold() != " ".join(contract["currency"].split()).casefold():
        try:
            converted: dict[str, Decimal] = {}
            reference = ""
            for field, amount in amounts.items():
                result = self.convert_contract_exchange(contract_id, current["currency"], contract["currency"], amount)
                converted[field] = rounding.money(Decimal(result["converted"]))
                reference = str(result["reference"])
            amounts = converted
            summary["conversion_reference"] = reference
        except ValueError:
            summary["converted"] = False
            summary.update(amounts)
            summary["forecast_final_cost"] = amounts["actual_cost"] + amounts["cost_to_complete"]
            summary["commitments_total"] = (
                amounts["commitments_subcontract"] + amounts["commitments_purchase"] + amounts["commitments_other"]
            )
            return summary
    commitments = amounts["commitments_subcontract"] + amounts["commitments_purchase"] + amounts["commitments_other"]
    summary.update(amounts)
    summary["forecast_final_cost"] = rounding.money(amounts["actual_cost"] + amounts["cost_to_complete"])
    summary["margin"] = rounding.money(revised - summary["forecast_final_cost"])
    summary["commitments_total"] = rounding.money(commitments)
    summary["commitments_headroom"] = rounding.money(summary["remaining_value"] - summary["commitments_total"])
    return summary

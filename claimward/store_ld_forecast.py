"""Delay damages exposure forecast from user-entered completion dates.

The engineer records forecast completion scenarios — a reference,
the forecast date and the basis it came from — and the program
prices the exposure before anything is deducted: delay days past
the revised completion date (the extensions register, else the
contract completion date), at the delay-damages rate and cap
recorded in the contract settings (GCC 51 as written in the
contract).  The program invents no forecast, no rate and no cap:
a blank reference or forecast date is refused by name, a contract
with no completion date recorded shows the exposure as not
recorded, and an early forecast is named early with zero delay.
Money is Decimal end to end.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .domain import delay_damages_cap, delay_damages_rate_per_day
from .importing_table import parse_date
from .money import ZERO
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = partial(required_field, check_length=False, recorded=True)


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "forecast_date",
    "basis",
)


def _context(self: Store, contract_id: int) -> dict[str, Any]:
    contract = self.get_contract(contract_id)
    if not contract:
        return {"revised_completion_date": "", "rate_per_day": ZERO, "cap": None}
    revised_value = self.revised_contract_value(contract)
    return {
        "revised_completion_date": self.revised_completion_date(contract_id),
        "rate_per_day": delay_damages_rate_per_day(contract, revised_value),
        "cap": delay_damages_cap(contract, revised_value),
    }


def _decorate(row: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    revised_raw = context["revised_completion_date"]
    row["revised_completion_date"] = revised_raw
    row["rate_per_day"] = context["rate_per_day"]
    row["cap"] = context["cap"]
    if not revised_raw:
        row["delay_days"] = None
        row["early_days"] = None
        row["raw_exposure"] = None
        row["exposure"] = None
        row["cap_headroom"] = None
        row["cap_reached"] = False
        return row
    delta = (date.fromisoformat(row["forecast_date"]) - date.fromisoformat(revised_raw)).days
    row["delay_days"] = max(delta, 0)
    row["early_days"] = max(-delta, 0)
    raw = Decimal(row["delay_days"]) * context["rate_per_day"]
    row["raw_exposure"] = raw
    cap = context["cap"]
    row["exposure"] = min(raw, cap) if cap is not None else raw
    row["cap_headroom"] = (cap - row["exposure"]) if cap is not None else None
    row["cap_reached"] = cap is not None and raw >= cap and row["delay_days"] > 0
    return row


def _list_ld_forecast(self: Store, contract_id: int) -> list[dict[str, Any]]:
    context = _context(self, contract_id)
    return [
        _decorate(dict(r), context)
        for r in self.conn.execute(
            "SELECT * FROM ld_forecasts WHERE contract_id=? ORDER BY forecast_date, id",
            (contract_id,),
        )
    ]


def _get_ld_forecast(self: Store, record_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM ld_forecasts WHERE id=?", (record_id,)).fetchone()
    if not row:
        return None
    record = dict(row)
    return _decorate(record, _context(self, record["contract_id"]))


def _check_reference_free(self: Store, contract_id: int, reference: str, exclude_id: int | None = None) -> None:
    for row in _list_ld_forecast(self, contract_id):
        if row["id"] == exclude_id or row["status"] != "standing":
            continue
        if row["reference"].casefold() == reference.casefold():
            raise ValueError(
                f"forecast {row['reference']} is already recorded standing — "
                "same reference twice refused, nothing stored; correct it instead"
            )


@archived_guard("contract", "create_ld_forecast")
def _create_ld_forecast(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        forecast_date = parse_date(_required(fields, "forecast_date"), "forecast_date")
        basis = str(fields.get("basis") or "").strip()
        _check_reference_free(self, contract_id, reference)
        return insert_entry(
            self.conn,
            "ld_forecasts",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                forecast_date,
                basis,
                f"recorded {reference} forecast {forecast_date}" + (f" basis {basis}" if basis else ""),
            ),
        )


@archived_guard("ld_forecast", "correct_ld_forecast")
def _correct_ld_forecast(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_ld_forecast(self, record_id)
        if not row:
            raise ValueError("delay damages forecast not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"forecast {row['reference']} is {row['status']}; it cannot be corrected")
        forecast_date = parse_date(_required(fields, "forecast_date"), "forecast_date")
        history = (row["history"] + f"\ncorrected forecast {row['forecast_date']} -> {forecast_date}: {reason}").strip()
        update_entry(self.conn, "ld_forecasts", ("forecast_date", "history"), (forecast_date, history), record_id)


@archived_guard("ld_forecast", "set_ld_forecast_status")
def _set_ld_forecast_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_ld_forecast(self, record_id)
        if not row:
            raise ValueError("delay damages forecast not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"forecast {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            _check_reference_free(self, row["contract_id"], row["reference"], exclude_id=record_id)
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "ld_forecasts", ("status", "history"), (status, history), record_id)


def _ld_forecast_totals(self: Store, contract_id: int) -> dict[str, Any]:
    context = _context(self, contract_id)
    totals: dict[str, Any] = {
        "standing": 0,
        "cancelled": 0,
        "revised_completion_date": context["revised_completion_date"],
        "rate_per_day": context["rate_per_day"],
        "cap": context["cap"],
        "worst_exposure": None,
        "worst_reference": None,
    }
    for row in _list_ld_forecast(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        if row["exposure"] is not None and (
            totals["worst_exposure"] is None or row["exposure"] > totals["worst_exposure"]
        ):
            totals["worst_exposure"] = row["exposure"]
            totals["worst_reference"] = row["reference"]
    return totals

"""Earned value by month: PV, EV and AC written by the user.

Earned Value Management is the PMI concept: for each month the
engineer writes the cumulative planned value (PV), earned value
(EV) and actual cost (AC) from the programme and the cost records.
The program invents no value and no budget: a blank PV, EV or AC is
refused by name.  Cost variance is EV minus AC, schedule variance
is EV minus PV, CPI is EV over AC and SPI is EV over PV, all in
Decimal.  A zero denominator makes the index undefined, named as
such — never zero and never infinite.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import TYPE_CHECKING, Any

from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_MONTH = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_INDEX = Decimal("0.0001")


ENTRY_FIELDS = (
    "month",
    "pv",
    "ev",
    "ac",
)


def _month(fields: dict[str, Any]) -> str:
    month = str(fields.get("month") or "").strip()
    match = _MONTH.match(month)
    if not match or match.group(1) == "0000":
        raise ValueError(f"month {month!r} must be written YYYY-MM — refused, nothing stored")
    return month


def _value(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — write it as recorded; refused, nothing stored")
    value = parse_decimal(raw, name)
    if value < ZERO:
        raise ValueError(f"{name} {value} must be zero or more — refused, nothing stored")
    return value


_reason = reason_text


def _index(numerator: Decimal, denominator: Decimal) -> Decimal | None:
    if denominator == ZERO:
        return None
    digits = len(numerator.as_tuple().digits) + len(denominator.as_tuple().digits)
    with localcontext() as ctx:
        ctx.prec = max(50, digits + 10)
        return (numerator / denominator).quantize(_INDEX, rounding=ROUND_HALF_UP)


def _decorate(row: dict[str, Any]) -> dict[str, Any]:
    pv = Decimal(row["pv"])
    ev = Decimal(row["ev"])
    ac = Decimal(row["ac"])
    row["cv"] = ev - ac
    row["sv"] = ev - pv
    row["cpi"] = _index(ev, ac)
    row["spi"] = _index(ev, pv)
    return row


def _list_earned_value(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _decorate(dict(r))
        for r in self.conn.execute(
            "SELECT * FROM earned_value_months WHERE contract_id=? ORDER BY month, id",
            (contract_id,),
        )
    ]


def _get_earned_value(self: Store, record_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM earned_value_months WHERE id=?", (record_id,)).fetchone()
    return _decorate(dict(row)) if row else None


@archived_guard("contract", "create_earned_value")
def _create_earned_value(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        month = _month(fields)
        pv = _value(fields, "pv")
        ev = _value(fields, "ev")
        ac = _value(fields, "ac")
        for row in _list_earned_value(self, contract_id):
            if row["month"] == month and row["status"] == "standing":
                raise ValueError(
                    f"earned value for {month} is already recorded standing — "
                    "same month twice refused, nothing stored; correct it instead"
                )
        return insert_entry(
            self.conn,
            "earned_value_months",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                month,
                str(pv),
                str(ev),
                str(ac),
                f"recorded {month} PV {pv} EV {ev} AC {ac}",
            ),
        )


@archived_guard("earned_value", "correct_earned_value")
def _correct_earned_value(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_earned_value(self, record_id)
        if not row:
            raise ValueError("earned value record not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"earned value {row['month']} is {row['status']}; it cannot be corrected")
        pv = _value(fields, "pv")
        ev = _value(fields, "ev")
        ac = _value(fields, "ac")
        history = (
            row["history"] + f"\ncorrected PV {row['pv']} -> {pv}, EV {row['ev']} -> {ev},"
            f" AC {row['ac']} -> {ac}: {reason}"
        ).strip()
        update_entry(
            self.conn,
            "earned_value_months",
            ("pv", "ev", "ac", "history"),
            (str(pv), str(ev), str(ac), history),
            record_id,
        )


@archived_guard("earned_value", "set_earned_value_status")
def _set_earned_value_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_earned_value(self, record_id)
        if not row:
            raise ValueError("earned value record not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"earned value {row['month']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            for other in _list_earned_value(self, row["contract_id"]):
                if other["id"] != record_id and other["month"] == row["month"] and other["status"] == "standing":
                    raise ValueError(
                        f"earned value for {row['month']} is already recorded "
                        "standing — restoring would count the month twice; "
                        "nothing changed"
                    )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "earned_value_months", ("status", "history"), (status, history), record_id)


def _earned_value_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "cancelled": 0,
        "latest_month": None,
        "latest_cv": None,
        "latest_sv": None,
        "latest_cpi": None,
        "latest_spi": None,
    }
    for row in _list_earned_value(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        totals["latest_month"] = row["month"]
        totals["latest_cv"] = row["cv"]
        totals["latest_sv"] = row["sv"]
        totals["latest_cpi"] = row["cpi"]
        totals["latest_spi"] = row["spi"]
    return totals

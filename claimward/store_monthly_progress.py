"""Monthly planned vs actual progress (SPD GCC 30.1-30.2).

The program submitted for the PM's approval (GCC 30.1) carries a
planned percent complete for each month; an update shows actual
progress (GCC 30.2).  The engineer writes the cumulative planned
percent for each month exactly as the program states it — no
curve shape is imposed and no percent is defaulted.  Actual is
derived, never typed: the cumulative certified gross of the
latest certified claim whose period ends by that month end,
against the revised contract value (original plus approved
applied variations).  A month with no certified claim yet shows
certified 0 named as such.  Variance is actual minus planned in
percentage points and certified minus planned value in money,
Decimal end to end.  Correct, cancel and restore run from the
screen with a reason and the history kept.
"""

from __future__ import annotations

import calendar
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, Any

from .domain import from_jsonable
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text
from .store_register import update_entry

if TYPE_CHECKING:
    from .store import Store

_MONTH = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_CENT = Decimal("0.01")


def _month(fields: dict[str, Any]) -> str:
    raw = str(fields.get("month") or "").strip()
    if not raw:
        raise ValueError("month is required: write the program month as YYYY-MM — refused, nothing stored")
    if not _MONTH.match(raw) or int(raw[:4]) < 1:
        raise ValueError(f"month {raw} is not a program month YYYY-MM — refused, nothing stored")
    return raw


def _planned(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("planned_percent") or "").strip()
    if not raw:
        raise ValueError(
            "planned_percent is required: write the cumulative planned "
            "percent from the program explicitly, 0 if none — refused, nothing stored"
        )
    value = parse_decimal(raw, "planned_percent")
    if value < 0 or value > 100:
        raise ValueError(f"planned_percent {value} is outside 0-100 percent — refused, nothing stored")
    return value


_reason = reason_text


def _month_end(month: str) -> str:
    year, mon = int(month[:4]), int(month[5:7])
    return f"{month}-{calendar.monthrange(year, mon)[1]:02d}"


def _certified_by(self: Store, contract_id: int, month_end: str) -> Decimal:
    row = self.conn.execute(
        "SELECT certified_snapshot_json FROM claims WHERE contract_id=? "
        "AND status='certified' AND certified_snapshot_json IS NOT NULL "
        "AND period_to<=? ORDER BY period_to DESC, id DESC LIMIT 1",
        (contract_id, month_end),
    ).fetchone()
    if not row:
        return ZERO
    summary = from_jsonable(json.loads(row["certified_snapshot_json"])).get("summary", {})
    return Decimal(summary.get("gross_cum", ZERO))


def _list_monthly_progress(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM monthly_progress WHERE contract_id=? ORDER BY month, id",
            (contract_id,),
        )
    ]


def _get_monthly_progress(self: Store, progress_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM monthly_progress WHERE id=?", (progress_id,)).fetchone()
    return dict(row) if row else None


def _monthly_progress(self: Store, contract_id: int) -> list[dict[str, Any]]:
    """Every recorded month with planned/actual/variance derived."""
    contract = self.get_contract(contract_id)
    revised = self.revised_contract_value(contract) if contract else ZERO
    rows = []
    for row in _list_monthly_progress(self, contract_id):
        planned = Decimal(row["planned_percent"])
        planned_value = revised * planned / Decimal(100)
        certified = _certified_by(self, contract_id, _month_end(row["month"]))
        actual = (certified * Decimal(100) / revised).quantize(_CENT, rounding=ROUND_HALF_UP) if revised > 0 else None
        rows.append(
            {
                **row,
                "planned_percent_value": planned,
                "planned_value": planned_value,
                "certified_value": certified,
                "actual_percent": actual,
                "variance_points": (actual - planned).quantize(_CENT, rounding=ROUND_HALF_UP)
                if actual is not None
                else None,
                "variance_value": certified - planned_value,
                "revised_value": revised,
            }
        )
    return rows


@archived_guard("contract", "create_monthly_progress")
def _create_monthly_progress(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        month = _month(fields)
        planned = _planned(fields)
        for row in _list_monthly_progress(self, contract_id):
            if row["month"] == month and row["status"] == "standing":
                raise ValueError(
                    f"month {month} already stands at planned {row['planned_percent']}%; "
                    "correct that month instead of recording it twice — refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO monthly_progress (contract_id, month, planned_percent, history) VALUES (?,?,?,?)",
            (contract_id, month, str(planned), f"recorded {month} planned {planned}% cumulative"),
        )
        self.conn.commit()
        return cur.lastrowid


@archived_guard("monthly_progress", "correct_monthly_progress")
def _correct_monthly_progress(self: Store, progress_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_monthly_progress(self, progress_id)
        if not row:
            raise ValueError("progress month not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"month {row['month']} is {row['status']} — nothing changed")
        planned = _planned(fields)
        reason = _reason(fields.get("reason"))
        history = (row["history"] + f"\ncorrected planned {row['planned_percent']}% -> {planned}%: {reason}").strip()
        update_entry(
            self.conn, "monthly_progress", ("planned_percent", "history"), (str(planned), history), progress_id
        )


@archived_guard("monthly_progress", "set_monthly_progress_status")
def _set_monthly_progress_status(self: Store, progress_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_monthly_progress(self, progress_id)
        if not row:
            raise ValueError("progress month not found — nothing changed")
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"month {row['month']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            for other in _list_monthly_progress(self, row["contract_id"]):
                if other["id"] != progress_id and other["month"] == row["month"] and other["status"] == "standing":
                    raise ValueError(
                        f"month {row['month']} already stands recorded; restoring this one "
                        "would count the month twice — refused, nothing changed"
                    )
        history = (row["history"] + f"\n{status}: {_reason(reason)}").strip()
        update_entry(self.conn, "monthly_progress", ("status", "history"), (status, history), progress_id)

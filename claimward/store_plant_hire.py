"""Plant/equipment hire register: on/off hire, idle days, cost.

Rates are the user's hire-agreement figures, written on each
record; no published rate exists and none is invented. Hire
days count both the on-hire and off-hire dates. A machine
still on hire is costed to the statement date (as_of) the user
writes. Idle days are recorded by the user and must fit inside
the hire period; working days are hire days minus idle days.
Cost = working x daily rate + idle x idle daily rate, Decimal.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import required_field
from .store_identity import identity_key, reason_too_long
from .store_register import update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


def _number(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — write the rate from the hire agreement; refused, nothing stored")
    return parse_decimal(raw, name)


def _date(fields: dict[str, Any], name: str) -> date:
    raw = _required(fields, name)
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValueError(f"{name} {raw} is not a YYYY-MM-DD date — refused, nothing stored") from None


def _entry(fields: dict[str, Any]) -> tuple[Any, ...]:
    plant_name = _required(fields, "plant_name")
    hirer = _required(fields, "hirer")
    on_hire = _date(fields, "on_hire")
    off_raw = str(fields.get("off_hire") or "").strip()
    off_hire = _date(fields, "off_hire") if off_raw else None
    as_of = _date(fields, "as_of")
    end = off_hire or as_of
    if end < on_hire:
        label = "off_hire" if off_hire else "as_of"
        raise ValueError(
            f"{label} {end} is before on_hire {on_hire} — a machine cannot come off hire "
            "before it goes on; refused, nothing stored"
        )
    hire_days = (end - on_hire).days + 1
    idle_days = _number(fields, "idle_days")
    if idle_days < ZERO or idle_days > hire_days:
        raise ValueError(
            f"idle_days {idle_days} does not fit inside the {hire_days} hire days — refused, nothing stored"
        )
    daily_rate = _number(fields, "daily_rate")
    idle_rate = _number(fields, "idle_daily_rate")
    if daily_rate < ZERO or idle_rate < ZERO:
        raise ValueError("daily_rate and idle_daily_rate cannot be negative — refused, nothing stored")
    return (
        plant_name,
        hirer,
        on_hire.isoformat(),
        off_hire.isoformat() if off_hire else "",
        as_of.isoformat(),
        str(idle_days),
        str(daily_rate),
        str(idle_rate),
    )


def plant_hire_position(row: dict[str, Any]) -> dict[str, Any]:
    on_hire = date.fromisoformat(row["on_hire"])
    end = date.fromisoformat(row["off_hire"] or row["as_of"])
    hire_days = (end - on_hire).days + 1
    idle_days = Decimal(row["idle_days"])
    working_days = Decimal(hire_days) - idle_days
    cost = (working_days * Decimal(row["daily_rate"]) + idle_days * Decimal(row["idle_daily_rate"])).quantize(
        Decimal("0.01")
    )
    return {
        "hire_days": hire_days,
        "working_days": working_days,
        "idle_days": idle_days,
        "cost": cost,
        "on_hire_now": not row["off_hire"],
    }


def _list_plant_hire(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM plant_hire WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_plant_hire(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM plant_hire WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_plant_hire")
def _create_plant_hire(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        entry = _entry(fields)
        for row in _list_plant_hire(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"plant hire {reference} is the same record as {row['reference']} — "
                    "same reference twice refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO plant_hire (contract_id, reference, plant_name, hirer, on_hire, "
            "off_hire, as_of, idle_days, daily_rate, idle_daily_rate, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, *entry, "recorded"),
        )
        self.conn.commit()
        return cur.lastrowid


@archived_guard("plant_hire", "correct_plant_hire")
def _correct_plant_hire(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_plant_hire(self, entry_id)
        if not row:
            raise ValueError("plant hire record not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"plant hire {row['reference']} is {row['status']} — nothing changed")
        entry = _entry(fields)
        reason = str(fields.get("reason") or "").strip()
        if not reason:
            raise ValueError("reason is required — nothing changed")
        too_long = reason_too_long("reason", reason)
        if too_long:
            raise ValueError(too_long)
        history = (
            row["history"] + f"\ncorrected (was on {row['on_hire']}, off {row['off_hire'] or 'on hire'}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE plant_hire SET plant_name=?, hirer=?, on_hire=?, off_hire=?, as_of=?, "
            "idle_days=?, daily_rate=?, idle_daily_rate=?, history=? WHERE id=?",
            (*entry, history, entry_id),
        )
        self.conn.commit()


@archived_guard("plant_hire", "set_plant_hire_status")
def _set_plant_hire_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_plant_hire(self, entry_id)
        if not row:
            raise ValueError("plant hire record not found — nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("reason is required — nothing changed")
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"plant hire {row['reference']} is {row['status']}; it cannot move to {status} — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "plant_hire", ("status", "history"), (status, history), entry_id)


def _plant_hire_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_plant_hire(self, contract_id) if r["status"] == "standing"]
    totals: dict[str, Any] = {
        "standing": len(rows),
        "on_hire_now": 0,
        "hire_days": 0,
        "working_days": ZERO,
        "idle_days": ZERO,
        "cost": ZERO,
    }
    for row in rows:
        pos = plant_hire_position(row)
        totals["on_hire_now"] += 1 if pos["on_hire_now"] else 0
        totals["hire_days"] += pos["hire_days"]
        totals["working_days"] += pos["working_days"]
        totals["idle_days"] += pos["idle_days"]
        totals["cost"] += pos["cost"]
    totals["cost"] = totals["cost"].quantize(Decimal("0.01"))
    return totals

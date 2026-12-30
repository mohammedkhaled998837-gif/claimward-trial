"""Funeral arrangements register (SPD GCC 9.4.13).

The Contractor shall be responsible, to the extent required by
local regulations, for making any funeral arrangements for any
of its local employees who may die while engaged upon the Works
(GCC 9.4.13).

Each entry is one local employee who died while engaged upon
the Works: the employee, personnel group, death date and place
are recorded as typed, and the local regulations checked are
recorded as typed (no regulation is invented).  The requirement
state and the arrangement state are each chosen explicitly with
no default.  A made arrangement names its date (never before
the death date), who arranged it and where, with an optional
Decimal cost and named currency as a pair; a not-yet
arrangement carries none of those and, when the local
regulations require it, is named against GCC 9.4.13.  A second
standing entry for the same employee and death date is refused
so nobody is counted twice.  Correction and cancel/restore
need a written reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_identity import identity_key
from .store_register import set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

REQUIREMENT_STATES = {
    "required": "Required by local regulations — مطلوبة باللوائح المحلية",
    "not_required": "Not required by local regulations — مش مطلوبة باللوائح المحلية",
}

ARRANGEMENT_STATES = {
    "made": "Arrangements made — اتعملت الترتيبات",
    "not_yet": "Not yet made — لسه ما اتعملتش",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_date = date_field


_choice = partial(choice_field, style="dict_never_guessed")


def _arrangement(fields: dict[str, Any], death_date: str) -> dict[str, str]:
    state = _choice(fields, "arrangement_state", ARRANGEMENT_STATES)
    arranged_date = _date(fields, "arrangement_date", required=False)
    arranger = _optional(fields, "arranger")
    place = _optional(fields, "arrangement_place")
    cost_raw = str(fields.get("cost_amount") or "").strip()
    currency = _optional(fields, "currency")
    if state == "made":
        if not arranged_date or not arranger or not place:
            raise ValueError(
                "arrangement_date, arranger and arrangement_place are "
                "required for arrangements made (GCC 9.4.13) — "
                "refused, nothing stored"
            )
        if date.fromisoformat(arranged_date) < date.fromisoformat(death_date):
            raise ValueError(
                f"arrangement_date {arranged_date} is before death_date {death_date} — refused, nothing stored"
            )
        if bool(cost_raw) != bool(currency):
            raise ValueError("cost_amount and currency are recorded together or not at all — refused, nothing stored")
        cost_text = ""
        if cost_raw:
            cost = parse_decimal(cost_raw, "cost_amount")
            if cost < 0:
                raise ValueError(f"cost_amount {format(cost, 'f')} must not be below zero — refused, nothing stored")
            cost_text = format(cost.normalize(), "f") if cost == cost.to_integral() else format(cost, "f")
    else:
        if arranged_date or arranger or place or cost_raw or currency:
            raise ValueError(
                "arrangement_date/arranger/arrangement_place/"
                "cost_amount/currency named but the arrangements are "
                "not_yet made — refused, nothing stored"
            )
        cost_text = ""
    return {
        "arrangement_state": state,
        "arrangement_date": arranged_date,
        "arranger": arranger,
        "arrangement_place": place,
        "cost_amount": cost_text,
        "currency": currency,
    }


def funeral_arrangements_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["arrangement_state"] == "made":
        cost = ""
        if row["cost_amount"]:
            cost = f" at {row['currency']} {format(Decimal(row['cost_amount']), 'f')}"
        return (
            f"{row['reference']} {row['employee_name']}: funeral "
            f"arrangements made {row['arrangement_date']} by "
            f"{row['arranger']} at {row['arrangement_place']}{cost}"
        )
    if row["requirement_state"] == "required":
        return (
            f"{row['reference']} {row['employee_name']}: funeral "
            "arrangements not yet made (GCC 9.4.13 makes the "
            "Contractor responsible, to the extent required by "
            "local regulations, for a local employee who died "
            "while engaged upon the Works)"
        )
    return (
        f"{row['reference']} {row['employee_name']}: funeral "
        "arrangements not yet made, and not required by the local "
        "regulations recorded"
    )


def _list_funeral_arrangements(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM funeral_arrangements WHERE contract_id=? ORDER BY death_date, reference, id",
            (contract_id,),
        )
    ]


def _get_funeral_arrangements(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM funeral_arrangements WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_funeral_arrangements(self, entry_id), "funeral arrangements")


def _create_funeral_arrangements(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        employee_name = _required(fields, "employee_name")
        personnel_group = _required(fields, "personnel_group")
        death_date = _date(fields, "death_date")
        death_place = _required(fields, "death_place")
        local_regulations = _required(fields, "local_regulations")
        requirement_state = _choice(fields, "requirement_state", REQUIREMENT_STATES)
        values = _arrangement(fields, death_date)
        for row in _list_funeral_arrangements(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants "
                    "are one entry) — same reference twice refused, "
                    "nothing stored"
                )
            if (
                row["status"] == "standing"
                and identity_key(row["employee_name"]) == identity_key(employee_name)
                and row["death_date"] == death_date
            ):
                raise ValueError(
                    f"{employee_name} who died {death_date} is already "
                    f"recorded as {row['reference']} — the same person "
                    "twice refused, nothing stored"
                )
        columns = [
            "contract_id",
            "reference",
            "employee_name",
            "personnel_group",
            "death_date",
            "death_place",
            "local_regulations",
            "requirement_state",
            *values.keys(),
            "history",
        ]
        history = (
            f"{employee_name} ({personnel_group}) died {death_date} "
            f"at {death_place}; requirement {requirement_state}; "
            f"arrangements {values['arrangement_state']}"
            + (f" {values['currency']} {values['cost_amount']}" if values["cost_amount"] else "")
        )
        cur = self.conn.execute(
            f"INSERT INTO funeral_arrangements ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            (
                contract_id,
                reference,
                employee_name,
                personnel_group,
                death_date,
                death_place,
                local_regulations,
                requirement_state,
                *values.values(),
                history,
            ),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_funeral_arrangements(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        values = _arrangement(fields, row["death_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected arrangements (was {row['arrangement_state']}"
            + (f" {row['currency']} {row['cost_amount']}" if row["cost_amount"] else "")
            + f"): {reason}"
        ).strip()
        assignments = ", ".join(f"{name}=?" for name in values)
        self.conn.execute(
            f"UPDATE funeral_arrangements SET {assignments}, history=? WHERE id=?",
            (*values.values(), history, entry_id),
        )
        self.conn.commit()


def _set_funeral_arrangements_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "funeral_arrangements",
            _get_funeral_arrangements(self, entry_id),
            status,
            reason,
            "funeral arrangements",
        )


def _funeral_arrangements_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_funeral_arrangements(self, contract_id) if r["status"] == "standing"]
    costs: dict[str, Decimal] = {}
    for row in rows:
        if row["cost_amount"]:
            costs[row["currency"]] = costs.get(row["currency"], Decimal(0)) + Decimal(row["cost_amount"])
    return {
        "standing": len(rows),
        "made": sum(1 for r in rows if r["arrangement_state"] == "made"),
        "not_yet": sum(1 for r in rows if r["arrangement_state"] == "not_yet"),
        "required_not_yet": sum(
            1 for r in rows if r["arrangement_state"] == "not_yet" and r["requirement_state"] == "required"
        ),
        "costs": costs,
    }

"""Environment protection register (SPD GCC 18.3).

The Contractor shall take all necessary measures to protect
the environment (both on and off the Site) and limit damage
and nuisance to people and property resulting from pollution,
noise and other results of the Contractor's operations.
Emissions, surface discharges, effluent and any other
pollutants from the Contractor's activities shall exceed
neither the values indicated in the Specification, nor those
prescribed by applicable laws.  In the event of damage to
the environment, property and/or nuisance to people, on or
off Site, the Contractor shall agree with the Project
Manager the appropriate actions and time scale to remedy, as
practicable, the damaged environment to its former
condition, and implement such remedies at its cost to the
satisfaction of the Project Manager (GCC 18.3).

Each entry records the kind and whether it is on or off the
Site, both chosen explicitly and never defaulted.  A
measurement is recorded whole or not at all: measured value,
limit value, unit and the limit basis (Specification or
applicable law) together, or all blank meaning not measured
and no judgement invented.  An exceedance is measured
strictly above the limit.  The remedy agreement with the
Project Manager and its completion to the Project Manager's
satisfaction are recorded facts with dates.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "emission": "emission",
    "surface_discharge": "surface discharge",
    "effluent": "effluent",
    "other_pollutant": "other pollutant",
    "damage_nuisance": "damage or nuisance",
}

LOCATIONS = {
    "on_site": "on Site",
    "off_site": "off Site",
}

LIMIT_BASES = {
    "specification": "Specification value",
    "applicable_law": "applicable law value",
}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "location",
    "observed_date",
    "description",
    "measured_value",
    "limit_value",
    "unit",
    "limit_basis",
)


def _measurement(fields: dict[str, Any]) -> tuple[str | None, str | None, str | None, str | None]:
    raw = {k: str(fields.get(k) or "").strip() for k in ("measured_value", "limit_value", "unit", "limit_basis")}
    if not any(raw.values()):
        return None, None, None, None
    if not all(raw.values()):
        missing = [k for k, v in raw.items() if not v]
        raise ValueError(
            f"measurement is recorded whole or not at all; missing {missing} — "
            "a partial measurement would invent the rest, refused, nothing stored"
        )
    measured = parse_decimal(raw["measured_value"], "measured_value")
    limit = parse_decimal(raw["limit_value"], "limit_value")
    for name, value in (("measured_value", measured), ("limit_value", limit)):
        if value < 0:
            raise ValueError(f"{name} {value} is negative — refused, nothing stored")
    unit = _required(fields, "unit")
    basis = _choice(fields, "limit_basis", LIMIT_BASES)
    return str(measured), str(limit), unit, basis


def _list_environment(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "environment_entries", contract_id, "observed_date")


def _get_environment(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "environment_entries", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_environment(self, entry_id), "environment")


@archived_guard("contract", "create_environment")
def _create_environment(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        location = _choice(fields, "location", LOCATIONS)
        observed = _date(fields, "observed_date")
        description = _required(fields, "description")
        measured, limit, unit, basis = _measurement(fields)
        refuse_duplicate_reference(_list_environment(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "environment_entries",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                location,
                observed,
                description,
                measured,
                limit,
                unit,
                basis,
                f"{kind} {location} observed {observed}: {description}",
            ),
        )


@archived_guard("environment", "agree_environment_remedy")
def _agree_environment_remedy(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["agreed_actions"]:
            raise ValueError(
                f"entry {row['reference']} already has a remedy agreed with the "
                "Project Manager; withdraw that agreement with a reason before "
                "agreeing another — nothing changed"
            )
        actions = _required(fields, "agreed_actions")
        due = _date(fields, "remedy_due_date")
        if due < row["observed_date"]:
            raise ValueError(
                f"remedy due date {due} is before the observed date {row['observed_date']} — refused, nothing changed"
            )
        history = (row["history"] + f"\nremedy agreed with PM, due {due}: {actions}").strip()
        update_entry(
            self.conn,
            "environment_entries",
            ("agreed_actions", "remedy_due_date", "history"),
            (actions, due, history),
            entry_id,
        )


@archived_guard("environment", "complete_environment_remedy")
def _complete_environment_remedy(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if not row["agreed_actions"]:
            raise ValueError(
                f"entry {row['reference']} has no remedy agreed with the Project "
                "Manager yet (GCC 18.3) — agree the actions and time scale "
                "first, nothing changed"
            )
        if row["remedy_date"]:
            raise ValueError(
                f"entry {row['reference']} remedy was already completed on "
                f"{row['remedy_date']}; withdraw that completion with a reason "
                "before recording another — nothing changed"
            )
        satisfied = str(fields.get("pm_satisfied") or "").strip()
        if satisfied != "yes":
            raise ValueError(
                "remedy is implemented to the satisfaction of the Project Manager "
                "(GCC 18.3); pm_satisfied must be chosen explicitly as yes — "
                "refused, nothing changed"
            )
        remedy_date = _date(fields, "remedy_date")
        if remedy_date < row["observed_date"]:
            raise ValueError(
                f"remedy date {remedy_date} is before the observed date "
                f"{row['observed_date']} — refused, nothing changed"
            )
        history = (row["history"] + f"\nremedy implemented {remedy_date} to PM satisfaction").strip()
        update_entry(self.conn, "environment_entries", ("remedy_date", "history"), (remedy_date, history), entry_id)


@archived_guard("environment", "withdraw_environment_agreement")
def _withdraw_environment_agreement(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_environment(self, entry_id)
        if not row:
            raise ValueError("environment entry not found — nothing changed")
        reason = _reason(reason)
        if row["remedy_date"]:
            raise ValueError(
                f"entry {row['reference']} remedy is completed; withdraw the "
                "completion before the agreement — nothing changed"
            )
        if not row["agreed_actions"]:
            raise ValueError(f"entry {row['reference']} has no remedy agreement to withdraw — nothing changed")
        history = (
            row["history"] + f"\nremedy agreement withdrawn (was due {row['remedy_due_date']}, "
            f"{row['agreed_actions']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE environment_entries SET agreed_actions=NULL, remedy_due_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("environment", "withdraw_environment_completion")
def _withdraw_environment_completion(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_environment(self, entry_id)
        if not row:
            raise ValueError("environment entry not found — nothing changed")
        reason = _reason(reason)
        if not row["remedy_date"]:
            raise ValueError(f"entry {row['reference']} has no remedy completion to withdraw — nothing changed")
        history = (row["history"] + f"\nremedy completion withdrawn (was {row['remedy_date']}): {reason}").strip()
        self.conn.execute(
            "UPDATE environment_entries SET remedy_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("environment", "correct_environment")
def _correct_environment(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["agreed_actions"] or row["remedy_date"]:
            raise ValueError(
                f"entry {row['reference']} has a remedy agreed/completed; withdraw "
                "it with a reason before correcting the entry — nothing changed"
            )
        description = _required(fields, "description")
        measured, limit, unit, basis = _measurement(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected description/measurement (was {row['description']}, "
            f"measured {row['measured_value']}, limit {row['limit_value']} {row['unit']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "environment_entries",
            ("description", "measured_value", "limit_value", "unit", "limit_basis", "history"),
            (description, measured, limit, unit, basis, history),
            entry_id,
        )


@archived_guard("environment", "set_environment_status")
def _set_environment_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "environment_entries", _get_environment(self, entry_id), status, reason, "environment"
        )


def environment_standing(row: dict[str, Any]) -> str:
    """Named standing of one environment entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["measured_value"] is None:
        judgement = "not measured — no limit judgement"
    elif Decimal(row["measured_value"]) > Decimal(row["limit_value"]):
        judgement = (
            f"measured {row['measured_value']} {row['unit']} exceeds the "
            f"{row['limit_basis']} limit {row['limit_value']} {row['unit']} (GCC 18.3)"
        )
    else:
        judgement = (
            f"measured {row['measured_value']} {row['unit']} within the "
            f"{row['limit_basis']} limit {row['limit_value']} {row['unit']} (GCC 18.3)"
        )
    if row["remedy_date"]:
        remedy = f"remedy implemented {row['remedy_date']} to PM satisfaction"
    elif row["agreed_actions"]:
        remedy = f"remedy agreed with PM, due {row['remedy_due_date']}"
    else:
        remedy = "awaiting remedy agreement with PM"
    return f"{judgement}; {remedy}"


def _environment_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "on_site": 0,
        "off_site": 0,
        "exceedances": 0,
        "within_limit": 0,
        "not_measured": 0,
        "awaiting_agreement": 0,
        "remedy_agreed": 0,
        "remedy_done": 0,
        "overdue": 0 if as_of else None,
    }
    for row in _list_environment(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        totals[row["location"]] += 1
        if row["measured_value"] is None:
            totals["not_measured"] += 1
        elif Decimal(row["measured_value"]) > Decimal(row["limit_value"]):
            totals["exceedances"] += 1
        else:
            totals["within_limit"] += 1
        if row["remedy_date"]:
            totals["remedy_done"] += 1
        elif row["agreed_actions"]:
            totals["remedy_agreed"] += 1
            if as_of and row["remedy_due_date"] < as_of:
                totals["overdue"] += 1
        else:
            totals["awaiting_agreement"] += 1
    return totals

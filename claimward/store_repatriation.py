"""Repatriation register (SPD GCC 9.4.4).

The Contractor shall at its own expense provide the means of
repatriation to the Contractor's Personnel employed on the
Contract at the Site to their various home countries.  It shall
also provide suitable temporary maintenance of all such persons
from the cessation of their employment on the Contract to the
date programmed for their departure.  In the event that the
Contractor defaults in providing such means of transportation
and temporary maintenance, the Employer may provide the same to
such personnel and recover the cost of doing so from the
Contractor (GCC 9.4.4).

Each entry is one person: home country as typed, cessation and
programmed departure dates (departure not before cessation),
who provided the transport chosen explicitly -- the contractor
at its own expense, the employer on the contractor's default,
or not yet provided, never defaulted -- with the means named
when provided, temporary maintenance chosen explicitly with a
description when provided and named against the clause when
not, and departure chosen explicitly: departed on an actual
date, or awaiting departure with no date.  Cost is Decimal in a
named currency, required when the employer provided on default
because the clause makes that cost recoverable from the
contractor; recoverable totals are kept per currency and never
mixed.  Correction and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

PROVIDERS = {
    "contractor": "contractor at its own expense",
    "employer_on_default": "employer on contractor default, cost recoverable",
    "not_yet": "not yet provided",
}

MAINTENANCE_STATES = {
    "provided": "temporary maintenance provided",
    "not_provided": "temporary maintenance not provided",
}

DEPARTURE_STATES = {
    "departed": "departed",
    "awaiting": "awaiting departure",
}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "person_name",
    "home_country",
    "cessation_date",
    "programmed_departure_date",
    "provider",
    "transport_means",
    "maintenance",
    "maintenance_description",
    "departure_state",
    "departure_date",
    "cost_amount",
    "cost_currency",
)


def _choice(fields: dict[str, Any], name: str, choices: dict[str, str], why: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in choices:
        raise ValueError(
            f"{name} must be chosen explicitly as one of {sorted(choices)} "
            f"(got {value!r}); {why} — refused, nothing stored"
        )
    return value


def _provision(fields: dict[str, Any], cessation_date: str) -> dict[str, str]:
    provider = _choice(
        fields,
        "provider",
        PROVIDERS,
        "GCC 9.4.4 puts repatriation at the contractor's own expense "
        "unless the employer provides it on default, and it is never assumed",
    )
    means = str(fields.get("transport_means") or "").strip()
    if provider == "not_yet" and means:
        raise ValueError(
            "transport_means named but provider is not_yet: means cannot "
            "be recorded before anyone provides them under GCC 9.4.4 — "
            "refused, nothing stored"
        )
    if provider != "not_yet" and not means:
        raise ValueError(
            "transport_means is required when transport is provided: "
            "GCC 9.4.4 requires the means of repatriation to be named — "
            "refused, nothing stored"
        )
    too_long = name_too_long("transport_means", means) if means else None
    if too_long:
        raise ValueError(too_long)
    maintenance = _choice(
        fields,
        "maintenance",
        MAINTENANCE_STATES,
        "GCC 9.4.4 requires suitable temporary maintenance from "
        "cessation to programmed departure, and it is never assumed",
    )
    description = str(fields.get("maintenance_description") or "").strip()
    if maintenance == "provided" and not description:
        raise ValueError(
            "maintenance_description is required when maintenance is "
            "provided: what was provided until departure must be named — "
            "refused, nothing stored"
        )
    if maintenance == "not_provided" and description:
        raise ValueError("maintenance_description named but maintenance is not_provided — refused, nothing stored")
    too_long = name_too_long("maintenance_description", description) if description else None
    if too_long:
        raise ValueError(too_long)
    departure_state = _choice(
        fields,
        "departure_state",
        DEPARTURE_STATES,
        "whether the person has departed is never assumed",
    )
    departure_date = _date(fields, "departure_date", required=False)
    if departure_state == "departed" and not departure_date:
        raise ValueError("departure_date is required when departure_state is departed — refused, nothing stored")
    if departure_state == "awaiting" and departure_date:
        raise ValueError(
            "departure_date named but departure_state is awaiting: an "
            "actual departure date cannot be recorded before departure — "
            "refused, nothing stored"
        )
    if departure_date and departure_date < cessation_date:
        raise ValueError(
            f"departure_date {departure_date} is before cessation_date "
            f"{cessation_date}; repatriation follows cessation of "
            "employment under GCC 9.4.4 — refused, nothing stored"
        )
    amount_text = str(fields.get("cost_amount") or "").strip()
    currency = str(fields.get("cost_currency") or "").strip()
    if provider == "employer_on_default" and not (amount_text and currency):
        raise ValueError(
            "cost_amount and cost_currency are required when the employer "
            "provided transport on the contractor's default: GCC 9.4.4 "
            "makes that cost recoverable from the contractor, so it must "
            "be recorded — refused, nothing stored"
        )
    if bool(amount_text) != bool(currency):
        raise ValueError(
            "cost_amount and cost_currency go together: money is recorded "
            "in a named currency or not at all — refused, nothing stored"
        )
    amount = ""
    if amount_text:
        try:
            value = Decimal(amount_text)
        except InvalidOperation:
            raise ValueError(f"cost_amount {amount_text!r} is not a number — refused, nothing stored") from None
        if not value.is_finite() or value <= 0:
            raise ValueError(f"cost_amount {amount_text!r} must be a positive amount — refused, nothing stored")
        amount = format(value.normalize(), "f")
        too_long = name_too_long("cost_currency", currency)
        if too_long:
            raise ValueError(too_long)
    return {
        "provider": provider,
        "transport_means": means,
        "maintenance": maintenance,
        "maintenance_description": description,
        "departure_state": departure_state,
        "departure_date": departure_date,
        "cost_amount": amount,
        "cost_currency": currency,
    }


def repatriation_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = []
    if row["provider"] == "not_yet":
        parts.append(
            "means of repatriation not yet provided — GCC 9.4.4 requires "
            "the contractor to provide them at its own expense"
        )
    elif row["provider"] == "employer_on_default":
        parts.append(
            f"employer provided {row['transport_means']} on the "
            f"contractor's default; cost {row['cost_amount']} "
            f"{row['cost_currency']} recoverable from the contractor "
            "under GCC 9.4.4"
        )
    else:
        cost = f", cost {row['cost_amount']} {row['cost_currency']}" if row["cost_amount"] else ""
        parts.append(f"contractor provided {row['transport_means']} at its own expense{cost}")
    if row["maintenance"] == "provided":
        parts.append(
            f"temporary maintenance provided from {row['cessation_date']} "
            f"to programmed departure {row['programmed_departure_date']}: "
            f"{row['maintenance_description']}"
        )
    else:
        parts.append(
            "temporary maintenance not provided — GCC 9.4.4 requires "
            f"suitable maintenance from {row['cessation_date']} to "
            f"programmed departure {row['programmed_departure_date']}"
        )
    if row["departure_state"] == "departed":
        parts.append(f"departed {row['departure_date']} to {row['home_country']}")
    else:
        parts.append(f"awaiting departure to {row['home_country']}, programmed {row['programmed_departure_date']}")
    return "; ".join(parts)


def _list_repatriation(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM repatriation WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_repatriation(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM repatriation WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_repatriation(self, entry_id), "repatriation")


def _summary(provision: dict[str, str]) -> str:
    cost = f", cost {provision['cost_amount']} {provision['cost_currency']}" if provision["cost_amount"] else ""
    departed = (
        f"departed {provision['departure_date']}"
        if provision["departure_state"] == "departed"
        else "awaiting departure"
    )
    return f"provider {provision['provider']}, maintenance {provision['maintenance']}, {departed}{cost}"


@archived_guard("contract", "create_repatriation")
def _create_repatriation(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        person_name = _required(fields, "person_name")
        home_country = _required(fields, "home_country")
        cessation_date = _date(fields, "cessation_date", required=True)
        programmed = _date(fields, "programmed_departure_date", required=True)
        if programmed < cessation_date:
            raise ValueError(
                f"programmed_departure_date {programmed} is before "
                f"cessation_date {cessation_date}; temporary maintenance "
                "under GCC 9.4.4 runs from cessation to the programmed "
                "departure — refused, nothing stored"
            )
        provision = _provision(fields, cessation_date)
        for row in _list_repatriation(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "repatriation",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                person_name,
                home_country,
                cessation_date,
                programmed,
                provision["provider"],
                provision["transport_means"],
                provision["maintenance"],
                provision["maintenance_description"],
                provision["departure_state"],
                provision["departure_date"],
                provision["cost_amount"],
                provision["cost_currency"],
                f"{person_name} to {home_country}, ceased {cessation_date}, "
                f"programmed {programmed}; {_summary(provision)}",
            ),
        )


@archived_guard("repatriation", "correct_repatriation")
def _correct_repatriation(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        provision = _provision(fields, row["cessation_date"])
        reason = _reason(str(fields.get("reason") or ""))
        was = _summary({key: row[key] for key in provision})
        history = (row["history"] + f"\ncorrected provision (was {was}): {reason}; now {_summary(provision)}").strip()
        self.conn.execute(
            "UPDATE repatriation SET provider=?, transport_means=?,"
            " maintenance=?, maintenance_description=?, departure_state=?,"
            " departure_date=?, cost_amount=?, cost_currency=?, history=?"
            " WHERE id=?",
            (
                provision["provider"],
                provision["transport_means"],
                provision["maintenance"],
                provision["maintenance_description"],
                provision["departure_state"],
                provision["departure_date"],
                provision["cost_amount"],
                provision["cost_currency"],
                history,
                entry_id,
            ),
        )
        self.conn.commit()


@archived_guard("repatriation", "set_repatriation_status")
def _set_repatriation_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "repatriation", _get_repatriation(self, entry_id), status, reason, "repatriation")


def _repatriation_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_repatriation(self, contract_id) if r["status"] == "standing"]
    recoverable: dict[str, Decimal] = {}
    for row in rows:
        if row["provider"] == "employer_on_default" and row["cost_amount"]:
            currency = row["cost_currency"]
            recoverable[currency] = recoverable.get(currency, Decimal("0")) + Decimal(row["cost_amount"])
    return {
        "standing": len(rows),
        "departed": sum(1 for r in rows if r["departure_state"] == "departed"),
        "awaiting_departure": sum(1 for r in rows if r["departure_state"] == "awaiting"),
        "contractor": sum(1 for r in rows if r["provider"] == "contractor"),
        "employer_on_default": sum(1 for r in rows if r["provider"] == "employer_on_default"),
        "not_yet": sum(1 for r in rows if r["provider"] == "not_yet"),
        "maintenance_missing": sum(1 for r in rows if r["maintenance"] != "provided"),
        "recoverable_by_currency": recoverable,
    }

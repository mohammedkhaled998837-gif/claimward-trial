"""Rate cost breakdown register (SPD GCC 41.2).

If requested by the Project Manager, the Contractor shall
provide the Project Manager with a detailed cost breakdown of
any rate in the Bill of Quantities (GCC 41.2).

Each entry is one such request for one Bill of Quantities
rate.  The BOQ item is recorded as typed, the rate amount is
Decimal money with a named currency, and no rate or currency
is invented.  Breakdown state is chosen explicitly, never
defaulted: provided carries the provided date (not before the
request date) and the labor, materials, equipment and other
components, each stated explicitly (a zero component is
stated as zero, never guessed) and none negative, and the
components must add up exactly to the rate amount --
otherwise the entry is refused naming GCC 41.2 and both
totals, and nothing is stored.  Not yet provided carries no
date or components and is named awaiting the detailed cost
breakdown against GCC 41.2; the clause states no period for
providing it and none is invented.  Correction of the
provision state and cancel/restore need a written reason and
history is preserved.  Money is Decimal end to end, stored
as TEXT, and rate totals are per currency, never mixed.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, money_field, reason_text, required_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

_COMPONENTS = ("labor_amount", "materials_amount", "equipment_amount", "other_amount")


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


_money = money_field


ENTRY_FIELDS = (
    "reference",
    "boq_item",
    "rate_amount",
    "currency",
    "request_date",
    "breakdown_state",
    "provided_date",
    "labor_amount",
    "materials_amount",
    "equipment_amount",
    "other_amount",
)


def _breakdown(
    fields: dict[str, Any], rate_amount: Decimal, currency: str, request_date: str
) -> tuple[str, str, dict[str, str]]:
    state = str(fields.get("breakdown_state") or "").strip()
    if state not in ("provided", "not_yet"):
        raise ValueError(
            f"breakdown_state must be chosen explicitly as provided or "
            f"not_yet (got {state!r}); provision is never assumed — "
            "refused, nothing stored"
        )
    provided_date = _date(fields, "provided_date", required=False)
    raw = {name: str(fields.get(name) or "").strip() for name in _COMPONENTS}
    if state == "not_yet":
        if provided_date or any(raw.values()):
            raise ValueError(
                "not yet provided carries no provided_date or cost "
                "components; name it provided or clear them all — "
                "refused, nothing stored"
            )
        return state, "", dict.fromkeys(_COMPONENTS, "")
    if not provided_date:
        raise ValueError("provided requires provided_date — refused, nothing stored")
    if provided_date < request_date:
        raise ValueError(
            f"provided_date {provided_date} is before request_date {request_date} — refused, nothing stored"
        )
    amounts: dict[str, Decimal] = {}
    for name in _COMPONENTS:
        amount = _money(fields, name)
        if amount < 0:
            raise ValueError(f"{name} {format(amount, 'f')} is negative — refused, nothing stored")
        amounts[name] = amount
    total = sum(amounts.values(), Decimal(0))
    if total != rate_amount:
        raise ValueError(
            f"the detailed cost breakdown adds up to {currency} "
            f"{format(total, 'f')}, not the Bill of Quantities rate "
            f"{currency} {format(rate_amount, 'f')} (GCC 41.2) — "
            "refused, nothing stored"
        )
    return state, provided_date, {name: format(amounts[name], "f") for name in _COMPONENTS}


def rate_breakdowns_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    rate = f"{row['currency']} {format(Decimal(row['rate_amount']), 'f')}"
    if row["breakdown_state"] == "provided":
        parts = " + ".join(
            f"{label} {format(Decimal(row[name]), 'f')}"
            for label, name in (
                ("labor", "labor_amount"),
                ("materials", "materials_amount"),
                ("equipment", "equipment_amount"),
                ("other", "other_amount"),
            )
        )
        standing = f"detailed cost breakdown provided {row['provided_date']}: {parts} = {rate}"
    else:
        standing = (
            f"not yet provided since request {row['request_date']} against GCC 41.2 — "
            "the clause states no period and none is invented"
        )
    return f"{row['reference']} {row['boq_item']} rate {rate}: {standing}"


def _list_rate_breakdowns(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM rate_breakdowns WHERE contract_id=? ORDER BY request_date, reference, id",
            (contract_id,),
        )
    ]


def _get_rate_breakdowns(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM rate_breakdowns WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_rate_breakdowns(self, entry_id), "rate breakdown")


@archived_guard("contract", "create_rate_breakdowns")
def _create_rate_breakdowns(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        boq_item = _required(fields, "boq_item")
        rate_amount = _money(fields, "rate_amount")
        if rate_amount <= 0:
            raise ValueError(f"rate_amount {format(rate_amount, 'f')} is not positive — refused, nothing stored")
        currency = _required(fields, "currency")
        request_date = _date(fields, "request_date", required=True)
        breakdown_state, provided_date, components = _breakdown(fields, rate_amount, currency, request_date)
        refuse_duplicate_reference(_list_rate_breakdowns(self, contract_id), reference)
        history = (
            f"{boq_item} rate {currency} {format(rate_amount, 'f')} "
            f"requested {request_date}; breakdown {breakdown_state}"
        )
        return insert_entry(
            self.conn,
            "rate_breakdowns",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                boq_item,
                format(rate_amount, "f"),
                currency,
                request_date,
                breakdown_state,
                provided_date,
                components["labor_amount"],
                components["materials_amount"],
                components["equipment_amount"],
                components["other_amount"],
                history,
            ),
        )


@archived_guard("rate_breakdowns", "correct_rate_breakdowns")
def _correct_rate_breakdowns(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        breakdown_state, provided_date, components = _breakdown(
            fields, Decimal(row["rate_amount"]), row["currency"], row["request_date"]
        )
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected breakdown (was {row['breakdown_state']}): {reason}").strip()
        self.conn.execute(
            "UPDATE rate_breakdowns SET breakdown_state=?, provided_date=?, "
            "labor_amount=?, materials_amount=?, equipment_amount=?, "
            "other_amount=?, history=? WHERE id=?",
            (
                breakdown_state,
                provided_date,
                components["labor_amount"],
                components["materials_amount"],
                components["equipment_amount"],
                components["other_amount"],
                history,
                entry_id,
            ),
        )
        self.conn.commit()


@archived_guard("rate_breakdowns", "set_rate_breakdowns_status")
def _set_rate_breakdowns_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "rate_breakdowns", _get_rate_breakdowns(self, entry_id), status, reason, "rate breakdown"
        )


def _rate_breakdowns_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_rate_breakdowns(self, contract_id) if r["status"] == "standing"]
    rates: dict[str, Decimal] = {}
    for row in rows:
        rates[row["currency"]] = rates.get(row["currency"], Decimal(0)) + Decimal(row["rate_amount"])
    return {
        "standing": len(rows),
        "provided": sum(1 for r in rows if r["breakdown_state"] == "provided"),
        "not_yet": sum(1 for r in rows if r["breakdown_state"] == "not_yet"),
        "rates_by_currency": rates,
    }

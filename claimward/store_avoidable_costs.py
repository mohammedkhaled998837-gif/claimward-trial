"""Avoidable costs register (SPD GCC 42.5).

The Contractor shall not be entitled to additional payment for
costs that could have been avoided by giving early warning
(GCC 42.5).

Each entry is one additional-payment cost claim.  The Variation
or cost is recorded as typed, the claimed amount is Decimal
money with a named currency, and no amount or currency is
invented.  Early-warning state is chosen explicitly, never
defaulted: given carries the warning date and reference as
typed; not given carries neither.  Assessment is likewise
explicit: avoidable carries the assessed avoidable amount
(positive and not above the claimed amount, otherwise refused
naming GCC 42.5 and both amounts), the assessment date (not
before the claim date) and its reference, and is named not
entitled to the avoidable amount against GCC 42.5 with the
remainder shown; unavoidable carries the assessment date and
reference and no amount; not yet assessed carries none and is
named awaiting assessment -- the clause states no period for
assessing and none is invented.  Correction of the warning or
assessment state and cancel/restore need a written reason and
history is preserved.  Money is Decimal end to end, stored as
TEXT, and totals are per currency, never mixed.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, money_field, reason_text, required_field
from .store_identity import name_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


_money = money_field


ENTRY_FIELDS = (
    "reference",
    "variation_cost",
    "claimed_amount",
    "currency",
    "claim_date",
    "warning_state",
    "warning_date",
    "warning_reference",
    "assessment_state",
    "avoidable_amount",
    "assessment_date",
    "assessment_reference",
)


def _warning(fields: dict[str, Any]) -> tuple[str, str, str]:
    state = str(fields.get("warning_state") or "").strip()
    if state not in ("given", "not_given"):
        raise ValueError(
            f"warning_state must be chosen explicitly as given or "
            f"not_given (got {state!r}); early warning is never "
            "assumed — refused, nothing stored"
        )
    warning_date = _date(fields, "warning_date", required=False)
    reference = str(fields.get("warning_reference") or "").strip()
    if state == "not_given":
        if warning_date or reference:
            raise ValueError(
                "not_given carries no warning_date or warning_reference; "
                "name it given or clear them both — refused, nothing stored"
            )
        return state, "", ""
    if not warning_date:
        raise ValueError("given requires warning_date — refused, nothing stored")
    if not reference:
        raise ValueError("given requires warning_reference — refused, nothing stored")
    too_long = name_too_long("warning_reference", reference)
    if too_long:
        raise ValueError(too_long)
    return state, warning_date, reference


def _assessment(fields: dict[str, Any], claimed: Decimal, currency: str, claim_date: str) -> tuple[str, str, str, str]:
    state = str(fields.get("assessment_state") or "").strip()
    if state not in ("avoidable", "unavoidable", "not_yet"):
        raise ValueError(
            f"assessment_state must be chosen explicitly as avoidable, "
            f"unavoidable or not_yet (got {state!r}); assessment is "
            "never assumed — refused, nothing stored"
        )
    raw_amount = str(fields.get("avoidable_amount") or "").strip()
    assessment_date = _date(fields, "assessment_date", required=False)
    reference = str(fields.get("assessment_reference") or "").strip()
    if state == "not_yet":
        if raw_amount or assessment_date or reference:
            raise ValueError(
                "not_yet carries no avoidable_amount, assessment_date or "
                "assessment_reference; name the assessment or clear them "
                "all — refused, nothing stored"
            )
        return state, "", "", ""
    if not assessment_date:
        raise ValueError(f"{state} requires assessment_date — refused, nothing stored")
    if assessment_date < claim_date:
        raise ValueError(
            f"assessment_date {assessment_date} is before claim_date {claim_date} — refused, nothing stored"
        )
    if not reference:
        raise ValueError(f"{state} requires assessment_reference — refused, nothing stored")
    too_long = name_too_long("assessment_reference", reference)
    if too_long:
        raise ValueError(too_long)
    if state == "unavoidable":
        if raw_amount:
            raise ValueError(
                "unavoidable carries no avoidable_amount; name it "
                "avoidable or clear the amount — refused, nothing stored"
            )
        return state, "", assessment_date, reference
    amount = _money(fields, "avoidable_amount")
    if amount <= 0:
        raise ValueError(f"avoidable_amount {format(amount, 'f')} is not positive — refused, nothing stored")
    if amount > claimed:
        raise ValueError(
            f"the assessed avoidable amount {currency} {format(amount, 'f')} "
            f"is above the claimed additional payment {currency} "
            f"{format(claimed, 'f')} (GCC 42.5) — refused, nothing stored"
        )
    return state, format(amount, "f"), assessment_date, reference


def avoidable_costs_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    claimed = Decimal(row["claimed_amount"])
    currency = row["currency"]
    warning = (
        f"early warning given {row['warning_date']} ({row['warning_reference']})"
        if row["warning_state"] == "given"
        else "no early warning given"
    )
    if row["assessment_state"] == "avoidable":
        avoidable = Decimal(row["avoidable_amount"])
        standing = (
            f"assessed {row['assessment_date']} ({row['assessment_reference']}): "
            f"not entitled to {currency} {format(avoidable, 'f')} of the claimed "
            f"{currency} {format(claimed, 'f')} against GCC 42.5; remainder "
            f"{currency} {format(claimed - avoidable, 'f')}"
        )
    elif row["assessment_state"] == "unavoidable":
        standing = (
            f"assessed unavoidable {row['assessment_date']} "
            f"({row['assessment_reference']}); GCC 42.5 bars none of the "
            f"claimed {currency} {format(claimed, 'f')}"
        )
    else:
        standing = (
            f"not yet assessed since claim {row['claim_date']} against "
            "GCC 42.5 — the clause states no period and none is invented"
        )
    return f"{row['reference']} {row['variation_cost']}: {warning}; {standing}"


def _list_avoidable_costs(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM avoidable_costs WHERE contract_id=? ORDER BY claim_date, reference, id",
            (contract_id,),
        )
    ]


def _get_avoidable_costs(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM avoidable_costs WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_avoidable_costs(self, entry_id), "avoidable cost")


@archived_guard("contract", "create_avoidable_costs")
def _create_avoidable_costs(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        variation_cost = _required(fields, "variation_cost")
        claimed = _money(fields, "claimed_amount")
        if claimed <= 0:
            raise ValueError(f"claimed_amount {format(claimed, 'f')} is not positive — refused, nothing stored")
        currency = _required(fields, "currency")
        claim_date = _date(fields, "claim_date", required=True)
        warning_state, warning_date, warning_reference = _warning(fields)
        assessment_state, avoidable_amount, assessment_date, assessment_reference = _assessment(
            fields, claimed, currency, claim_date
        )
        refuse_duplicate_reference(_list_avoidable_costs(self, contract_id), reference)
        history = (
            f"{variation_cost} claimed {currency} {format(claimed, 'f')} "
            f"{claim_date}; warning {warning_state}; assessment {assessment_state}"
        )
        return insert_entry(
            self.conn,
            "avoidable_costs",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                variation_cost,
                format(claimed, "f"),
                currency,
                claim_date,
                warning_state,
                warning_date,
                warning_reference,
                assessment_state,
                avoidable_amount,
                assessment_date,
                assessment_reference,
                history,
            ),
        )


@archived_guard("avoidable_costs", "correct_avoidable_costs")
def _correct_avoidable_costs(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        warning_state, warning_date, warning_reference = _warning(fields)
        assessment_state, avoidable_amount, assessment_date, assessment_reference = _assessment(
            fields, Decimal(row["claimed_amount"]), row["currency"], row["claim_date"]
        )
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected warning/assessment (was {row['warning_state']}/"
            f"{row['assessment_state']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE avoidable_costs SET warning_state=?, warning_date=?, "
            "warning_reference=?, assessment_state=?, avoidable_amount=?, "
            "assessment_date=?, assessment_reference=?, history=? WHERE id=?",
            (
                warning_state,
                warning_date,
                warning_reference,
                assessment_state,
                avoidable_amount,
                assessment_date,
                assessment_reference,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


@archived_guard("avoidable_costs", "set_avoidable_costs_status")
def _set_avoidable_costs_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "avoidable_costs", _get_avoidable_costs(self, entry_id), status, reason, "avoidable cost"
        )


def _avoidable_costs_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_avoidable_costs(self, contract_id) if r["status"] == "standing"]
    claimed_by: dict[str, Decimal] = {}
    avoidable_by: dict[str, Decimal] = {}
    for row in rows:
        claimed_by[row["currency"]] = claimed_by.get(row["currency"], Decimal(0)) + Decimal(row["claimed_amount"])
        if row["assessment_state"] == "avoidable":
            avoidable_by[row["currency"]] = avoidable_by.get(row["currency"], Decimal(0)) + Decimal(
                row["avoidable_amount"]
            )
    remainder_by = {
        currency: amount - avoidable_by.get(currency, Decimal(0)) for currency, amount in claimed_by.items()
    }
    return {
        "standing": len(rows),
        "given": sum(1 for r in rows if r["warning_state"] == "given"),
        "not_given": sum(1 for r in rows if r["warning_state"] == "not_given"),
        "avoidable": sum(1 for r in rows if r["assessment_state"] == "avoidable"),
        "unavoidable": sum(1 for r in rows if r["assessment_state"] == "unavoidable"),
        "not_yet": sum(1 for r in rows if r["assessment_state"] == "not_yet"),
        "claimed_by_currency": claimed_by,
        "avoidable_by_currency": avoidable_by,
        "remainder_by_currency": remainder_by,
    }

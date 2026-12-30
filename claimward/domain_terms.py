"""Contract-term arithmetic: advance, retention modes, delay damages,
early-completion bonus, late interest and withholding kinds.

Split out of ``domain`` by job; every name is re-exported from
``domain`` so existing callers are unchanged.  Percentages, rates,
caps and modes come from the contract settings the user entered;
nothing here invents them.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from .money import ZERO, Rounding, pct_of

ADVANCE_RECOVERY_METHODS = {
    "percent_of_gross": "A fixed percentage of each claim's gross current value",
    "proportional": "Proportional: the advance percentage applied to each claim's gross",
    "equal_installments": "Equal instalments over a number of claims the user states",
    "manual": "An amount the user enters on each claim",
}

RETENTION_RELEASE_MODES = {
    "half_at_completion": (
        "Half the retention released on the completion certificate, half after "
        "the defects liability period (World Bank SPD GCC 50.2)"
    ),
    "full_at_final": "Retention released in full in the final claim",
    "manual": "Retention released by an amount the user enters on a claim",
}


WITHHOLDING_KINDS: dict[str, str] = {
    "gcc44_7": "GCC 44.7 — environmental and social (ES) obligations not performed or rectified",
    "gcc44_8": "GCC 44.8 — local-labour method statement not materially complied with",
    "gcc44_9": "GCC 44.9 — cyber-security obligations as specified in the PCC",
    "other": "another named obligation",
}


def _rerate_flag(contract: dict[str, Any], boq_qty: Decimal, cum_qty: Decimal, rate: Decimal, is_final: bool) -> bool:
    if contract.get("rerate_mode") != "adjustment_decision":
        return False
    qty_threshold = contract.get("rerate_qty_threshold_pct")
    value_threshold = contract.get("rerate_value_threshold_pct")
    if qty_threshold is None or value_threshold is None or boq_qty <= 0:
        return False
    difference = cum_qty - boq_qty
    if not is_final and difference <= 0:
        return False
    return bool(
        abs(difference) / boq_qty > Decimal(qty_threshold) / 100
        and abs(difference) * rate > Decimal(contract["contract_amount"]) * Decimal(value_threshold) / 100
    )


def advance_total(contract: dict[str, Any]) -> Decimal:
    """Total advance paid, from the user's contract setting."""
    kind = contract["advance_kind"]
    if kind == "none":
        return ZERO
    if kind == "amount":
        return Decimal(contract["advance_value"])
    if kind == "percent":
        return pct_of(contract["advance_value"], contract["contract_amount"])
    raise ValueError(f"unknown advance kind: {kind!r}")


def advance_due(contract: dict[str, Any], period_to: str | None = None) -> tuple[Decimal, Decimal]:
    """(due by period end, scheduled later) for the advance.

    PCC GCC 53.1 states the advance amount(s) and date(s): staged
    instalments recorded on the contract are the advance record, and
    recovery never runs against an instalment dated after the claim
    period.  With no instalment record the legacy single advance
    setting is the whole advance, due from the start.
    """
    instalments = contract.get("advance_instalments")
    if not instalments:
        return advance_total(contract), ZERO
    due = ZERO
    later = ZERO
    for row in instalments:
        if row.get("status", "recorded") != "recorded":
            continue
        amount = Decimal(str(row["amount"]))
        if period_to is None or str(row["instalment_date"]) <= period_to:
            due += amount
        else:
            later += amount
    return due, later


def delay_damages_rate_per_day(contract: dict[str, Any], revised_contract_value: Decimal) -> Decimal:
    kind = contract["ld_rate_kind"]
    if kind == "none":
        return ZERO
    if kind == "amount_per_day":
        return Decimal(contract["ld_rate_value"])
    if kind == "percent_per_day":
        basis = (
            revised_contract_value
            if contract.get("ld_cap_basis") == "revised"
            else Decimal(contract["contract_amount"])
        )
        return pct_of(contract["ld_rate_value"], basis)
    raise ValueError(f"unknown delay-damages rate kind: {kind!r}")


def delay_damages_cap(contract: dict[str, Any], revised_contract_value: Decimal) -> Decimal | None:
    kind = contract["ld_cap_kind"]
    if kind == "none":
        return None
    if kind == "amount":
        return Decimal(contract["ld_cap_value"])
    if kind == "percent":
        basis = (
            revised_contract_value
            if contract.get("ld_cap_basis") == "revised"
            else Decimal(contract["contract_amount"])
        )
        return pct_of(contract["ld_cap_value"], basis)
    raise ValueError(f"unknown delay-damages cap kind: {kind!r}")


def _bonus_basis(contract: dict[str, Any], revised_contract_value: Decimal) -> Decimal:
    if contract.get("bonus_cap_basis") == "revised":
        return revised_contract_value
    if contract.get("bonus_cap_basis") == "original":
        return Decimal(contract["contract_amount"])
    raise ValueError("bonus percentage basis is not recorded; choose original or revised in contract settings")


def bonus_rate_per_day(contract: dict[str, Any], revised_contract_value: Decimal) -> Decimal:
    kind = contract.get("bonus_rate_kind")
    if kind in (None, "", "none"):
        return ZERO
    if kind == "amount_per_day":
        return Decimal(contract["bonus_rate_value"])
    if kind == "percent_per_day":
        return pct_of(contract["bonus_rate_value"], _bonus_basis(contract, revised_contract_value))
    raise ValueError(f"unknown bonus rate kind: {kind!r}")


def bonus_cap(contract: dict[str, Any], revised_contract_value: Decimal) -> Decimal | None:
    kind = contract.get("bonus_cap_kind")
    if kind in (None, "", "none"):
        return None
    if kind == "amount":
        return Decimal(contract["bonus_cap_value"])
    if kind == "percent":
        return pct_of(contract["bonus_cap_value"], _bonus_basis(contract, revised_contract_value))
    raise ValueError(f"unknown bonus cap kind: {kind!r}")


def late_interest(
    amount: Decimal | int | str,
    rate_percent: Decimal | int | str,
    days_late: int,
    day_count: str,
    rounding: Rounding,
) -> Decimal:
    """Interest on one payment line; rate/day-count are user-entered."""
    denominators = {"actual/365": Decimal(365), "actual/360": Decimal(360)}
    if day_count not in denominators:
        raise ValueError(f"unknown interest day-count: {day_count!r}; choose it in the contract settings")
    days = int(days_late)
    if days <= 0:
        return Decimal("0.00")
    return rounding.money(
        Decimal(amount) * Decimal(rate_percent) / Decimal(100) * Decimal(days) / denominators[day_count]
    )


def debt_layers(chain: list[tuple[date, Decimal]], due_days: int) -> list[tuple[Decimal, date, bool]]:
    """Layers of one corrected claim's debt: (amount, due, increase).

    ``chain`` is every certified version, oldest first, as
    (certificate date, certified net). GCC 45.2: an amount
    increased in a later certificate earns interest from the date
    it should have been certified but for the dispute, so one rule
    covers any increase, even one after a decrease -- the oldest
    certificate in the chain is the date for the whole amount:
    100,000 then 80,000 then 100,000 is 100,000 from the first
    certificate. The part above the lowest certified figure is
    the increase and is named GCC 45.2; the rest is plain. This
    one function dates the debt for late interest, the portfolio
    and receivables aging, so a correction never resets the age
    of money already certified.
    """
    if not chain:
        return []
    due = chain[0][0] + timedelta(days=due_days)
    final_net = chain[-1][1]
    increase = min(final_net, max(ZERO, final_net - min(net for _, net in chain)))
    return [(final_net - increase, due, False), (increase, due, True)]


def payment_interest(
    chain: list[tuple[date, Decimal]],
    allocation: Decimal,
    prior_paid: Decimal,
    date_paid: date,
    due_days: int,
    rate_percent: Decimal | int | str,
    day_count: str,
    rounding: Rounding,
) -> tuple[Decimal, list[tuple[Decimal, date, int, Decimal, bool]]]:
    """Late interest on one payment allocation to a corrected claim.

    ``chain`` is every certified version of the claim, oldest first,
    as (certificate date, certified net); ``debt_layers`` dates the
    plain and GCC 45.2 increase parts. Earlier payments pay the
    plain part first. Returns the total and (amount, due date,
    days late, interest, is increase) parts for the page.
    """
    layers = debt_layers(chain, due_days)
    if not layers:
        return ZERO, []
    due = layers[0][1]
    days = max(0, (date_paid - due).days)
    parts: list[tuple[Decimal, date, int, Decimal, bool]] = []
    total = ZERO
    remaining = allocation
    prior = prior_paid
    for amount, _layer_due, is_increase in layers:
        already = min(amount, prior)
        prior -= already
        paying = min(amount - already, remaining)
        if paying <= ZERO:
            continue
        remaining -= paying
        interest = late_interest(paying, rate_percent, days, day_count, rounding)
        total += interest
        parts.append((paying, due, days, interest, is_increase))
    if remaining > ZERO:
        interest = late_interest(remaining, rate_percent, days, day_count, rounding)
        total += interest
        parts.append((remaining, due, days, interest, False))
    return total, parts


def _canonical_money(rnd: Rounding, value: Decimal) -> Decimal:
    """Pad a money value to the rounding rule's scale, never round it.

    Opening balances and user-entered withholding amounts can arrive as
    bare integer-scale Decimals (``7500``); frozen into a snapshot they
    would print as ``7500`` beside ``7500.00`` figures.  Padding zeros
    to the rule's quantum makes the scale canonical while keeping any
    finer decimals the value legitimately carries untouched.
    """
    exponent = value.as_tuple().exponent
    quantum_exponent = rnd.quantum.as_tuple().exponent
    if isinstance(exponent, int) and isinstance(quantum_exponent, int) and exponent > quantum_exponent:
        return value.quantize(rnd.quantum)
    return value

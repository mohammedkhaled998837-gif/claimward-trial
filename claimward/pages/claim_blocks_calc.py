"""Claim-page figures: paid actually, quantity deductions, printed totals.

Split out of :mod:`claimward.pages.claim_blocks` by job;
``claim_blocks`` re-exports these names so existing imports are
unchanged.
"""

from __future__ import annotations

from decimal import Decimal

from ..domain import cumulative_line_amount
from ..money import ZERO, Rounding
from .common import Row


def paid_actually(store: object, contract_id: int, up_to_claim_number: int | None = None) -> Decimal:
    """Recorded payments actually made: non-reversed payment amounts.

    The cumulative certified net is not money paid; this is, and the
    remaining balance is certified minus this.  On a claim page the
    figure is scoped to that claim: non-reversed payment allocations
    on claims up to its number only, so a later claim's payment never
    makes an old claim look overpaid.  Without a claim number (the
    contract page) it is the whole contract's non-reversed payments.
    """
    payments = store.list_payments(contract_id)  # type: ignore[attr-defined]
    if up_to_claim_number is None:
        return sum((Decimal(p["amount"]) for p in payments if not p["reversed"]), ZERO)
    numbers = {c["id"]: c["number"] for c in store.list_claims(contract_id)}  # type: ignore[attr-defined]
    return sum(
        (
            Decimal(a["amount"])
            for p in payments
            if not p["reversed"]
            for a in p["allocations"]
            if numbers.get(a["claim_id"], up_to_claim_number + 1) <= up_to_claim_number
        ),
        ZERO,
    )


def qty_deduction_value(
    deductions: list[Row],
    claimed_lines_by_code: dict[str, Row],
    rates_by_code: dict[str, Decimal],
    rounding_rule: str,
) -> Decimal:
    """Value of quantity deductions, already removed from gross.

    A deduction stated as quantity and amount is one deduction whose
    amount values the quantity.  A quantity-only deduction is worth
    the cumulative-amount movement it causes on the claimed line --
    the same movement certifying removes, rate parts and cumulative
    rounding included -- never qty x rate, which can name money
    certifying never removed when the rate changed.  Deductions
    against one item apply in order, each after the ones before it.
    Amount-only deductions are not counted here (they are deducted
    as money).  Only when no claimed line was recorded for the item
    (a legacy import with no claimed snapshot) is there no movement
    to rebuild, and qty x rate is the last resort.
    """
    rnd = Rounding(rounding_rule)
    total = ZERO
    already: dict[str, Decimal] = {}
    for deduction in deductions:
        qty = Decimal(deduction["qty_deducted"] or ZERO)
        if not qty:
            continue
        code = deduction.get("item_code")
        amount = Decimal(deduction["amount_deducted"] or ZERO)
        if amount:
            total += amount
        elif code in claimed_lines_by_code:
            line = claimed_lines_by_code[code]
            cum = Decimal(str(line["cum_qty"])) - already.get(code, ZERO)
            total += cumulative_line_amount(rnd, line, cum) - cumulative_line_amount(rnd, line, cum - qty)
        elif code in rates_by_code:
            total += rnd.line_amount(qty, rates_by_code[code])
        if code is not None:
            already[code] = already.get(code, ZERO) + qty
    return total


def printed_claim_totals(result: Row, certified_price_prev: Decimal | None = None) -> dict[str, list[Decimal]]:
    """Previous/current/cumulative totals exactly as printed.

    The items total is the sum of the item lines themselves.
    Materials on site and price adjustment are their own lines
    after it.  Previous price adjustment is read from the certified
    claims themselves (``certified_price_prev``, or the frozen
    summary figure built from them), never as the residual of the
    previous gross: a wrong piastre in the previous column must not
    hide under the price-adjustment name.  Any leftover difference
    is its own line, «فرق تقريب سابق» (previous rounding
    difference), so items + materials + price + that line = the
    claim total, and the sum test can fail in the previous column.
    """
    summary = result["summary"]
    lines = result["lines"]
    items = [
        sum((Decimal(line["prev_amount"]) for line in lines), ZERO),
        sum((Decimal(line["current_amount"]) for line in lines), ZERO),
        sum((Decimal(line["cum_amount"]) for line in lines), ZERO),
    ]
    materials_cum = Decimal(summary.get("materials_on_site_cum") or ZERO)
    materials_prev = Decimal(summary.get("materials_prev") or ZERO)
    materials = [materials_prev, materials_cum - materials_prev, materials_cum]
    gross = [
        Decimal(summary["gross_prev"]),
        Decimal(summary["gross_current"]),
        Decimal(summary["gross_cum"]),
    ]
    price_current = Decimal(summary.get("price_adjustment") or ZERO)
    if certified_price_prev is not None:
        price_prev = Decimal(certified_price_prev)
    else:
        price_prev = Decimal(summary.get("price_adjustment_prev") or ZERO)
    price = [price_prev, price_current, price_prev + price_current]
    rounding_prev = gross[0] - items[0] - materials[0] - price_prev
    rounding = [rounding_prev, ZERO, rounding_prev]
    return {
        "items": items,
        "materials": materials,
        "price": price,
        "rounding": rounding,
        "gross": gross,
    }

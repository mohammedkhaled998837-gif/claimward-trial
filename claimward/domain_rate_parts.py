"""Rate parts for one claim line: quantities kept at their own rates.

Split out of :mod:`claimward.domain` by job; ``domain`` re-exports
these names so existing imports are unchanged.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from .money import ZERO, Rounding


def _parts(raw: Any) -> list[dict[str, Decimal]]:
    return [{"qty": Decimal(part["qty"]), "rate": Decimal(part["rate"])} for part in raw or []]


def _adjust_parts(parts: list[dict[str, Decimal]], delta: Decimal, rate: Decimal) -> list[dict[str, Decimal]]:
    """Move cumulative parts by ``delta`` quantity.

    Growth is a new part at the current rate (merged into the last part
    when the rate is unchanged); a reduction comes off the most recent
    part first, so older certified quantities keep their rate longest.
    """
    parts = [dict(part) for part in parts if part["qty"] != 0]
    if delta > 0:
        if parts and parts[-1]["rate"] == rate:
            parts[-1]["qty"] += delta
        else:
            parts.append({"qty": delta, "rate": rate})
    elif delta < 0:
        remaining = -delta
        while remaining > 0 and parts:
            take = min(parts[-1]["qty"], remaining)
            parts[-1]["qty"] -= take
            remaining -= take
            if parts[-1]["qty"] == 0:
                parts.pop()
        if remaining > 0:
            # Cumulative quantity below zero is refused upstream; keep
            # the arithmetic honest rather than inventing a part.
            parts.append({"qty": -remaining, "rate": rate})
    return parts


# Public name for rebuilding legacy parts from the approved chain:
# growth at the printed rate, reductions off the most recent part.
adjust_rate_parts = _adjust_parts


def rate_parts_for(line: dict[str, Any], cum_qty: Decimal | None = None) -> list[dict[str, Decimal]]:
    """Cumulative rate parts for one claim line at ``cum_qty``.

    Precedence: parts already frozen on the line (a claimed snapshot
    being certified after deductions) are adjusted to the quantity;
    otherwise the previously certified parts are carried forward and
    this claim's movement is priced at the current rate -- unless the
    approved amendment decision includes the certified quantities, in
    which case the whole cumulative quantity stands at the new rate.
    """
    rate = Decimal(line["rate"])
    cum = Decimal(line["cum_qty"]) if cum_qty is None else Decimal(cum_qty)
    if line.get("rate_parts"):
        parts = _parts(line["rate_parts"])
        return _adjust_parts(parts, cum - sum((part["qty"] for part in parts), ZERO), rate)
    if line.get("rate_change_includes_certified"):
        return [{"qty": cum, "rate": rate}] if cum != 0 else []
    prev_qty = Decimal(line.get("prev_cum_qty") or ZERO)
    prev_parts = _parts(line.get("prev_rate_parts"))
    if prev_parts:
        if sum((part["qty"] for part in prev_parts), ZERO) != prev_qty:
            raise ValueError(
                f"item {line.get('code')}: previously certified rate parts "
                f"do not add up to the previously certified quantity {prev_qty}; "
                "correct the certified position, nothing was computed"
            )
        return _adjust_parts(prev_parts, cum - prev_qty, rate)
    return [{"qty": cum, "rate": rate}] if cum != 0 else []


def cumulative_line_amount(rnd: Rounding, line: dict[str, Any], cum_qty: Decimal | None = None) -> Decimal:
    """Cumulative amount: each rate part rounded by the contract rule."""
    return sum(
        (rnd.line_amount(part["qty"], part["rate"]) for part in rate_parts_for(line, cum_qty)),
        ZERO,
    )

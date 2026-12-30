"""Snapshot storage helpers: the zero previous position and the
Decimal <-> JSON conversion used to freeze claim snapshots.

Split out of ``domain`` by job; every name is re-exported from
``domain`` so existing callers are unchanged.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from .money import ZERO

ZERO_PREVIOUS = {
    "gross_cum": ZERO,
    "retention_held_cum": ZERO,
    "retention_released_cum": ZERO,
    "advance_recovered_cum": ZERO,
    "ld_deducted_cum": ZERO,
    "bonus_paid_cum": ZERO,
    "withholding_held_cum": ZERO,
    "materials_on_site_cum": ZERO,
    "price_adjustment_cum": ZERO,
    "net_paid_cum": ZERO,
}


def to_jsonable(obj: Any) -> Any:
    """Recursively convert Decimals to strings for snapshot storage."""
    if isinstance(obj, Decimal):
        return {"__decimal__": str(obj)}
    if isinstance(obj, dict):
        return {k: to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    return obj


def from_jsonable(obj: Any) -> Any:
    if isinstance(obj, dict):
        if set(obj) == {"__decimal__"}:
            return Decimal(obj["__decimal__"])
        return {k: from_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [from_jsonable(v) for v in obj]
    return obj

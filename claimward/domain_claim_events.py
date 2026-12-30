"""Claim-event arithmetic: notice timeliness and prolongation.

The program counts elapsed days and totals claimed versus assessed
prolongation columns (never merged); entitlement is never decided
here.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import Any

from .money import ZERO, Rounding


def notice_statement(event_start: object, notice_date: object, window_days: int | str, convention: str) -> str:
    """Notice timeliness in words; entitlement is never decided here."""
    from datetime import date

    if convention != "elapsed-days":
        raise ValueError(f"unknown notice counting convention: {convention!r}")
    start = date.fromisoformat(str(event_start))
    notice = date.fromisoformat(str(notice_date))
    elapsed = (notice - start).days
    window = int(window_days)
    verdict = "in time" if elapsed <= window else "late"
    return (
        f"{elapsed} elapsed days (day {elapsed + 1}) of {window} — "
        f"{verdict}; الإخطار بعد {elapsed} يوم منقضي من {window}؛ "
        "البرنامج بيحسب الميعاد بس ومش بيقرر الاستحقاق"
    )


def prolongation_totals(lines: Iterable[dict[str, Any]] | None, rounding_rule: str) -> dict[str, Decimal]:
    """Claimed vs assessed prolongation columns; never merged."""
    rnd = Rounding(rounding_rule)
    claimed = assessed = ZERO
    for i, row in enumerate(lines or [], 1):
        for key in ("quantity", "rate", "assessed_quantity", "assessed_rate"):
            v = row.get(key)
            if v is None or (isinstance(v, str) and not v.strip()):
                raise ValueError(f"line {i}: {key} is empty — empty cell is an error, the program does not fill it")
        claimed += rnd.line_amount(Decimal(row["quantity"]), Decimal(row["rate"]))
        assessed += rnd.line_amount(Decimal(row["assessed_quantity"]), Decimal(row["assessed_rate"]))
    return {"claimed": rnd.money(claimed), "assessed": rnd.money(assessed), "difference": rnd.money(claimed - assessed)}

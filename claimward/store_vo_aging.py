"""Variation instruction aging: unapproved value at risk at an as-of.

An instructed but unapproved variation order is work the contractor
may already be doing with no approved money behind it.  This ages
every standing VO from the instruction date the engineer recorded
(blank is named undated, never guessed) to a declared as-of date, and
values the unapproved ones the same way applying them would.  A VO
whose new-item line carries no rate is unpriced: named and counted,
kept out of the value-at-risk sum rather than counted as zero.
Approved VOs show their approval lag and stay out of the sum;
withdrawn VOs are named in the count and excluded.  No approval
deadline is invented: ages are shown, not judged.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import ZERO
from .store_contracts import identity_key

if TYPE_CHECKING:
    from .store import Store


def _parse_day(raw: str, field: str) -> date:
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValueError(f"{field} {raw!r} is not a date (YYYY-MM-DD) — nothing was aged or exported") from None


def _vo_aging(self: Store, contract_id: int, as_of_raw: str) -> dict[str, Any]:
    as_of = _parse_day(as_of_raw.strip(), "as_of")
    item_keys = {identity_key(i["code"]) for i in self.list_items(contract_id)}
    rows: list[dict[str, Any]] = []
    unapproved = unpriced_count = undated = approved = withdrawn = 0
    value_at_risk = approved_value = ZERO
    oldest: tuple[int, str] | None = None
    for vo in self.list_variations(contract_id):
        if vo.get("withdrawn"):
            withdrawn += 1
            continue
        instructed = str(vo.get("instruction_date") or "").strip()
        instructed_day = _parse_day(instructed, f"instruction date of {vo['number']}") if instructed else None
        age = (as_of - instructed_day).days if instructed_day else None
        if vo["approved"]:
            approved += 1
            value = Decimal(str(vo["value"]))
            approved_value += value
            approval = str(vo.get("approval_date") or "").strip()
            lag = None
            if instructed_day and approval:
                lag = (_parse_day(approval, f"approval date of {vo['number']}") - instructed_day).days
                if lag < 0:
                    lag = None
            rows.append(
                {
                    "number": vo["number"],
                    "title": vo["title"],
                    "state": "approved",
                    "instruction_date": instructed,
                    "age_days": age if age is not None and age >= 0 else None,
                    "approval_lag_days": lag,
                    "value": value,
                }
            )
            continue
        unapproved += 1
        unpriced = any(identity_key(line["code"]) not in item_keys and line.get("rate") is None for line in vo["lines"])
        if unpriced:
            unpriced_count += 1
            state = "unpriced"
            priced_value: Decimal | None = None
        else:
            priced_value = self._variation_lines_value(contract_id, vo["lines"])
            value_at_risk += priced_value
            state = "unapproved"
        if instructed_day is None:
            undated += 1
            if state == "unapproved":
                state = "undated"
        elif age is not None and age < 0:
            state = "instructed_after_as_of"
        elif age is not None and (oldest is None or age > oldest[0]):
            oldest = (age, vo["number"])
        rows.append(
            {
                "number": vo["number"],
                "title": vo["title"],
                "state": state,
                "instruction_date": instructed,
                "age_days": age if age is not None and age >= 0 else None,
                "approval_lag_days": None,
                "value": priced_value,
            }
        )
    return {
        "as_of": as_of.isoformat(),
        "rows": rows,
        "oldest_unapproved": oldest[1] if oldest else None,
        "unapproved": unapproved,
        "value_at_risk": value_at_risk,
        "unpriced": unpriced_count,
        "undated": undated,
        "approved": approved,
        "approved_value": approved_value,
        "withdrawn": withdrawn,
    }

"""Rate adjustment cap register (SPD GCC 41.1).

The Project Manager shall not adjust rates from changes in
quantities if thereby the Initial Contract Price is exceeded
by more than 15 percent, except with the prior approval of
the Employer (GCC 41.1).

Each entry is one rate adjustment from a quantity change.
The reference and BOQ item are recorded as typed; the Initial
Contract Price and the Contract Price after adjustment are
positive Decimal money with a named currency, and the excess
percent over the Initial Contract Price is computed exactly.
Employer approval state is chosen explicitly, never
defaulted: approved carries the approval reference and its
date, which must not be after the adjustment date because
the clause requires prior approval; not approved carries the
decision reference and date; not yet carries neither.  The
standing is named by computation: an excess at or under 15
percent is within the GCC 41.1 cap; over 15 percent with
prior approval is named permitted by that approval; over 15
percent without it is named shall not be adjusted except
with prior Employer approval.  Correction of the approval
state and cancel/restore need a written reason and history
is preserved.  Money is Decimal end to end, stored as TEXT.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, money_field, reason_text, required_field
from .store_identity import name_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_CAP = Decimal("15")


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")
_money = partial(money_field, positive="finite_positive")


ENTRY_FIELDS = (
    "reference",
    "item",
    "adjustment_date",
    "initial_price",
    "adjusted_price",
    "currency",
    "approval_state",
    "approval_reference",
    "approval_date",
)


def _approval(fields: dict[str, Any], adjustment_date: str) -> tuple[str, str, str]:
    state = str(fields.get("approval_state") or "").strip()
    if state not in ("approved", "not_approved", "not_yet"):
        raise ValueError(
            f"approval_state must be chosen explicitly as approved, "
            f"not_approved or not_yet (got {state!r}); Employer "
            "approval is never assumed — refused, nothing stored"
        )
    reference = str(fields.get("approval_reference") or "").strip()
    approval_date = _date(fields, "approval_date", required=False)
    if state == "not_yet":
        if reference or approval_date:
            raise ValueError(
                "not_yet carries no approval_reference or approval_date; "
                "name it approved or not_approved, or clear both — "
                "refused, nothing stored"
            )
        return state, "", ""
    if not reference or not approval_date:
        raise ValueError(f"{state} requires approval_reference and approval_date together — refused, nothing stored")
    too_long = name_too_long("approval_reference", reference)
    if too_long:
        raise ValueError(too_long)
    if state == "approved" and approval_date > adjustment_date:
        raise ValueError(
            f"approval_date {approval_date} is after adjustment_date "
            f"{adjustment_date}; GCC 41.1 requires the prior approval "
            "of the Employer — refused, nothing stored"
        )
    return state, reference, approval_date


def _excess_percent(row: dict[str, Any]) -> Decimal:
    initial = Decimal(row["initial_price"])
    adjusted = Decimal(row["adjusted_price"])
    return (adjusted - initial) / initial * 100


def _percent_text(value: Decimal) -> str:
    return format(value.normalize(), "f")


def rate_adjustment_cap_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    excess = _excess_percent(row)
    head = (
        f"{row['reference']} {row['item']} (adjusted {row['adjustment_date']}): "
        f"Initial Contract Price {row['initial_price']} {row['currency']} "
        f"to {row['adjusted_price']} {row['currency']}, "
        f"excess {_percent_text(excess)}%"
    )
    if excess <= _CAP:
        return f"{head} — within the 15 percent cap (GCC 41.1)"
    if row["approval_state"] == "approved":
        return (
            f"{head} — over the 15 percent cap, permitted by the prior "
            f"Employer approval {row['approval_reference']} "
            f"({row['approval_date']}) (GCC 41.1)"
        )
    return (
        f"{head} — over the 15 percent cap without prior Employer "
        "approval; rates shall not be adjusted except with the prior "
        "approval of the Employer (GCC 41.1)"
    )


def _list_rate_adjustment_cap(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM rate_adjustment_cap WHERE contract_id=? ORDER BY adjustment_date, reference, id",
            (contract_id,),
        )
    ]


def _get_rate_adjustment_cap(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM rate_adjustment_cap WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_rate_adjustment_cap(self, entry_id), "rate adjustment cap")


@archived_guard("contract", "create_rate_adjustment_cap")
def _create_rate_adjustment_cap(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        item = _required(fields, "item")
        adjustment_date = _date(fields, "adjustment_date", required=True)
        initial = _money(fields, "initial_price")
        adjusted = _money(fields, "adjusted_price")
        currency = _required(fields, "currency")
        approval_state, approval_reference, approval_date = _approval(fields, adjustment_date)
        refuse_duplicate_reference(_list_rate_adjustment_cap(self, contract_id), reference)
        history = f"{item} adjusted {adjustment_date}; approval {approval_state}"
        return insert_entry(
            self.conn,
            "rate_adjustment_cap",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                item,
                adjustment_date,
                format(initial, "f"),
                format(adjusted, "f"),
                currency,
                approval_state,
                approval_reference,
                approval_date,
                history,
            ),
        )


@archived_guard("rate_adjustment_cap", "correct_rate_adjustment_cap")
def _correct_rate_adjustment_cap(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        approval_state, approval_reference, approval_date = _approval(fields, row["adjustment_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected approval (was {row['approval_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "rate_adjustment_cap",
            ("approval_state", "approval_reference", "approval_date", "history"),
            (approval_state, approval_reference, approval_date, history),
            entry_id,
        )


@archived_guard("rate_adjustment_cap", "set_rate_adjustment_cap_status")
def _set_rate_adjustment_cap_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "rate_adjustment_cap",
            _get_rate_adjustment_cap(self, entry_id),
            status,
            reason,
            "rate adjustment cap",
        )


def _rate_adjustment_cap_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_rate_adjustment_cap(self, contract_id) if r["status"] == "standing"]
    over = [r for r in rows if _excess_percent(r) > _CAP]
    return {
        "standing": len(rows),
        "within_cap": len(rows) - len(over),
        "over_cap": len(over),
        "approved": sum(1 for r in rows if r["approval_state"] == "approved"),
        "not_approved": sum(1 for r in rows if r["approval_state"] == "not_approved"),
        "not_yet": sum(1 for r in rows if r["approval_state"] == "not_yet"),
        "over_without_approval": sum(1 for r in over if r["approval_state"] != "approved"),
    }

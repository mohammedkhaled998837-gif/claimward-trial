"""Preliminaries: fixed items claimed in full, time-related items
claimed in proportion to the elapsed period.

Each preliminaries item is recorded as the contract prices it: the
kind chosen explicitly (``fixed`` for mobilisation, insurances and
the like, ``time_related`` for site staff, cabins, crane hire), the
amount, and for a time-related item the total days its price covers
and the days elapsed at this valuation.  The program invents no
kind, amount or period: blanks are refused by name.  A fixed item
is earned in full and carries no period; a time-related item earns
amount times elapsed over total in Decimal, capped at the full
amount when the elapsed period runs past the priced period, and
that over-period state is named rather than claimed twice.
"""

from __future__ import annotations

from decimal import Decimal, localcontext
from typing import TYPE_CHECKING, Any

from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = ("fixed", "time_related")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "description",
    "kind",
    "amount",
    "total_days",
    "elapsed_days",
)


def _amount(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("amount") or "").strip()
    if not raw:
        raise ValueError("amount is required — write it as priced; refused, nothing stored")
    value = parse_decimal(raw, "amount")
    if value <= ZERO:
        raise ValueError(f"amount {value} must be positive — refused, nothing stored")
    return value


def _days(fields: dict[str, Any], name: str) -> int | None:
    text = str(fields.get(name) or "").strip()
    if not text:
        return None
    if text.startswith("-") and text[1:].isdigit():
        raise ValueError(f"{name} {text} must be zero or more — refused, nothing stored")
    if not text.isdigit():
        raise ValueError(f"{name} {text!r} is not a whole number of days entered by the user — refused, nothing stored")
    if len(text.lstrip("0")) > 18:
        raise ValueError(f"{name} {text!r} is too large to record — refused, nothing stored")
    return int(text)


def _decorate(row: dict[str, Any]) -> dict[str, Any]:
    amount = Decimal(row["amount"])
    if row["kind"] == "fixed":
        row["earned"] = amount
        row["earned_pct"] = Decimal("100.00")
        row["over_period"] = False
    else:
        total = int(row["total_days"])
        elapsed = int(row["elapsed_days"])
        row["over_period"] = elapsed > total
        with localcontext() as ctx:
            ctx.prec = max(50, len(amount.as_tuple().digits) + 20)
            row["earned"] = amount * min(elapsed, total) / total
            row["earned_pct"] = (row["earned"] / amount * 100).quantize(Decimal("0.01"))
    row["remaining"] = amount - row["earned"]
    return row


def _list_preliminaries(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _decorate(dict(r))
        for r in self.conn.execute(
            "SELECT * FROM preliminaries WHERE contract_id=? ORDER BY id",
            (contract_id,),
        )
    ]


def _get_preliminary(self: Store, record_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM preliminaries WHERE id=?", (record_id,)).fetchone()
    return _decorate(dict(row)) if row else None


@archived_guard("contract", "create_preliminary")
def _create_preliminary(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        description = _required(fields, "description")
        kind = str(fields.get("kind") or "").strip()
        if kind not in KINDS:
            raise ValueError(f"kind {kind!r} is not chosen — write fixed or time_related; refused, nothing stored")
        amount = _amount(fields)
        total_days = _days(fields, "total_days")
        elapsed_days = _days(fields, "elapsed_days")
        if kind == "fixed":
            if total_days is not None:
                raise ValueError(
                    "total_days is written for a fixed item — a fixed preliminaries "
                    "item is claimed in full and has no period; leave total_days "
                    "blank, refused, nothing stored"
                )
            if elapsed_days is not None:
                raise ValueError(
                    "elapsed_days is written for a fixed item — a fixed preliminaries "
                    "item is claimed in full and has no period; leave elapsed_days "
                    "blank, refused, nothing stored"
                )
        else:
            if total_days is None:
                raise ValueError(
                    "total_days is required for a time_related item — write the period "
                    "its price covers; refused, nothing stored"
                )
            if total_days == 0:
                raise ValueError("total_days 0 must be positive — refused, nothing stored")
            if elapsed_days is None:
                raise ValueError(
                    "elapsed_days is required for a time_related item — write the "
                    "period elapsed at this valuation; refused, nothing stored"
                )
        for row in _list_preliminaries(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"preliminaries item {reference} is the same item as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one item) — same reference twice refused, nothing stored"
                )
        period = f" {elapsed_days} of {total_days} days" if kind == "time_related" else ""
        return insert_entry(
            self.conn,
            "preliminaries",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                description,
                kind,
                str(amount),
                total_days,
                elapsed_days,
                f"recorded {reference} {description} {kind} amount {amount}{period}",
            ),
        )


@archived_guard("preliminary", "correct_preliminary")
def _correct_preliminary(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_preliminary(self, record_id)
        if not row:
            raise ValueError("preliminaries item not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"preliminaries item {row['reference']} is {row['status']}; it cannot be corrected")
        if row["kind"] != "time_related":
            raise ValueError(
                f"preliminaries item {row['reference']} is fixed and claimed in full; "
                "it has no elapsed period to correct — nothing changed"
            )
        elapsed_days = _days(fields, "elapsed_days")
        if elapsed_days is None:
            raise ValueError("elapsed_days is required — write the period elapsed at this valuation; nothing changed")
        history = (
            row["history"] + f"\nelapsed corrected {row['elapsed_days']} -> {elapsed_days} days: {reason}"
        ).strip()
        update_entry(self.conn, "preliminaries", ("elapsed_days", "history"), (elapsed_days, history), record_id)


@archived_guard("preliminary", "set_preliminary_status")
def _set_preliminary_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_preliminary(self, record_id)
        if not row:
            raise ValueError("preliminaries item not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"preliminaries item {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "preliminaries", ("status", "history"), (status, history), record_id)


def _preliminaries_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "cancelled": 0,
        "amount": ZERO,
        "earned": ZERO,
        "remaining": ZERO,
        "fixed_amount": ZERO,
        "fixed_earned": ZERO,
        "time_amount": ZERO,
        "time_earned": ZERO,
        "over_period_refs": [],
    }
    for row in _list_preliminaries(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        amount = Decimal(row["amount"])
        totals["amount"] += amount
        totals["earned"] += row["earned"]
        totals["remaining"] += row["remaining"]
        prefix = "fixed" if row["kind"] == "fixed" else "time"
        totals[f"{prefix}_amount"] += amount
        totals[f"{prefix}_earned"] += row["earned"]
        if row["over_period"]:
            totals["over_period_refs"].append(row["reference"])
    return totals

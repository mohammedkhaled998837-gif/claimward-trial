"""Retention release forecast: held now against expected releases.

Retention money is released in halves under GCC 50 (half at
completion, half after the defects period under GCC 50.2), but when
each amount is actually expected back is the engineer's own
forecast.  Each expected release tranche is recorded as the user
writes it: reference, a label in his words, the expected date and
the amount in Decimal.  The program invents no date or amount:
blanks are refused by name.  Held now is the
``retention_held_cum`` of the latest certified claim snapshot, the
same figure the portfolio shows; with no certified claim yet that
is named and held is recorded as zero, never guessed.  Planned
above held is named over-planned with the excess (it may cover
retention not yet withheld) rather than refused or hidden, and a
tranche is judged overdue only against an as-of date the user
writes.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import from_jsonable
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import expected_date_field, iso_or_compact_date, reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text
_expected_date = expected_date_field


ENTRY_FIELDS = (
    "reference",
    "label",
    "expected_date",
    "amount",
)


def _amount(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("amount") or "").strip()
    if not raw:
        raise ValueError("amount is required — write the expected release; refused, nothing stored")
    value = parse_decimal(raw, "amount")
    if value <= ZERO:
        raise ValueError(f"amount {value} must be positive — refused, nothing stored")
    return value


def _held_now(self: Store, contract_id: int) -> tuple[Decimal, bool]:
    row = self.conn.execute(
        "SELECT certified_snapshot_json FROM claims "
        "WHERE contract_id=? AND status='certified' "
        "AND certified_snapshot_json IS NOT NULL ORDER BY period_to DESC, id DESC LIMIT 1",
        (contract_id,),
    ).fetchone()
    if row is None:
        return ZERO, False
    summary = from_jsonable(json.loads(row["certified_snapshot_json"])).get("summary", {})
    return Decimal(summary.get("retention_held_cum", ZERO)), True


def _list_retention_forecast(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM retention_forecast WHERE contract_id=? ORDER BY expected_date, id",
            (contract_id,),
        )
    ]


def _get_retention_forecast(self: Store, record_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM retention_forecast WHERE id=?", (record_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_retention_forecast")
def _create_retention_forecast(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        label = _required(fields, "label")
        expected_date = _expected_date(fields)
        amount = _amount(fields)
        for row in _list_retention_forecast(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"retention forecast {reference} is the same tranche as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one tranche) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "retention_forecast",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                label,
                expected_date,
                str(amount),
                f"recorded {reference} {label} expected {expected_date} amount {amount}",
            ),
        )


@archived_guard("retention_forecast", "correct_retention_forecast")
def _correct_retention_forecast(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_retention_forecast(self, record_id)
        if not row:
            raise ValueError("retention forecast tranche not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"retention forecast {row['reference']} is {row['status']}; it cannot be corrected")
        expected_date = _expected_date(fields)
        amount = _amount(fields)
        history = (
            row["history"] + f"\ncorrected expected {row['expected_date']} -> {expected_date}, "
            f"amount {row['amount']} -> {amount}: {reason}"
        ).strip()
        update_entry(
            self.conn,
            "retention_forecast",
            ("expected_date", "amount", "history"),
            (expected_date, str(amount), history),
            record_id,
        )


@archived_guard("retention_forecast", "set_retention_forecast_status")
def _set_retention_forecast_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_retention_forecast(self, record_id)
        if not row:
            raise ValueError("retention forecast tranche not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"retention forecast {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "retention_forecast", ("status", "history"), (status, history), record_id)


def _retention_forecast_totals(self: Store, contract_id: int, as_of: str = "") -> dict[str, Any]:
    as_of = str(as_of or "").strip()
    if as_of:
        try:
            as_of = iso_or_compact_date(as_of).isoformat()
        except ValueError:
            raise ValueError(f"as_of {as_of!r} is not a date YYYY-MM-DD written by the user") from None
    held, held_recorded = _held_now(self, contract_id)
    totals: dict[str, Any] = {
        "held": held,
        "held_recorded": held_recorded,
        "as_of": as_of,
        "standing": 0,
        "cancelled": 0,
        "planned": ZERO,
        "overdue_count": 0,
        "overdue_amount": ZERO,
        "overdue_refs": [],
        "upcoming_amount": ZERO,
        "by_month": {},
    }
    for row in _list_retention_forecast(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        amount = Decimal(row["amount"])
        totals["planned"] += amount
        month = str(row["expected_date"])[:7]
        totals["by_month"][month] = totals["by_month"].get(month, ZERO) + amount
        if as_of and str(row["expected_date"]) < as_of:
            totals["overdue_count"] += 1
            totals["overdue_amount"] += amount
            totals["overdue_refs"].append(row["reference"])
        elif as_of:
            totals["upcoming_amount"] += amount
    totals["unplanned"] = held - totals["planned"]
    totals["over_planned"] = totals["planned"] - held if totals["planned"] > held else ZERO
    return totals

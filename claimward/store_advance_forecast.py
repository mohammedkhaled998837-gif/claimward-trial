"""Advance balance recovery forecast from future gross the user writes.

The advance itself is GCC 53: the amount and the recovery terms are
what the contract settings record, written by the user from his
contract.  Each future claim the engineer expects is recorded as he
writes it: reference, a label in his words, the expected period-end
date and the expected gross in Decimal.  The program invents no gross:
blanks are refused by name.  Recovery per future claim follows the
contract's recorded method — a fixed percentage of gross, proportional
to the advance percentage, equal instalments over the user-stated
number of claims, or a manual amount the user writes on each future
claim (required under the manual method, refused under any other so
it is never silently ignored) — rounded by the contract's rounding
rule and capped at the balance outstanding, so the advance is never
recovered twice.  The balance now is the ``advance_balance`` (plus any
instalment scheduled later) of the latest certified claim snapshot;
with no certified claim yet the whole advance recorded in the
contract settings is the balance, named as such.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import advance_total, from_jsonable
from .money import ZERO, Rounding, parse_decimal, pct_of
from .store_archive_guard import archived_guard
from .store_fields import expected_date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text
_expected_date = expected_date_field


ENTRY_FIELDS = (
    "reference",
    "label",
    "expected_date",
    "expected_gross",
    "manual_recovery",
)


def _expected_gross(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("expected_gross") or "").strip()
    if not raw:
        raise ValueError("expected_gross is required — write the future gross you expect; refused, nothing stored")
    value = parse_decimal(raw, "expected_gross")
    if value <= ZERO:
        raise ValueError(f"expected_gross {value} must be positive — refused, nothing stored")
    return value


def _manual_recovery(self: Store, contract_id: int, fields: dict[str, Any]) -> Decimal | None:
    contract = self.get_contract(contract_id)
    method = str(contract["advance_recovery_method"]) if contract else ""
    raw = str(fields.get("manual_recovery") or "").strip()
    if method == "manual":
        if not raw:
            raise ValueError(
                "manual_recovery is required — the contract recovers by an amount "
                "the user enters on each claim, so write it for this future claim; "
                "refused, nothing stored"
            )
        value = parse_decimal(raw, "manual_recovery")
        if value < ZERO:
            raise ValueError(f"manual_recovery {value} must not be negative — refused, nothing stored")
        return value
    if raw:
        raise ValueError(
            f"manual_recovery {raw} is written but the contract recovery method is "
            f"{method}, not manual — refused rather than silently ignored, nothing stored"
        )
    return None


def _balance_now(self: Store, contract_id: int) -> tuple[Decimal, bool]:
    row = self.conn.execute(
        "SELECT certified_snapshot_json FROM claims "
        "WHERE contract_id=? AND status='certified' "
        "AND certified_snapshot_json IS NOT NULL ORDER BY period_to DESC, id DESC LIMIT 1",
        (contract_id,),
    ).fetchone()
    if row is None:
        contract = self.get_contract(contract_id)
        return (advance_total(contract) if contract else ZERO), False
    summary = from_jsonable(json.loads(row["certified_snapshot_json"])).get("summary", {})
    balance = Decimal(summary.get("advance_balance", ZERO))
    balance += Decimal(summary.get("advance_scheduled_later", ZERO))
    return balance, True


def _list_advance_forecast(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM advance_forecast WHERE contract_id=? ORDER BY expected_date, id",
            (contract_id,),
        )
    ]


def _get_advance_forecast(self: Store, record_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM advance_forecast WHERE id=?", (record_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_advance_forecast")
def _create_advance_forecast(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        label = _required(fields, "label")
        expected_date = _expected_date(fields)
        gross = _expected_gross(fields)
        manual = _manual_recovery(self, contract_id, fields)
        for row in _list_advance_forecast(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"advance forecast {reference} is the same future claim as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one future claim) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "advance_forecast",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                label,
                expected_date,
                str(gross),
                str(manual) if manual is not None else None,
                f"recorded {reference} {label} expected {expected_date} gross {gross}"
                + (f" manual recovery {manual}" if manual is not None else ""),
            ),
        )


@archived_guard("advance_forecast", "correct_advance_forecast")
def _correct_advance_forecast(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_advance_forecast(self, record_id)
        if not row:
            raise ValueError("advance forecast future claim not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"advance forecast {row['reference']} is {row['status']}; it cannot be corrected")
        expected_date = _expected_date(fields)
        gross = _expected_gross(fields)
        manual = _manual_recovery(self, int(row["contract_id"]), fields)
        history = (
            row["history"] + f"\ncorrected expected {row['expected_date']} -> {expected_date}, "
            f"gross {row['expected_gross']} -> {gross}"
            + (
                f", manual recovery {row['manual_recovery']} -> {manual}"
                if manual is not None or row["manual_recovery"] is not None
                else ""
            )
            + f": {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE advance_forecast SET expected_date=?, expected_gross=?, manual_recovery=?, history=? WHERE id=?",
            (
                expected_date,
                str(gross),
                str(manual) if manual is not None else None,
                history,
                record_id,
            ),
        )
        self.conn.commit()


@archived_guard("advance_forecast", "set_advance_forecast_status")
def _set_advance_forecast_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_advance_forecast(self, record_id)
        if not row:
            raise ValueError("advance forecast future claim not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"advance forecast {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        self.conn.execute(
            "UPDATE advance_forecast SET status=?, history=? WHERE id=?",
            (status, history, record_id),
        )
        self.conn.commit()


def _recovery_for(contract: dict[str, Any], row: dict[str, Any], rnd: Rounding) -> Decimal:
    method = str(contract["advance_recovery_method"])
    gross = Decimal(row["expected_gross"])
    if method == "percent_of_gross":
        return rnd.money(pct_of(contract["advance_recovery_value"], gross))
    if method == "proportional":
        if contract["advance_kind"] == "percent":
            pct = Decimal(contract["advance_value"])
        else:
            amount = Decimal(contract["contract_amount"])
            pct = advance_total(contract) / amount * 100 if amount else ZERO
        return rnd.money(pct_of(pct, gross))
    if method == "equal_installments":
        count = Decimal(contract["advance_recovery_value"])
        return rnd.money(advance_total(contract) / count) if count else ZERO
    if method == "manual":
        return rnd.money(Decimal(row["manual_recovery"] or ZERO))
    raise ValueError(f"unknown advance recovery method: {method!r}")


def _advance_forecast_totals(self: Store, contract_id: int) -> dict[str, Any]:
    contract = self.get_contract(contract_id)
    if not contract:
        raise ValueError("contract not found")
    rnd = Rounding(contract["rounding_rule"])
    balance_now, balance_recorded = _balance_now(self, contract_id)
    balance_now = rnd.money(balance_now)
    remaining = balance_now
    totals: dict[str, Any] = {
        "balance_now": balance_now,
        "balance_recorded": balance_recorded,
        "method": str(contract["advance_recovery_method"]),
        "standing": 0,
        "cancelled": 0,
        "future_gross": ZERO,
        "future_recovery": ZERO,
        "remaining": remaining,
        "fully_recovered_at": "",
        "lines": [],
    }
    for row in _list_advance_forecast(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        gross = Decimal(row["expected_gross"])
        recovery = max(ZERO, min(remaining, _recovery_for(contract, row, rnd)))
        recovery = rnd.money(recovery)
        remaining = rnd.money(remaining - recovery)
        totals["future_gross"] += gross
        totals["future_recovery"] += recovery
        if remaining == ZERO and balance_now > ZERO and not totals["fully_recovered_at"]:
            totals["fully_recovered_at"] = row["reference"]
        totals["lines"].append(
            {
                "reference": row["reference"],
                "label": row["label"],
                "expected_date": row["expected_date"],
                "expected_gross": gross,
                "recovery": recovery,
                "balance_after": remaining,
            }
        )
    totals["remaining"] = remaining
    return totals

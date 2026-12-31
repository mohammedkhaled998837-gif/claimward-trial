"""Currency proportions register (SPD GCC 45.3).

Unless otherwise stated, all payments and deductions shall be
paid or charged in the proportions of currencies comprising the
Contract Price (GCC 45.3).  Each entry names one currency and its
proportion percent typed from the Contract -- never defaulted --
with its basis chosen explicitly: a proportion of the currencies
comprising the Contract Price, or otherwise stated, in which case
where it is stated must be named.  Standing proportions may not
total more than 100 percent; a total below 100 leaves the
remainder named unallocated, never invented as a currency.  A
split of an explicitly typed amount gives each standing currency
amount x percent / 100 in exact Decimal, with any unallocated
remainder named.  Correction and cancel/restore need a written
reason, are rechecked against the standing total and currency,
and history is preserved.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, refuse_duplicate_reference, update_entry

if TYPE_CHECKING:
    from .store import Store

PROPORTION_BASES = {
    "contract_price": "proportion of currencies comprising the Contract Price (GCC 45.3)",
    "otherwise_stated": "otherwise stated (GCC 45.3)",
}

_HUNDRED = Decimal("100")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "currency",
    "percent",
    "basis",
    "stated_reference",
)


def _percent(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("percent") or "").strip()
    if not raw:
        raise ValueError(
            "percent is required: the proportion is typed from the Contract, never defaulted — refused, nothing stored"
        )
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"percent {raw!r} is not a plain number — refused, nothing stored") from None
    if not value.is_finite() or value <= 0 or value > _HUNDRED:
        raise ValueError(f"percent {raw} must be above 0 and at most 100 — refused, nothing stored")
    return value


def _basis(fields: dict[str, Any]) -> tuple[str, str]:
    basis = str(fields.get("basis") or "").strip()
    if basis not in PROPORTION_BASES:
        raise ValueError(
            f"basis must be chosen explicitly as one of "
            f"{sorted(PROPORTION_BASES)} (got {basis!r}); whether the "
            "proportion is otherwise stated is never guessed — "
            "refused, nothing stored"
        )
    stated = str(fields.get("stated_reference") or "").strip()
    if basis == "otherwise_stated" and not stated:
        raise ValueError(
            "stated_reference is required: GCC 45.3 applies the "
            "Contract Price proportions unless otherwise stated, so "
            "where this proportion is stated must be named — "
            "refused, nothing stored"
        )
    if basis == "contract_price" and stated:
        raise ValueError(
            f"stated_reference {stated} named but the basis is the "
            "proportions of currencies comprising the Contract Price "
            "(GCC 45.3); choose otherwise_stated if it is stated "
            "elsewhere — refused, nothing stored"
        )
    too_long = name_too_long("stated_reference", stated) if stated else None
    if too_long:
        raise ValueError(too_long)
    return basis, stated


def _fmt(value: Decimal) -> str:
    return format(value.normalize(), "f")


def proportion_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["basis"] == "otherwise_stated":
        return (
            f"{row['currency']} {_fmt(Decimal(row['percent']))}% otherwise "
            f"stated in {row['stated_reference']} — GCC 45.3"
        )
    return (
        f"{row['currency']} {_fmt(Decimal(row['percent']))}% of the "
        "currencies comprising the Contract Price — payments and "
        "deductions in this proportion (GCC 45.3)"
    )


def _list_currency_proportions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM currency_proportions WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_currency_proportion(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM currency_proportions WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing(self: Store, contract_id: int, exclude_id: int = 0) -> list[dict[str, Any]]:
    return [
        r for r in _list_currency_proportions(self, contract_id) if r["status"] == "standing" and r["id"] != exclude_id
    ]


def _check_total(self: Store, contract_id: int, currency: str, percent: Decimal, exclude_id: int = 0) -> None:
    rows = _standing(self, contract_id, exclude_id)
    for row in rows:
        if identity_key(row["currency"]) == identity_key(currency):
            raise ValueError(
                f"currency {currency} already has a standing proportion "
                f"{row['reference']} ({row['currency']} "
                f"{_fmt(Decimal(row['percent']))}%); correct that entry "
                "instead — refused, nothing stored"
            )
    total = sum((Decimal(r["percent"]) for r in rows), Decimal("0")) + percent
    if total > _HUNDRED:
        raise ValueError(
            f"standing proportions would total {_fmt(total)}%, above "
            "100%; payments and deductions are paid or charged in "
            "the proportions of currencies comprising the Contract "
            "Price (GCC 45.3) — refused, nothing stored"
        )


@archived_guard("contract", "create_currency_proportion")
def _create_currency_proportion(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        currency = _required(fields, "currency")
        percent = _percent(fields)
        basis, stated = _basis(fields)
        refuse_duplicate_reference(_list_currency_proportions(self, contract_id), reference)
        _check_total(self, contract_id, currency, percent)
        return insert_entry(
            self.conn,
            "currency_proportions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                currency,
                _fmt(percent),
                basis,
                stated,
                f"{currency} {_fmt(percent)}% ({basis})" + (f", stated in {stated}" if stated else ""),
            ),
        )


@archived_guard("currency_proportion", "correct_currency_proportion")
def _correct_currency_proportion(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_currency_proportion(self, entry_id)
        if not row:
            raise ValueError("currency proportion entry not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"entry {row['reference']} is {row['status']} — nothing changed")
        percent = _percent(fields)
        basis, stated = _basis(fields)
        reason = _reason(str(fields.get("reason") or ""))
        _check_total(self, row["contract_id"], row["currency"], percent, exclude_id=entry_id)
        history = (
            row["history"]
            + f"\ncorrected to {_fmt(percent)}% ({basis})"
            + (f", stated in {stated}" if stated else "")
            + f" (was {row['percent']}% {row['basis']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "currency_proportions",
            ("percent", "basis", "stated_reference", "history"),
            (_fmt(percent), basis, stated, history),
            entry_id,
        )


@archived_guard("currency_proportion", "set_currency_proportion_status")
def _set_currency_proportion_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_currency_proportion(self, entry_id)
        if not row:
            raise ValueError("currency proportion entry not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"entry {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            _check_total(
                self,
                row["contract_id"],
                row["currency"],
                Decimal(row["percent"]),
                exclude_id=entry_id,
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "currency_proportions", ("status", "history"), (status, history), entry_id)


def _currency_proportion_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = _standing(self, contract_id)
    total = sum((Decimal(r["percent"]) for r in rows), Decimal("0"))
    return {
        "standing": len(rows),
        "total_percent": total,
        "remaining_percent": _HUNDRED - total,
        "complete": total == _HUNDRED,
        "otherwise_stated": sum(1 for r in rows if r["basis"] == "otherwise_stated"),
    }


def _split_currency_proportions(self: Store, contract_id: int, amount_raw: str) -> dict[str, Any]:
    raw = str(amount_raw or "").strip()
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"split amount {raw!r} is not a plain number") from None
    if not amount.is_finite():
        raise ValueError(f"split amount {raw!r} is not a plain number")
    rows = _standing(self, contract_id)
    shares = [
        {
            "currency": r["currency"],
            "percent": Decimal(r["percent"]),
            "share": amount * Decimal(r["percent"]) / _HUNDRED,
        }
        for r in rows
    ]
    allocated = sum((s["share"] for s in shares), Decimal("0"))
    return {"amount": amount, "shares": shares, "unallocated": amount - allocated}

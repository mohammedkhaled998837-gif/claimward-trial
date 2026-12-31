"""Retention guarantee substitution register (SPD GCC 50.2).

The Contractor may substitute retention money with an
"on demand" Bank guarantee (GCC 50.2).

Each entry is one retention amount recorded in the month.
The retention amount is Decimal money with a named currency,
and no amount or currency is invented.  Substitution state is
chosen explicitly, never defaulted: substituted carries the
guarantee reference, the bank as typed, the guarantee amount
and its date (not before the record date), and is named
retention money substituted with an on-demand bank guarantee
against GCC 50.2; a guarantee below the retention amount
names the uncovered remainder and a guarantee above it names
the excess -- the clause states no equal-amount rule, so
neither is refused.  not_yet carries no guarantee fields and
is named retention money still held, which may be substituted
against GCC 50.2, with no period invented.  Correction of
the substitution state and cancel/restore need a written
reason and history is preserved.  Money is Decimal end to
end, stored as TEXT, and totals are per currency, never
mixed.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, money_field, reason_text, required_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")
_money = partial(money_field, positive="positive_after")


ENTRY_FIELDS = (
    "reference",
    "retention_amount",
    "currency",
    "record_date",
    "substitution_state",
    "guarantee_reference",
    "bank",
    "guarantee_amount",
    "guarantee_date",
)


def _substitution(fields: dict[str, Any], record_date: str) -> tuple[str, str, str, str, str]:
    state = str(fields.get("substitution_state") or "").strip()
    if state not in ("substituted", "not_yet"):
        raise ValueError(
            f"substitution_state must be chosen explicitly as substituted or "
            f"not_yet (got {state!r}); substitution is never "
            "assumed — refused, nothing stored"
        )
    guarantee_reference = str(fields.get("guarantee_reference") or "").strip()
    bank = str(fields.get("bank") or "").strip()
    guarantee_amount = str(fields.get("guarantee_amount") or "").strip()
    guarantee_date = str(fields.get("guarantee_date") or "").strip()
    if state == "not_yet":
        if guarantee_reference or bank or guarantee_amount or guarantee_date:
            raise ValueError(
                "not_yet carries no guarantee fields; name it substituted or clear them — refused, nothing stored"
            )
        return state, "", "", "", ""
    reference = _required(fields, "guarantee_reference")
    bank_name = _required(fields, "bank")
    amount = _money(fields, "guarantee_amount")
    issued = _date(fields, "guarantee_date")
    if issued < record_date:
        raise ValueError(f"guarantee_date {issued} is before record_date {record_date} — refused, nothing stored")
    return state, reference, bank_name, format(amount, "f"), issued


def retention_substitutions_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    retention = Decimal(row["retention_amount"])
    currency = row["currency"]
    if row["substitution_state"] == "not_yet":
        standing = (
            f"retention money {currency} {format(retention, 'f')} "
            "still held; it may be substituted with an on-demand "
            "bank guarantee against GCC 50.2"
        )
    else:
        guarantee = Decimal(row["guarantee_amount"])
        standing = (
            f"retention money {currency} {format(retention, 'f')} "
            f"substituted with on-demand bank guarantee "
            f"{row['guarantee_reference']} from {row['bank']} for "
            f"{currency} {format(guarantee, 'f')} against GCC 50.2"
        )
        if guarantee < retention:
            standing += (
                f"; uncovered {currency} "
                f"{format(retention - guarantee, 'f')} of the "
                "retention amount is not covered by the guarantee"
            )
        elif guarantee > retention:
            standing += (
                f"; the guarantee exceeds the retention amount by {currency} {format(guarantee - retention, 'f')}"
            )
    return f"{row['reference']}: {standing}"


def _list_retention_substitutions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM retention_substitutions WHERE contract_id=? ORDER BY record_date, reference, id",
            (contract_id,),
        )
    ]


def _get_retention_substitutions(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM retention_substitutions WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_retention_substitutions(self, entry_id), "retention substitution")


@archived_guard("contract", "create_retention_substitutions")
def _create_retention_substitutions(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        retention = _money(fields, "retention_amount")
        currency = _required(fields, "currency")
        record_date = _date(fields, "record_date")
        state, g_ref, bank, g_amount, g_date = _substitution(fields, record_date)
        refuse_duplicate_reference(_list_retention_substitutions(self, contract_id), reference)
        history = f"retention {currency} {format(retention, 'f')} {record_date}; substitution {state}"
        return insert_entry(
            self.conn,
            "retention_substitutions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                format(retention, "f"),
                currency,
                record_date,
                state,
                g_ref,
                bank,
                g_amount,
                g_date,
                history,
            ),
        )


@archived_guard("retention_substitutions", "correct_retention_substitutions")
def _correct_retention_substitutions(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        state, g_ref, bank, g_amount, g_date = _substitution(fields, row["record_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected substitution (was {row['substitution_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "retention_substitutions",
            ("substitution_state", "guarantee_reference", "bank", "guarantee_amount", "guarantee_date", "history"),
            (state, g_ref, bank, g_amount, g_date, history),
            entry_id,
        )


@archived_guard("retention_substitutions", "set_retention_substitutions_status")
def _set_retention_substitutions_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "retention_substitutions",
            _get_retention_substitutions(self, entry_id),
            status,
            reason,
            "retention substitution",
        )


def _retention_substitutions_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_retention_substitutions(self, contract_id) if r["status"] == "standing"]
    retention_by: dict[str, Decimal] = {}
    guarantee_by: dict[str, Decimal] = {}
    not_yet_by: dict[str, Decimal] = {}
    for row in rows:
        retention_by[row["currency"]] = retention_by.get(row["currency"], Decimal(0)) + Decimal(row["retention_amount"])
        if row["substitution_state"] == "substituted":
            guarantee_by[row["currency"]] = guarantee_by.get(row["currency"], Decimal(0)) + Decimal(
                row["guarantee_amount"]
            )
        else:
            not_yet_by[row["currency"]] = not_yet_by.get(row["currency"], Decimal(0)) + Decimal(row["retention_amount"])
    return {
        "standing": len(rows),
        "substituted": sum(1 for r in rows if r["substitution_state"] == "substituted"),
        "not_yet": sum(1 for r in rows if r["substitution_state"] == "not_yet"),
        "retention_by_currency": retention_by,
        "guarantee_by_currency": guarantee_by,
        "not_yet_by_currency": not_yet_by,
    }

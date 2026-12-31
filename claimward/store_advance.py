"""Staged advance instalments (SPD PCC GCC 53.1 amount(s)/date(s)).

Each instalment is a named record: reference, amount and date, all
entered by the engineer from the PCC/bank advice.  Nothing is
defaulted.  A recorded instalment can be corrected, cancelled and
restored from the screen with a written reason; history is kept.
Once any instalment record exists it is the advance record, so the
legacy single advance setting is never double-counted with it.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


ENTRY_FIELDS = (
    "reference",
    "amount",
    "instalment_date",
)


def _validated(fields: dict[str, Any]) -> tuple[str, Decimal, str]:
    reference = str(fields.get("reference") or "").strip()
    if not reference:
        raise ValueError("reference is required — refused, nothing stored")
    too_long = name_too_long("reference", reference)
    if too_long:
        raise ValueError(too_long)
    raw_amount = str(fields.get("amount") or "").strip()
    if not raw_amount:
        raise ValueError("amount is required — refused, nothing stored")
    amount = parse_decimal(raw_amount, "amount")
    if amount <= 0:
        raise ValueError(f"amount {amount} must be above zero — refused, nothing stored")
    raw_date = str(fields.get("instalment_date") or "").strip()
    if not raw_date:
        raise ValueError("instalment_date is required — refused, nothing stored")
    instalment_date = parse_date(raw_date, "instalment_date")
    return reference, amount, instalment_date


def _check_duplicate(self: Store, contract_id: int, reference: str, exclude_id: int | None = None) -> None:
    for row in _list_advance_instalments(self, contract_id):
        if row["id"] != exclude_id and identity_key(row["reference"]) == identity_key(reference):
            raise ValueError(
                f"advance instalment {reference} is the same instalment as "
                f"recorded {row['reference']} (case/space/invisible variants "
                "are one instalment) — same reference twice refused, "
                "nothing stored"
            )


def _list_advance_instalments(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM advance_instalments WHERE contract_id=? ORDER BY instalment_date, id",
            (contract_id,),
        )
    ]


def _get_advance_instalment(self: Store, instalment_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM advance_instalments WHERE id=?", (instalment_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_advance_instalment")
def _create_advance_instalment(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference, amount, instalment_date = _validated(fields)
        _check_duplicate(self, contract_id, reference)
        return insert_entry(
            self.conn,
            "advance_instalments",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                str(amount),
                instalment_date,
                f"recorded {reference} {amount} on {instalment_date}",
            ),
        )


def _require(self: Store, instalment_id: int) -> dict[str, Any]:
    row = _get_advance_instalment(self, instalment_id)
    if not row:
        raise ValueError("advance instalment not found — nothing changed")
    return row


_reason = partial(reason_field, arabic_required=True)


@archived_guard("advance_instalment", "correct_advance_instalment")
def _correct_advance_instalment(self: Store, instalment_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _require(self, instalment_id)
        reference, amount, instalment_date = _validated(fields)
        reason = _reason(fields)
        _check_duplicate(self, row["contract_id"], reference, exclude_id=instalment_id)
        history = (
            row["history"] + f"\ncorrected {row['reference']} {row['amount']} on "
            f"{row['instalment_date']} -> {reference} {amount} on "
            f"{instalment_date}: {reason}"
        )
        update_entry(
            self.conn,
            "advance_instalments",
            ("reference", "amount", "instalment_date", "history"),
            (reference, str(amount), instalment_date, history),
            instalment_id,
        )


@archived_guard("advance_instalment", "set_advance_instalment_status")
def _set_advance_instalment_status(self: Store, instalment_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _require(self, instalment_id)
        reason = _reason({"reason": reason})
        allowed = {"cancelled": "recorded", "recorded": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"advance instalment {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "advance_instalments", ("status", "history"), (status, history), instalment_id)


def _guarantee_validated(fields: dict[str, Any]) -> tuple[str, str, Decimal, str, str]:
    reference = str(fields.get("reference") or "").strip()
    if not reference:
        raise ValueError("reference is required — refused, nothing stored")
    bank = str(fields.get("bank") or "").strip()
    if not bank:
        raise ValueError("bank is required — refused, nothing stored")
    for field, value in (("reference", reference), ("bank", bank)):
        too_long = name_too_long(field, value)
        if too_long:
            raise ValueError(too_long)
    raw_amount = str(fields.get("amount") or "").strip()
    if not raw_amount:
        raise ValueError("amount is required — refused, nothing stored")
    amount = parse_decimal(raw_amount, "amount")
    if amount <= 0:
        raise ValueError(f"amount {amount} must be above zero — refused, nothing stored")
    raw_issue = str(fields.get("issue_date") or "").strip()
    if not raw_issue:
        raise ValueError("issue_date is required — refused, nothing stored")
    issue_date = parse_date(raw_issue, "issue_date")
    raw_expiry = str(fields.get("expiry_date") or "").strip()
    if not raw_expiry:
        raise ValueError("expiry_date is required — refused, nothing stored")
    expiry_date = parse_date(raw_expiry, "expiry_date")
    if expiry_date < issue_date:
        raise ValueError(f"expiry_date {expiry_date} is before issue_date {issue_date} — refused, nothing stored")
    return reference, bank, amount, issue_date, expiry_date


def _list_advance_guarantees(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM advance_guarantees WHERE contract_id=? ORDER BY issue_date, id",
            (contract_id,),
        )
    ]


def _get_advance_guarantee(self: Store, guarantee_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM advance_guarantees WHERE id=?", (guarantee_id,)).fetchone()
    return dict(row) if row else None


def _check_guarantee_duplicate(self: Store, contract_id: int, reference: str, exclude_id: int | None = None) -> None:
    for row in _list_advance_guarantees(self, contract_id):
        if row["id"] != exclude_id and identity_key(row["reference"]) == identity_key(reference):
            raise ValueError(
                f"advance guarantee {reference} is the same guarantee as "
                f"recorded {row['reference']} (case/space/invisible variants "
                "are one guarantee) — same reference twice refused, "
                "nothing stored"
            )


@archived_guard("contract", "create_advance_guarantee")
def _create_advance_guarantee(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference, bank, amount, issue_date, expiry_date = _guarantee_validated(fields)
        _check_guarantee_duplicate(self, contract_id, reference)
        return insert_entry(
            self.conn,
            "advance_guarantees",
            ("contract_id", "reference", "bank", "amount", "issue_date", "expiry_date", "history"),
            (
                contract_id,
                reference,
                bank,
                str(amount),
                issue_date,
                expiry_date,
                f"recorded {reference} {amount} {bank} {issue_date}..{expiry_date}",
            ),
        )


def _require_guarantee(self: Store, guarantee_id: int) -> dict[str, Any]:
    row = _get_advance_guarantee(self, guarantee_id)
    if not row:
        raise ValueError("advance guarantee not found — nothing changed")
    return row


@archived_guard("advance_guarantee", "correct_advance_guarantee")
def _correct_advance_guarantee(self: Store, guarantee_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _require_guarantee(self, guarantee_id)
        reference, bank, amount, issue_date, expiry_date = _guarantee_validated(fields)
        reason = _reason(fields)
        _check_guarantee_duplicate(self, row["contract_id"], reference, exclude_id=guarantee_id)
        history = (
            row["history"] + f"\ncorrected {row['reference']} {row['amount']} {row['bank']} "
            f"{row['issue_date']}..{row['expiry_date']} -> {reference} {amount} {bank} "
            f"{issue_date}..{expiry_date}: {reason}"
        )
        update_entry(
            self.conn,
            "advance_guarantees",
            ("reference", "bank", "amount", "issue_date", "expiry_date", "history"),
            (reference, bank, str(amount), issue_date, expiry_date, history),
            guarantee_id,
        )


@archived_guard("advance_guarantee", "set_advance_guarantee_status")
def _set_advance_guarantee_status(self: Store, guarantee_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _require_guarantee(self, guarantee_id)
        reason = _reason({"reason": reason})
        allowed = {"cancelled": "recorded", "recorded": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"advance guarantee {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "advance_guarantees", ("status", "history"), (status, history), guarantee_id)

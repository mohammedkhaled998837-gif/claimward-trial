"""Commission disclosure register (SPD GCC 25.2).

The Employer requires the Contractor to disclose any
commissions or fees that may have been paid or are to be
paid to agents or any other party with respect to the
bidding process or execution of the Contract.  The
information disclosed must include at least the name and
address of the agent or other party, the amount and
currency, and the purpose of the commission, gratuity or
fee (GCC 25.2; GCC 25.1 requires compliance with the Bank's
Anti-Corruption Guidelines and sanctions framework).

Each entry records the kind (commission, gratuity or fee),
the stage (bidding process or execution) and whether it has
been paid or is to be paid, all chosen explicitly and never
defaulted, with the agent's name and address, the amount as
an exact Decimal in a named currency, the purpose and the
disclosure date.  A paid entry names its paid date; an entry
to be paid carries no paid date until payment is recorded.
Totals are kept by currency and payment state separately:
currencies are never mixed or converted.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "commission": "commission",
    "gratuity": "gratuity",
    "fee": "fee",
}

STAGES = {
    "bidding": "bidding process",
    "execution": "execution of the Contract",
}

PAYMENT_STATES = {
    "paid": "paid",
    "to_be_paid": "to be paid",
}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "stage",
    "agent_name",
    "agent_address",
    "amount",
    "currency",
    "purpose",
    "payment_state",
    "paid_date",
    "disclosed_date",
)


def _amount(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("amount") or "").strip()
    if not raw:
        raise ValueError("amount is required — write the amount explicitly (write 0); refused, nothing stored")
    amount = parse_decimal(raw, "amount")
    if amount < 0:
        raise ValueError(f"amount {amount} is negative — refused, nothing stored")
    return amount


def _list_commissions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "commissions", contract_id, "disclosed_date")


def _get_commission(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "commissions", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_commission(self, entry_id), "commission")


@archived_guard("contract", "create_commission")
def _create_commission(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        stage = _choice(fields, "stage", STAGES)
        agent_name = _required(fields, "agent_name")
        agent_address = _required(fields, "agent_address")
        amount = _amount(fields)
        currency = _required(fields, "currency")
        purpose = _required(fields, "purpose")
        payment_state = _choice(fields, "payment_state", PAYMENT_STATES)
        disclosed = _date(fields, "disclosed_date")
        raw_paid = str(fields.get("paid_date") or "").strip()
        if payment_state == "paid":
            paid_date: str | None = _date(fields, "paid_date")
        elif raw_paid:
            raise ValueError(
                "paid_date was given for an entry to be paid; record "
                "the payment when it happens — refused, nothing stored"
            )
        else:
            paid_date = None
        refuse_duplicate_reference(_list_commissions(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "commissions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                stage,
                agent_name,
                agent_address,
                str(amount),
                currency,
                purpose,
                payment_state,
                paid_date,
                disclosed,
                f"{kind} {amount} {currency} to {agent_name} ({stage}, "
                f"{payment_state}) disclosed {disclosed}: {purpose}",
            ),
        )


@archived_guard("commission", "record_commission_paid")
def _record_commission_paid(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["payment_state"] == "paid":
            raise ValueError(
                f"entry {row['reference']} is already paid on "
                f"{row['paid_date']}; withdraw that payment with a "
                "reason before recording another — nothing changed"
            )
        paid_date = _date(fields, "paid_date")
        history = (row["history"] + f"\npaid {paid_date}").strip()
        self.conn.execute(
            "UPDATE commissions SET payment_state='paid', paid_date=?, history=? WHERE id=?",
            (paid_date, history, entry_id),
        )
        self.conn.commit()


@archived_guard("commission", "withdraw_commission_paid")
def _withdraw_commission_paid(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_commission(self, entry_id)
        if not row:
            raise ValueError("commission entry not found — nothing changed")
        reason = _reason(reason)
        if row["payment_state"] != "paid":
            raise ValueError(
                f"entry {row['reference']} is to be paid; there is no payment to withdraw — nothing changed"
            )
        history = (row["history"] + f"\npayment withdrawn (was paid {row['paid_date']}): {reason}").strip()
        self.conn.execute(
            "UPDATE commissions SET payment_state='to_be_paid', paid_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("commission", "correct_commission")
def _correct_commission(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        agent_name = _required(fields, "agent_name")
        agent_address = _required(fields, "agent_address")
        purpose = _required(fields, "purpose")
        amount = _amount(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected agent/address/purpose/amount (was {row['agent_name']}, "
            f"{row['agent_address']}, {row['purpose']}, {row['amount']} "
            f"{row['currency']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "commissions",
            ("agent_name", "agent_address", "purpose", "amount", "history"),
            (agent_name, agent_address, purpose, str(amount), history),
            entry_id,
        )


@archived_guard("commission", "set_commission_status")
def _set_commission_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "commissions", _get_commission(self, entry_id), status, reason, "commission")


def commission_standing(row: dict[str, Any]) -> str:
    """Named standing of one disclosed entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["payment_state"] == "paid":
        return f"disclosed {row['disclosed_date']}, paid {row['paid_date']} (GCC 25.2)"
    return f"disclosed {row['disclosed_date']}, to be paid (GCC 25.2)"


def _commission_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "bidding": 0,
        "execution": 0,
        "paid": 0,
        "to_be_paid": 0,
        "by_currency_state": {},
    }
    for row in _list_commissions(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        totals[row["stage"]] += 1
        totals[row["payment_state"]] += 1
        key = (row["currency"], row["payment_state"])
        totals["by_currency_state"][key] = totals["by_currency_state"].get(key, Decimal("0")) + Decimal(row["amount"])
    return totals

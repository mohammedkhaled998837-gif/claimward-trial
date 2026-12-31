"""Bid exchange rates register (SPD GCC 48.1).

Where payments are made in currencies other than the currency
of the Employer's country specified in the PCC, the exchange
rates used for calculating the amounts to be paid shall be
the exchange rates stated in the Contractor's Bid (GCC 48.1).

Each entry names the payment currency and the Employer-country
currency explicitly (never defaulted; the same currency is
refused named, because GCC 48.1 covers only other currencies),
the bid rate as a positive Decimal, and its basis chosen
explicitly -- employer-country units per one payment unit, or
payment units per one employer-country unit -- so the
direction is never guessed.  The bid reference and bid date
are recorded.  One standing rate per payment currency per
contract; a duplicate (case/space/invisible variants are one
currency) is refused named and nothing is stored.  Correction
and cancel/restore need a written reason and history is
preserved.  Converting an amount in a recorded payment
currency into the Employer-country currency uses the bid rate
per its stated basis and names GCC 48.1; an unrecorded
currency is refused named and no rate is invented.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

RATE_BASES = {
    "employer_per_payment": "Employer-country currency units per 1 payment-currency unit",
    "payment_per_employer": "payment-currency units per 1 Employer-country currency unit",
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "payment_currency",
    "employer_currency",
    "rate",
    "rate_basis",
    "bid_reference",
    "bid_date",
)


def _rate(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("rate") or "").strip()
    if not raw:
        raise ValueError("rate is required — refused, nothing stored")
    rate = parse_decimal(raw, "rate")
    if rate <= 0:
        raise ValueError(
            f"rate {rate} is not above zero; a bid exchange rate must be positive — refused, nothing stored"
        )
    return rate


def rate_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted, not used"
    return (
        f"bid exchange rate {row['rate']} ({RATE_BASES[row['rate_basis']]}) "
        f"for payments in {row['payment_currency']} against "
        f"{row['employer_currency']}, stated in the Contractor's Bid "
        f"({row['bid_reference']}, {row['bid_date']}) — the rate used "
        "for calculating amounts to be paid under GCC 48.1"
    )


def _list_bid_exchange_rates(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM bid_exchange_rates WHERE contract_id=? ORDER BY payment_currency, id",
            (contract_id,),
        )
    ]


def _get_bid_exchange_rate(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM bid_exchange_rates WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_bid_exchange_rate(self, entry_id), "bid exchange rate")


@archived_guard("contract", "create_bid_exchange_rate")
def _create_bid_exchange_rate(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        payment_currency = _required(fields, "payment_currency")
        employer_currency = _required(fields, "employer_currency")
        if identity_key(payment_currency) == identity_key(employer_currency):
            raise ValueError(
                f"payment_currency {payment_currency} is the Employer-country "
                f"currency {employer_currency}; GCC 48.1 covers payments in "
                "other currencies only — refused, nothing stored"
            )
        rate = _rate(fields)
        basis = str(fields.get("rate_basis") or "").strip()
        if basis not in RATE_BASES:
            raise ValueError(
                f"rate_basis must be chosen explicitly as one of "
                f"{sorted(RATE_BASES)} (got {basis!r}); the direction of "
                "the rate is never guessed — refused, nothing stored"
            )
        bid_reference = _required(fields, "bid_reference")
        bid_date = parse_date(_required(fields, "bid_date"), "bid_date")
        for row in _list_bid_exchange_rates(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
            if row["status"] == "standing" and identity_key(row["payment_currency"]) == identity_key(payment_currency):
                raise ValueError(
                    f"a standing bid rate for {row['payment_currency']} is "
                    f"already recorded ({row['reference']}); correct it with "
                    "a reason instead — duplicate currency refused, "
                    "nothing stored"
                )
        return insert_entry(
            self.conn,
            "bid_exchange_rates",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                payment_currency,
                employer_currency,
                str(rate),
                basis,
                bid_reference,
                bid_date,
                f"{payment_currency} against {employer_currency} at bid rate "
                f"{rate} ({basis}), Bid {bid_reference} {bid_date}",
            ),
        )


@archived_guard("bid_exchange_rate", "correct_bid_exchange_rate")
def _correct_bid_exchange_rate(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        rate = _rate(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected bid rate (was {row['rate']}): {reason}").strip()
        update_entry(self.conn, "bid_exchange_rates", ("rate", "history"), (str(rate), history), entry_id)


@archived_guard("bid_exchange_rate", "set_bid_exchange_rate_status")
def _set_bid_exchange_rate_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_bid_exchange_rate(self, entry_id)
        if not row:
            raise ValueError("bid exchange rate entry not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"entry {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            for other in _list_bid_exchange_rates(self, row["contract_id"]):
                if (
                    other["id"] != entry_id
                    and other["status"] == "standing"
                    and identity_key(other["payment_currency"]) == identity_key(row["payment_currency"])
                ):
                    raise ValueError(
                        f"a standing bid rate for {other['payment_currency']} "
                        f"is already recorded ({other['reference']}); cancel "
                        "it before restoring this one — nothing changed"
                    )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "bid_exchange_rates", ("status", "history"), (status, history), entry_id)


def _convert_bid_exchange(self: Store, contract_id: int, payment_currency: str, amount: Decimal) -> dict[str, Any]:
    for row in _list_bid_exchange_rates(self, contract_id):
        if row["status"] == "standing" and identity_key(row["payment_currency"]) == identity_key(payment_currency):
            rate = Decimal(row["rate"])
            if row["rate_basis"] == "employer_per_payment":
                converted = amount * rate
            else:
                converted = amount / rate
            return {
                "payment_currency": row["payment_currency"],
                "employer_currency": row["employer_currency"],
                "amount": format(amount, "f"),
                "rate": row["rate"],
                "rate_basis": row["rate_basis"],
                "converted": format(converted, "f"),
                "standing": (
                    f"{format(amount, 'f')} {row['payment_currency']} = {format(converted, 'f')} "
                    f"{row['employer_currency']} at the bid exchange rate "
                    f"{row['rate']} ({row['rate_basis']}) stated in the "
                    f"Contractor's Bid ({row['bid_reference']}) — GCC 48.1"
                ),
            }
    raise ValueError(
        f"no standing bid exchange rate recorded for {payment_currency}; "
        "GCC 48.1 uses the rate stated in the Contractor's Bid and none "
        "is invented — refused, nothing converted"
    )


def _bid_exchange_rate_totals(self: Store, contract_id: int) -> dict[str, Any]:
    currencies = sorted(
        row["payment_currency"] for row in _list_bid_exchange_rates(self, contract_id) if row["status"] == "standing"
    )
    return {"standing": len(currencies), "currencies": currencies}

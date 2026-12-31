"""Contract exchange rates register (SPD GCC 43.1).

When the Program is updated, the updated cash flow forecast shall
include different currencies, as defined in the Contract,
converted as necessary using the Contract exchange rates
(GCC 43.1).  Each entry records one Contract exchange rate as
written in the Contract: the two currencies named explicitly
(never defaulted, and the same currency on both sides refused,
because conversion is between different currencies), the rate as
a positive Decimal, its basis chosen explicitly -- to-currency
units per one from-currency unit, or from-currency units per one
to-currency unit -- so the direction is never guessed, and the
source reference and date in the Contract.  One standing rate per
currency pair per contract (either direction; a second standing
rate for the same pair would make conversion ambiguous).
Correction and cancel/restore need a written reason and history
is preserved.  Converting uses the standing rate per its stated
basis and names GCC 43.1; an unrecorded pair is refused named
and no rate is invented.  These are the Contract rates for
forecast conversion, not the bid rates of GCC 48.1.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

RATE_BASES = {
    "to_per_from": ("to-currency units per 1 from-currency unit"),
    "from_per_to": ("from-currency units per 1 to-currency unit"),
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "from_currency",
    "to_currency",
    "rate",
    "rate_basis",
    "source_reference",
    "rate_date",
)


def _rate(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("rate") or "").strip()
    if not raw:
        raise ValueError("rate is required — refused, nothing stored")
    rate = parse_decimal(raw, "rate")
    if rate <= 0:
        raise ValueError(
            f"rate {rate} is not above zero; a Contract exchange rate must be positive — refused, nothing stored"
        )
    return rate


_date = partial(date_field, parser="iso")


def contract_exchange_rate_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted, not used"
    return (
        f"Contract exchange rate {row['rate']} "
        f"({RATE_BASES[row['rate_basis']]}) from {row['from_currency']} "
        f"to {row['to_currency']}, as written in the Contract "
        f"({row['source_reference']}, {row['rate_date']}) — the rate "
        "used for converting forecast currencies under GCC 43.1"
    )


def _list_contract_exchange_rates(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM contract_exchange_rates WHERE contract_id=? ORDER BY from_currency, to_currency, id",
            (contract_id,),
        )
    ]


def _get_contract_exchange_rate(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM contract_exchange_rates WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_contract_exchange_rate(self, entry_id), "contract exchange rate")


def _pair(row: dict[str, Any]) -> frozenset[str]:
    return frozenset((identity_key(row["from_currency"]), identity_key(row["to_currency"])))


@archived_guard("contract", "create_contract_exchange_rate")
def _create_contract_exchange_rate(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        from_currency = _required(fields, "from_currency")
        to_currency = _required(fields, "to_currency")
        if identity_key(from_currency) == identity_key(to_currency):
            raise ValueError(
                f"from_currency {from_currency} is the to_currency "
                f"{to_currency}; GCC 43.1 conversion is between "
                "different currencies — refused, nothing stored"
            )
        rate = _rate(fields)
        basis = str(fields.get("rate_basis") or "").strip()
        if basis not in RATE_BASES:
            raise ValueError(
                f"rate_basis must be chosen explicitly as one of "
                f"{sorted(RATE_BASES)} (got {basis!r}); the direction "
                "of the rate is never guessed — refused, nothing stored"
            )
        source_reference = _required(fields, "source_reference")
        rate_date = _date(fields, "rate_date")
        pair = frozenset((identity_key(from_currency), identity_key(to_currency)))
        for row in _list_contract_exchange_rates(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants "
                    "are one entry) — same reference twice refused, "
                    "nothing stored"
                )
            if row["status"] == "standing" and _pair(row) == pair:
                raise ValueError(
                    f"a standing Contract exchange rate for "
                    f"{row['from_currency']} / {row['to_currency']} is "
                    f"already recorded ({row['reference']}); correct "
                    "it with a reason instead — duplicate currency "
                    "pair refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "contract_exchange_rates",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                from_currency,
                to_currency,
                str(rate),
                basis,
                source_reference,
                rate_date,
                f"{from_currency} to {to_currency} at Contract rate {rate} ({basis}), {source_reference} {rate_date}",
            ),
        )


@archived_guard("contract_exchange_rate", "correct_contract_exchange_rate")
def _correct_contract_exchange_rate(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        rate = _rate(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected Contract rate (was {row['rate']}): {reason}").strip()
        update_entry(self.conn, "contract_exchange_rates", ("rate", "history"), (str(rate), history), entry_id)


@archived_guard("contract_exchange_rate", "set_contract_exchange_rate_status")
def _set_contract_exchange_rate_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_contract_exchange_rate(self, entry_id)
        if not row:
            raise ValueError("contract exchange rate entry not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"entry {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            for other in _list_contract_exchange_rates(self, row["contract_id"]):
                if other["id"] != entry_id and other["status"] == "standing" and _pair(other) == _pair(row):
                    raise ValueError(
                        f"a standing Contract exchange rate for "
                        f"{other['from_currency']} / {other['to_currency']} "
                        f"is already recorded ({other['reference']}); "
                        "cancel it before restoring this one — nothing changed"
                    )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "contract_exchange_rates", ("status", "history"), (status, history), entry_id)


def _convert_contract_exchange(
    self: Store, contract_id: int, from_currency: str, to_currency: str, amount: Decimal
) -> dict[str, Any]:
    pair = frozenset((identity_key(from_currency), identity_key(to_currency)))
    for row in _list_contract_exchange_rates(self, contract_id):
        if row["status"] != "standing" or _pair(row) != pair:
            continue
        rate = Decimal(row["rate"])
        forward = identity_key(row["from_currency"]) == identity_key(from_currency)
        # to_per_from: to = from * rate.  from_per_to: to = from / rate.
        # Converting against the recorded direction inverts the operation.
        multiply = (row["rate_basis"] == "to_per_from") == forward
        converted = amount * rate if multiply else amount / rate
        return {
            "from_currency": from_currency,
            "to_currency": to_currency,
            "amount": format(amount, "f"),
            "rate": row["rate"],
            "rate_basis": row["rate_basis"],
            "reference": row["reference"],
            "converted": format(converted, "f"),
            "standing": (
                f"{format(amount, 'f')} {from_currency} = "
                f"{format(converted, 'f')} {to_currency} at the Contract "
                f"exchange rate {row['rate']} ({row['rate_basis']}) "
                f"recorded as {row['reference']} "
                f"({row['source_reference']}) — GCC 43.1"
            ),
        }
    raise ValueError(
        f"no standing Contract exchange rate recorded for "
        f"{from_currency} / {to_currency}; GCC 43.1 conversion uses "
        "the Contract exchange rates and none is invented — "
        "refused, nothing converted"
    )


def _contract_exchange_rate_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_contract_exchange_rates(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "pairs": sorted(f"{r['from_currency']} / {r['to_currency']}" for r in rows),
    }

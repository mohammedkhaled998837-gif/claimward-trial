"""Bid security / bid-securing declaration register (ITB 19).

The Bidder furnishes as part of its Technical Part either
a Bid-Securing Declaration (Section IV form) or a Bid
Security in the amount and currency specified in the BDS,
as specified in the BDS (ITB 19.1/19.2).  A Bid Security
is a demand guarantee: unconditional guarantee from a
bank or non-bank financial institution, irrevocable
letter of credit, cashier's or certified check, or
another security specified in the BDS (ITB 19.3), valid
twenty-eight days beyond bid-validity expiry, recorded
as typed and never computed.  It is returned as promptly
as possible once the successful Bidder has signed the
Contract and furnished the Performance (and, if required,
ES) Security (ITB 19.5/19.6), and may be forfeited if a
Bidder withdraws before bid-validity expiry or the
successful Bidder fails to sign the Contract or furnish
that security (ITB 19.7).

Each entry is one instrument furnished by one Bidder:
reference, bidder and date are recorded as typed and
nothing is invented.  Instrument, security form and
outcome are chosen explicitly, never defaulted.  Crossed
fields are refused.  Correction and cancel/restore need
a written reason and history is preserved.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

_INSTRUMENTS = ("bid_securing_declaration", "bid_security")
_SECURITY_FORMS = (
    "unconditional_guarantee",
    "irrevocable_letter_of_credit",
    "cashiers_or_certified_check",
    "other_bds_security",
)
_OUTCOMES = ("held", "returned", "forfeited")
_FORFEIT_GROUNDS = (
    "withdrawn_before_validity_expiry",
    "failed_to_sign",
    "failed_to_furnish_performance",
)


_required = required_field


_text = text_field


def _blank(fields: dict[str, Any], name: str, kind: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value:
        raise ValueError(f"{name} must stay blank for a {kind} entry (ITB 19) — refused, nothing stored")
    return value


def _choice(fields: dict[str, Any], name: str, choices: tuple[str, ...]) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in choices:
        raise ValueError(
            f"{name} must be chosen explicitly as one of "
            f"{', '.join(choices)} (got {value!r}); the Bidder "
            "furnishes a Bid-Securing Declaration or a Bid "
            "Security as specified in the BDS (ITB 19.1) — "
            "refused, nothing stored"
        )
    return value


def _amount(fields: dict[str, Any]) -> str:
    value = _required(fields, "amount")
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"amount {value!r} is not a number — refused, nothing stored") from None
    if not amount.is_finite() or amount <= 0:
        raise ValueError(
            f"amount {value!r} must be more than zero; a Bid "
            "Security is in the amount specified in the BDS "
            "(ITB 19.1) — refused, nothing stored"
        )
    return value


_reason = reason_text


def _entry(fields: dict[str, Any]) -> tuple[str, ...]:
    bidder = _required(fields, "bidder")
    instrument = _choice(fields, "instrument", _INSTRUMENTS)
    if instrument == "bid_securing_declaration":
        form_basis = _text(fields, "form_basis")
        security_form = _blank(fields, "security_form", instrument)
        amount = _blank(fields, "amount", instrument)
        currency = _blank(fields, "currency", instrument)
        issuer = _blank(fields, "issuer", instrument)
        valid_until = _blank(fields, "valid_until", instrument)
    else:
        form_basis = _blank(fields, "form_basis", instrument)
        security_form = _choice(fields, "security_form", _SECURITY_FORMS)
        amount = _amount(fields)
        currency = _required(fields, "currency")
        issuer = _required(fields, "issuer")
        valid_until = _required(fields, "valid_until")
    outcome = _choice(fields, "outcome", _OUTCOMES)
    if outcome == "held":
        held_basis = _text(fields, "held_basis")
        returned_on = _blank(fields, "returned_on", outcome)
        return_basis = _blank(fields, "return_basis", outcome)
        forfeit_ground = _blank(fields, "forfeit_ground", outcome)
        forfeit_detail = _blank(fields, "forfeit_detail", outcome)
    elif outcome == "returned":
        held_basis = _blank(fields, "held_basis", outcome)
        returned_on = _required(fields, "returned_on")
        return_basis = _text(fields, "return_basis")
        forfeit_ground = _blank(fields, "forfeit_ground", outcome)
        forfeit_detail = _blank(fields, "forfeit_detail", outcome)
    else:
        if instrument != "bid_security":
            raise ValueError(
                "only a Bid Security may be forfeited (ITB 19.7); "
                "a Bid-Securing Declaration is not forfeited — "
                "refused, nothing stored"
            )
        held_basis = _blank(fields, "held_basis", outcome)
        returned_on = _blank(fields, "returned_on", outcome)
        return_basis = _blank(fields, "return_basis", outcome)
        forfeit_ground = _choice(fields, "forfeit_ground", _FORFEIT_GROUNDS)
        forfeit_detail = _text(fields, "forfeit_detail")
    return (
        bidder,
        instrument,
        form_basis,
        security_form,
        amount,
        currency,
        issuer,
        valid_until,
        outcome,
        held_basis,
        returned_on,
        return_basis,
        forfeit_ground,
        forfeit_detail,
    )


def bid_securities_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["instrument"] == "bid_securing_declaration":
        what = f"Bid-Securing Declaration ({row['form_basis']})"
    else:
        what = (
            f"Bid Security {row['security_form']} "
            f"{row['amount']} {row['currency']} from "
            f"{row['issuer']}, valid until {row['valid_until']}"
        )
    if row["outcome"] == "held":
        detail = row["held_basis"]
    elif row["outcome"] == "returned":
        detail = f"returned {row['returned_on']}: {row['return_basis']}"
    else:
        detail = f"forfeited ({row['forfeit_ground']}): {row['forfeit_detail']}"
    return f"{row['reference']} {row['furnished_on']} — {row['bidder']}: {what}; {row['outcome']}: {detail} (ITB 19)"


def _list_bid_securities(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM bid_securities WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_bid_securities(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM bid_securities WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_bid_securities(self, entry_id), "bid security")


@archived_guard("contract", "create_bid_securities")
def _create_bid_securities(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        furnished_on = _required(fields, "furnished_on")
        entry = _entry(fields)
        refuse_duplicate_reference(_list_bid_securities(self, contract_id), reference)
        history = f"instrument {entry[1]}; outcome {entry[8]}"
        cur = self.conn.execute(
            "INSERT INTO bid_securities (contract_id, reference, "
            "furnished_on, bidder, instrument, form_basis, "
            "security_form, amount, currency, issuer, valid_until, "
            "outcome, held_basis, returned_on, return_basis, "
            "forfeit_ground, forfeit_detail, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, furnished_on, *entry, history),
        )
        self.conn.commit()
        return cur.lastrowid


@archived_guard("bid_securities", "correct_bid_securities")
def _correct_bid_securities(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        entry = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected entry (was outcome {row['outcome']}): {reason}").strip()
        self.conn.execute(
            "UPDATE bid_securities SET bidder=?, instrument=?, "
            "form_basis=?, security_form=?, amount=?, currency=?, "
            "issuer=?, valid_until=?, outcome=?, held_basis=?, "
            "returned_on=?, return_basis=?, forfeit_ground=?, "
            "forfeit_detail=?, history=? WHERE id=?",
            (*entry, history, entry_id),
        )
        self.conn.commit()


@archived_guard("bid_securities", "set_bid_securities_status")
def _set_bid_securities_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "bid_securities", _get_bid_securities(self, entry_id), status, reason, "bid security"
        )


def _bid_securities_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_bid_securities(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "declaration": sum(1 for r in rows if r["instrument"] == "bid_securing_declaration"),
        "security": sum(1 for r in rows if r["instrument"] == "bid_security"),
        "held": sum(1 for r in rows if r["outcome"] == "held"),
        "returned": sum(1 for r in rows if r["outcome"] == "returned"),
        "forfeited": sum(1 for r in rows if r["outcome"] == "forfeited"),
    }

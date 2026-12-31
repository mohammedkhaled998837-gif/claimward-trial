"""Bid validity register (ITB 18).

Bids remain valid until the date specified in the BDS or
any extended date amended under ITB 8; a Bid not valid
until that date is rejected as nonresponsive (ITB 18.1).
In exceptional circumstances, before expiry, the Employer
may request Bidders in writing to extend validity; if a
Bid Security is requested under ITB 19 it is also extended
twenty-eight days beyond the extended validity date. A
Bidder may refuse without forfeiting its Bid Security, and
granting does not permit modifying the Bid except as
provided in ITB 18.3 (ITB 18.2).

Each entry is one Bidder validity: reference, date, Bidder
and valid-until date are recorded as typed and nothing is
invented or computed. Standing and extension are chosen
explicitly, never defaulted, and crossed fields are
refused. Correction and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field
from .store_register import get_entry, list_entries, refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

_STANDINGS = ("valid", "nonresponsive")
_EXTENSIONS = ("not_requested", "granted", "refused")
_SECURITY = ("security_extended", "no_security_requested")


_required = required_field


_text = text_field


def _blank(fields: dict[str, Any], name: str, kind: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value:
        raise ValueError(f"{name} must stay blank for a {kind} entry (ITB 18) — refused, nothing stored")
    return value


def _choice(fields: dict[str, Any], name: str, choices: tuple[str, ...]) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in choices:
        raise ValueError(
            f"{name} must be chosen explicitly as one of "
            f"{', '.join(choices)} (got {value!r}); Bids remain "
            "valid until the BDS date or any extended date "
            "(ITB 18) — refused, nothing stored"
        )
    return value


_reason = reason_text


def _entry(fields: dict[str, Any]) -> tuple[str, ...]:
    bidder = _required(fields, "bidder")
    valid_until = _required(fields, "valid_until")
    standing = _choice(fields, "standing_kind", _STANDINGS)
    if standing == "valid":
        valid_basis = _text(fields, "valid_basis")
        rejection_basis = _blank(fields, "rejection_basis", standing)
    else:
        valid_basis = _blank(fields, "valid_basis", standing)
        rejection_basis = _text(fields, "rejection_basis")
    extension = _choice(fields, "extension_kind", _EXTENSIONS)
    extension_detail = _text(fields, "extension_detail")
    if extension == "granted":
        extended_until = _required(fields, "extended_until")
        security = _choice(fields, "security_standing", _SECURITY)
        if security == "security_extended":
            security_until = _required(fields, "security_extended_until")
            no_security_basis = _blank(fields, "no_security_basis", security)
        else:
            security_until = _blank(fields, "security_extended_until", security)
            no_security_basis = _text(fields, "no_security_basis")
    else:
        extended_until = _blank(fields, "extended_until", extension)
        security = _blank(fields, "security_standing", extension)
        security_until = _blank(fields, "security_extended_until", extension)
        no_security_basis = _blank(fields, "no_security_basis", extension)
    return (
        bidder,
        valid_until,
        standing,
        valid_basis,
        rejection_basis,
        extension,
        extension_detail,
        extended_until,
        security,
        security_until,
        no_security_basis,
    )


def bid_validity_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    detail = row["valid_basis"] if row["standing_kind"] == "valid" else row["rejection_basis"]
    extra = ""
    if row["extension_kind"] == "granted":
        extra = f"; extended until {row['extended_until']} ({row['security_standing']})"
    elif row["extension_kind"] == "refused":
        extra = "; refused without forfeiting its Bid Security"
    return (
        f"{row['reference']} {row['recorded_on']} — {row['bidder']} "
        f"valid until {row['valid_until']}: {row['standing_kind']}: "
        f"{detail}; extension {row['extension_kind']}: "
        f"{row['extension_detail']}{extra} (ITB 18)"
    )


def _list_bid_validity(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "bid_validity", contract_id, "reference")


def _get_bid_validity(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "bid_validity", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_bid_validity(self, entry_id), "bid validity")


@archived_guard("contract", "create_bid_validity")
def _create_bid_validity(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        recorded_on = _required(fields, "recorded_on")
        entry = _entry(fields)
        refuse_duplicate_reference(_list_bid_validity(self, contract_id), reference)
        history = f"standing {entry[2]}; extension {entry[5]}"
        cur = self.conn.execute(
            "INSERT INTO bid_validity (contract_id, reference, "
            "recorded_on, bidder, valid_until, standing_kind, "
            "valid_basis, rejection_basis, extension_kind, "
            "extension_detail, extended_until, security_standing, "
            "security_extended_until, no_security_basis, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, recorded_on, *entry, history),
        )
        self.conn.commit()
        return cur.lastrowid


@archived_guard("bid_validity", "correct_bid_validity")
def _correct_bid_validity(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        entry = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected entry (was standing {row['standing_kind']}, "
            f"extension {row['extension_kind']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE bid_validity SET bidder=?, valid_until=?, "
            "standing_kind=?, valid_basis=?, rejection_basis=?, "
            "extension_kind=?, extension_detail=?, extended_until=?, "
            "security_standing=?, security_extended_until=?, "
            "no_security_basis=?, history=? WHERE id=?",
            (*entry, history, entry_id),
        )
        self.conn.commit()


@archived_guard("bid_validity", "set_bid_validity_status")
def _set_bid_validity_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "bid_validity", _get_bid_validity(self, entry_id), status, reason, "bid validity")


def _bid_validity_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_bid_validity(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "valid": sum(1 for r in rows if r["standing_kind"] == "valid"),
        "nonresponsive": sum(1 for r in rows if r["standing_kind"] == "nonresponsive"),
        "not_requested": sum(1 for r in rows if r["extension_kind"] == "not_requested"),
        "granted": sum(1 for r in rows if r["extension_kind"] == "granted"),
        "refused": sum(1 for r in rows if r["extension_kind"] == "refused"),
    }

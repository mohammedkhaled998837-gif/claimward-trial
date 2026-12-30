"""SQLite storage: recording and correcting payments against claims.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities in the database either.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Sequence
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any, cast

from .domain import from_jsonable
from .money import ZERO, fmt
from .store_contracts import identity_key, name_too_long, reason_too_long
from .store_identity import future_date_error, present

if TYPE_CHECKING:
    from .store import Store


def _claim_summary(claim: dict[str, Any]) -> dict[str, Any]:
    raw = claim.get("certified_snapshot_json") or claim.get("snapshot_json")
    if not raw:
        return {}
    return cast(dict[str, Any], from_jsonable(json.loads(raw)).get("summary", {}))


def _allocated_by_claim(self: Store, contract_id: int, as_of: str | None = None) -> dict[int, Decimal]:
    """Allocations standing now, or as of a past date.

    As of a date, only payments paid by that date count, and a
    payment reversed after that date still counts: the reversal
    had not happened yet on the day being read."""
    out: dict[int, Decimal] = {}
    for r in self.conn.execute(
        "SELECT pa.claim_id, pa.amount, p.date_paid, p.reversed, p.reversed_on"
        " FROM payment_allocations pa"
        " JOIN payments p ON p.id = pa.payment_id"
        " WHERE p.contract_id=?",
        (contract_id,),
    ):
        if as_of is None:
            if r["reversed"]:
                continue
        elif r["date_paid"] > as_of or (r["reversed"] and (not r["reversed_on"] or r["reversed_on"] <= as_of)):
            continue
        out[r["claim_id"]] = out.get(r["claim_id"], ZERO) + Decimal(r["amount"])
    return out


def _frozen_payment_due_days(self: Store, claim: dict[str, Any], contract: dict[str, Any] | None = None) -> int | None:
    """Payment due days frozen in the oldest certified version.

    One rule for the claim page, print, late interest, portfolio
    and aging: changing the contract setting after certification
    never moves an old claim's due date. A legacy snapshot with
    no frozen setting falls back to the contract as recorded
    today; nothing is invented."""
    versions: list[dict[str, Any]] = []
    seen: set[int] = set()
    current: dict[str, Any] | None = claim
    while current and current["id"] not in seen:
        seen.add(current["id"])
        versions.append(current)
        parent = current.get("supersedes_id") or current.get("rework_of_id")
        current = self.get_claim(parent) if parent else None
    certified = [
        v
        for v in versions
        if v.get("status") in ("certified", "superseded") and (v.get("certificate_date") or "").strip()
    ]
    certified.sort(key=lambda v: (v["certificate_date"], v.get("version") or 1))
    for version in certified:
        raw = version.get("certified_snapshot_json") or version.get("snapshot_json")
        if not raw:
            continue
        try:
            snapshot = from_jsonable(json.loads(raw))
        except (TypeError, ValueError):
            continue
        terms = (snapshot.get("meta") or {}).get("contract_snapshot") or {}
        due_days = terms.get("payment_due_days")
        if due_days not in (None, ""):
            return int(Decimal(due_days))
    if contract is None:
        contract = self.get_contract(claim["contract_id"]) or {}
    due_days = contract.get("payment_due_days")
    return int(Decimal(due_days)) if due_days not in (None, "") else None


def _allocation_refusal(claim: dict[str, Any], net: Decimal, already: Decimal, alloc: Decimal) -> str:
    """Refusal naming the figures: excess/already/attempted,
    and a negative allocation called negative, not 'exceeds net'."""
    if alloc <= 0:
        return (
            f"allocation to claim {claim['number']} is negative "
            f"({alloc}); allocations must be positive; refused, "
            "nothing saved"
        )
    excess = already + alloc - net
    return (
        f"allocation exceeds claim {claim['number']} certified net "
        f"{net} by excess {excess}; already allocated {already}, "
        f"attempted {alloc}; refused, nothing saved"
    )


def _certified_chain(self: Store, claim: dict[str, Any]) -> list[tuple[date, Decimal]]:
    """Every certified version of a claim, oldest first.

    (certificate date, certified net) per version, walking
    supersedes/rework parents through uncertified versions; only
    a version that was actually certified (standing or superseded,
    with its frozen snapshot) enters, so the first entry is the
    first certificate in the chain."""
    versions: list[dict[str, Any]] = []
    seen: set[int] = set()
    current: dict[str, Any] | None = claim
    while current and current["id"] not in seen:
        seen.add(current["id"])
        versions.append(current)
        parent = current.get("supersedes_id") or current.get("rework_of_id")
        current = self.get_claim(parent) if parent else None
    chain: list[tuple[date, Decimal]] = []
    for version in reversed(versions):
        cert = (version.get("certificate_date") or "").strip()
        if version.get("status") in ("certified", "superseded") and cert:
            net = Decimal(_claim_summary(version).get("net_current", ZERO))
            chain.append((date.fromisoformat(cert), net))
    return chain


def _before_certificate_refusal(self: Store, claim: dict[str, Any], date_paid: str) -> str | None:
    """Payment dated before the first certificate, or None.

    A correction certificate issued later never makes a real
    payment dated after the first certificate early: September
    certified 7 October, corrected 4 December, a payment dated
    10 November recorded late stands. No certificate date
    recorded means there is no date to compare; that gap is shown
    elsewhere, not guessed here."""
    chain = _certified_chain(self, claim)
    cert = chain[0][0].isoformat() if chain else (claim.get("certificate_date") or "").strip()
    if cert and date_paid < cert:
        return (
            f"payment date {date_paid} is before claim "
            f"{claim['number']} first certificate date {cert}; allocation "
            "refused, nothing saved"
        )
    return None


def _record_payment(
    self: Store,
    contract_id: int,
    reference: str,
    date_paid: str,
    amount: Decimal,
    allocations: Iterable[tuple[int, Decimal]],
) -> int | None:
    with self.immediate():
        reference = (reference or "").strip()
        if not reference:
            raise ValueError("payment reference is required")
        too_long = name_too_long("payment reference", reference)
        if too_long:
            raise ValueError(too_long)
        contract = self.get_contract(contract_id)
        if not contract:
            raise ValueError("contract not found; nothing saved")
        if contract.get("archived"):
            # Same hidden-work guard as claim creation:
            # archived contracts are excluded from the portfolio.
            raise ValueError(
                "contract is archived"
                f" ({contract.get('archive_reason') or ''}); unarchive "
                "it from the contract page first. Nothing was saved."
            )
        amount = Decimal(amount)
        if amount <= 0:
            raise ValueError("payment amount must be positive; nothing saved")
        try:
            date.fromisoformat(date_paid)
        except (TypeError, ValueError):
            raise ValueError(f"payment date {date_paid!r} is not YYYY-MM-DD; nothing saved")
        future = future_date_error(date_paid, "payment date")
        if future:
            raise ValueError(future)
        # Reference identity ignores case, spaces and zero-width
        # characters: 'PAY369', 'pay369' and
        # 'PAY<ZWSP>369' are one payment document, never three.
        dup = next(
            (
                r
                for r in self.conn.execute(
                    "SELECT reference FROM payments WHERE contract_id=? AND reversed=0", (contract_id,)
                )
                if identity_key(r["reference"]) == identity_key(reference)
            ),
            None,
        )
        if dup:
            raise ValueError(
                f"payment reference {dup['reference']} already recorded "
                "on this contract (a reference differing only in letter "
                "case, spaces or zero-width characters is the same "
                "payment); duplicate refused, totals unchanged"
            )
        allocations = [(int(cid), Decimal(a)) for cid, a in allocations if Decimal(a) != 0]
        seen: set[int] = set()
        for claim_id, _ in allocations:
            if claim_id in seen:
                raise ValueError(
                    f"duplicate allocation to claim {claim_id} in one "
                    "payment; combine it into one allocation per claim; "
                    "refused, nothing saved"
                )
            seen.add(claim_id)
        # Ownership before the sum: allocating
        # to another contract's claim names that contract, never a
        # bare sum mismatch.
        for claim_id, _ in allocations:
            claim = self.get_claim(claim_id)
            if not claim:
                raise ValueError(f"claim {claim_id} does not exist; nothing saved")
            if claim["contract_id"] != contract_id:
                raise ValueError(
                    f"claim {claim['number']} (id {claim_id}) belongs "
                    f"to another contract (contract "
                    f"{claim['contract_id']}), not contract "
                    f"{contract_id}; allocation refused, nothing saved"
                )
            if claim["status"] != "certified":
                raise ValueError(f"claim {claim['number']} is not certified; allocation refused, nothing saved")
        if sum((a for _, a in allocations), ZERO) != amount:
            raise ValueError("allocations must sum exactly to the payment amount; nothing saved")
        already = _allocated_by_claim(self, contract_id)
        for claim_id, alloc in allocations:
            claim = self.get_claim(claim_id)
            claim = present(claim, "claim")
            early = _before_certificate_refusal(self, claim, date_paid)
            if early:
                raise ValueError(early)
            net = Decimal(_claim_summary(claim).get("net_current", ZERO))
            if alloc <= 0 or already.get(claim_id, ZERO) + alloc > net:
                raise ValueError(_allocation_refusal(claim, net, already.get(claim_id, ZERO), alloc))
        # No inner commit: payment + allocations commit together under
        # immediate(), so a failed allocation cannot leave an orphan
        # payment with its reference burned.
        try:
            cur = self.conn.execute(
                "INSERT INTO payments (contract_id, reference, date_paid, amount) VALUES (?,?,?,?)",
                (contract_id, reference, date_paid, str(amount)),
            )
        except sqlite3.IntegrityError:
            raise ValueError(
                f"payment reference {reference} already recorded on this contract; duplicate refused, totals unchanged"
            ) from None
        payment_id = cur.lastrowid
        for claim_id, alloc in allocations:
            self.conn.execute(
                "INSERT INTO payment_allocations (payment_id, claim_id, amount) VALUES (?,?,?)",
                (payment_id, claim_id, str(alloc)),
            )
    self.audit(contract_id, "payment recorded", f"{reference} {amount} on {date_paid}")
    return payment_id


def _list_payments(self: Store, contract_id: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for r in self.conn.execute("SELECT * FROM payments WHERE contract_id=? ORDER BY id", (contract_id,)):
        row = dict(r)
        row["allocations"] = [
            {"claim_id": a["claim_id"], "amount": Decimal(a["amount"])}
            for a in self.conn.execute(
                "SELECT * FROM payment_allocations WHERE payment_id=? ORDER BY claim_id", (row["id"],)
            )
        ]
        out.append(row)
    return out


def _reverse_payment(self: Store, payment_id: int, reason: str, reversed_on: str = "") -> None:
    if not (reason or "").strip():
        raise ValueError("reverse reason is required; nothing changed")
    too_long = reason_too_long("reverse reason", reason.strip())
    if too_long:
        raise ValueError(too_long)
    row = self.conn.execute("SELECT * FROM payments WHERE id=?", (payment_id,)).fetchone()
    if not row:
        raise ValueError("payment not found; nothing changed")
    if row["reversed"]:
        raise ValueError("payment already reversed; history is preserved")
    # The reversal takes the date it happened, entered on screen:
    # never in the future and never before the payment itself, so
    # receipts land in the month the money went back. No date is
    # refused by name; today is never filled in for the user.
    reversed_on = (reversed_on or "").strip()
    if not reversed_on:
        raise ValueError("reverse date is required; nothing changed")
    try:
        # Normalize: fromisoformat also accepts 20261210 and
        # 2026-W01-1, which would slip past the string compare
        # below and slice into a bogus receipts month.
        reversed_on = date.fromisoformat(reversed_on).isoformat()
    except ValueError:
        raise ValueError(f"reverse date {reversed_on!r} is not YYYY-MM-DD; nothing changed") from None
    future = future_date_error(reversed_on, "reverse date")
    if future:
        raise ValueError(f"{future}; nothing changed")
    if reversed_on < row["date_paid"]:
        raise ValueError(f"reverse date {reversed_on} is before payment date {row['date_paid']}; nothing changed")
    with self.conn:
        self.conn.execute(
            "UPDATE payments SET reversed=1, reverse_reason=?, reversed_on=? WHERE id=?",
            (reason.strip(), reversed_on, payment_id),
        )
    self.audit(row["contract_id"], "payment reversed", f"{row['reference']}: {reason.strip()}")


def _correct_allocation(self: Store, payment_id: int, allocations: Iterable[tuple[int, Decimal]], reason: str) -> None:
    if not (reason or "").strip():
        raise ValueError("correction reason is required; nothing changed")
    too_long = reason_too_long("correction reason", reason.strip())
    if too_long:
        raise ValueError(too_long)
    row = self.conn.execute("SELECT * FROM payments WHERE id=?", (payment_id,)).fetchone()
    if not row or row["reversed"]:
        raise ValueError("payment not found or already reversed; nothing changed")
    allocations = [(int(c), Decimal(a)) for c, a in allocations if Decimal(a) != 0]
    seen: set[int] = set()
    for claim_id, _ in allocations:
        if claim_id in seen:
            raise ValueError(
                f"duplicate allocation to claim {claim_id} in one "
                "payment; combine it into one allocation per claim; "
                "refused, nothing saved"
            )
        seen.add(claim_id)
    if sum((a for _, a in allocations), ZERO) != Decimal(row["amount"]):
        raise ValueError("allocations must sum exactly to the payment amount; nothing changed")
    already = _allocated_by_claim(self, row["contract_id"])
    old_allocations = [
        (a["claim_id"], Decimal(a["amount"]))
        for a in self.conn.execute(
            "SELECT claim_id, amount FROM payment_allocations WHERE payment_id=? ORDER BY claim_id", (payment_id,)
        )
    ]
    for claim_id, old_amount in old_allocations:
        already[claim_id] -= old_amount
    for claim_id, alloc in allocations:
        claim = self.get_claim(claim_id)
        if not claim or claim["contract_id"] != row["contract_id"] or claim["status"] != "certified":
            raise ValueError(f"claim {claim_id} is not a certified claim of this contract; nothing saved")
        early = _before_certificate_refusal(self, claim, row["date_paid"])
        if early:
            raise ValueError(early)
        net = Decimal(_claim_summary(claim).get("net_current", ZERO))
        if alloc <= 0 or already.get(claim_id, ZERO) + alloc > net:
            raise ValueError(_allocation_refusal(claim, net, already.get(claim_id, ZERO), alloc))
    with self.conn:
        self.conn.execute("DELETE FROM payment_allocations WHERE payment_id=?", (payment_id,))
        for claim_id, alloc in allocations:
            self.conn.execute(
                "INSERT INTO payment_allocations (payment_id, claim_id, amount) VALUES (?,?,?)",
                (payment_id, claim_id, str(alloc)),
            )

    def split_text(split: Sequence[tuple[int, Decimal]]) -> str:
        parts: list[str] = []
        for claim_id, split_amount in split:
            claim = self.get_claim(claim_id)
            number = claim["number"] if claim else claim_id
            parts.append(f"claim {number}: {fmt(split_amount)}")
        return ", ".join(parts)

    # History keeps the old split: the audit trail shown on
    # the contract screen records old -> new, not just the reason.
    self.audit(
        row["contract_id"],
        "payment allocation corrected",
        f"{row['reference']}: {reason.strip()}; old allocation "
        f"{split_text(old_allocations)} -> new allocation "
        f"{split_text(sorted(allocations))}",
    )

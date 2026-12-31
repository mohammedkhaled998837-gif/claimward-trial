"""Subcontractor tender comparison register.

The engineer records the bids received for a work package exactly as
submitted: bidder, bid amount and currency as written, and whether
the bid is compliant — a judgement the leader declares explicitly,
never one the program makes.  Per package and currency, among the
standing bids, the lowest overall and the lowest compliant are
flagged and every bid shows its difference from the lowest compliant
in money and percent.  Awarding is also leader-declared with a
reason, one standing award per package; a second award is refused
naming the bidder already awarded.  Amounts are Decimal end to end
and stored as TEXT.
"""

from __future__ import annotations

from decimal import Decimal, localcontext
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_COMPLIANCE = ("compliant", "non_compliant")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "package",
    "bidder",
    "bid_amount",
    "currency",
    "compliance",
    "validity_date",
    "notes",
)


def _amount(fields: dict[str, Any], name: str = "bid_amount") -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — write the bid as submitted; refused, nothing stored")
    value = parse_decimal(raw, name)
    if value <= ZERO:
        raise ValueError(f"{name} {value} is not positive — refused, nothing stored")
    return value


def _compliance(fields: dict[str, Any]) -> str:
    value = str(fields.get("compliance") or "").strip()
    if value not in _COMPLIANCE:
        raise ValueError(
            "compliance must be declared explicitly as compliant or "
            f"non_compliant (got {value!r}) — refused, nothing stored"
        )
    return value


def _decorate(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flag lowest / lowest-compliant and differences per package+currency."""
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        row["amount"] = Decimal(row["bid_amount"])
        row["awarded"] = row["awarded"] == "yes"
        row["is_lowest_overall"] = False
        row["is_lowest_compliant"] = False
        row["diff_from_lowest_compliant"] = None
        row["diff_percent"] = None
        if row["status"] == "standing":
            # One package however it is spelled: the duplicate and
            # award checks already treat case/space variants as the
            # same package, so the comparison groups them too.
            key = (identity_key(row["package"]), identity_key(row["currency"]))
            groups.setdefault(key, []).append(row)
    for group in groups.values():
        lowest = min(group, key=lambda r: (r["amount"], r["id"]))
        lowest["is_lowest_overall"] = True
        compliant = [r for r in group if r["compliance"] == "compliant"]
        if not compliant:
            continue
        best = min(compliant, key=lambda r: (r["amount"], r["id"]))
        best["is_lowest_compliant"] = True
        for row in group:
            diff = row["amount"] - best["amount"]
            row["diff_from_lowest_compliant"] = diff
            # Size the context to the written magnitudes so an
            # extreme ratio still quantizes instead of raising
            # InvalidOperation after the bid was recorded.
            prec = 28
            if diff:
                prec = max(prec, diff.adjusted() - best["amount"].adjusted() + 12)
            with localcontext() as ctx:
                ctx.prec = prec
                row["diff_percent"] = (diff / best["amount"] * 100).quantize(Decimal("0.01"))
    return sorted(rows, key=lambda r: (r["package"], r["currency"], r["amount"], r["id"]))


def _list_tender_bids(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return _decorate(
        [
            dict(r)
            for r in self.conn.execute(
                "SELECT * FROM tender_bids WHERE contract_id=? ORDER BY package, currency, id",
                (contract_id,),
            )
        ]
    )


def _get_tender_bid(self: Store, bid_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM tender_bids WHERE id=?", (bid_id,)).fetchone()
    if not row:
        return None
    return next(b for b in _list_tender_bids(self, int(row["contract_id"])) if b["id"] == bid_id)


@archived_guard("contract", "create_tender_bid")
def _create_tender_bid(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        package = _required(fields, "package")
        bidder = _required(fields, "bidder")
        currency = _required(fields, "currency")
        amount = _amount(fields)
        compliance = _compliance(fields)
        validity_raw = str(fields.get("validity_date") or "").strip()
        validity_date = parse_date(validity_raw, "validity_date") if validity_raw else ""
        notes = str(fields.get("notes") or "").strip()
        too_long = name_too_long("notes", notes)
        if too_long:
            raise ValueError(too_long)
        for row in _list_tender_bids(self, contract_id):
            if identity_key(row["package"]) == identity_key(package) and identity_key(row["bidder"]) == identity_key(
                bidder
            ):
                raise ValueError(
                    f"bidder {bidder} already has a bid recorded in package "
                    f"{row['package']} ({row['bidder']}, {row['bid_amount']} "
                    f"{row['currency']}) — same bidder twice in one package "
                    "refused, nothing stored; correct the recorded bid instead"
                )
        return insert_entry(
            self.conn,
            "tender_bids",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                package,
                bidder,
                str(amount),
                currency,
                compliance,
                validity_date,
                notes,
                f"bid recorded {bidder} {amount} {currency} {compliance} for {package}"
                + (f" valid to {validity_date}" if validity_date else ""),
            ),
        )


def _standing_bid(self: Store, bid_id: int) -> dict[str, Any]:
    row = _get_tender_bid(self, bid_id)
    if not row:
        raise ValueError("tender bid not found — nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"bid of {row['bidder']} is {row['status']}; it cannot change — nothing changed")
    return row


@archived_guard("tender_bid", "correct_tender_bid")
def _correct_tender_bid(self: Store, bid_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_bid(self, bid_id)
        reason = _reason(str(fields.get("reason") or ""))
        amount = _amount(fields)
        compliance = _compliance(fields)
        history = (
            row["history"] + f"\ncorrected {row['bid_amount']} -> {amount} {row['currency']}, "
            f"{row['compliance']} -> {compliance}: {reason}"
        ).strip()
        update_entry(
            self.conn,
            "tender_bids",
            ("bid_amount", "compliance", "history"),
            (str(amount), compliance, history),
            bid_id,
        )


@archived_guard("tender_bid", "award_tender_bid")
def _award_tender_bid(self: Store, bid_id: int, reason: str) -> None:
    with self.immediate():
        row = _standing_bid(self, bid_id)
        reason = _reason(reason)
        if row["awarded"]:
            raise ValueError(f"bid of {row['bidder']} is already awarded — nothing changed")
        for other in _list_tender_bids(self, int(row["contract_id"])):
            if (
                other["id"] != bid_id
                and other["status"] == "standing"
                and other["awarded"]
                and identity_key(other["package"]) == identity_key(row["package"])
            ):
                raise ValueError(
                    f"package {row['package']} is already awarded to "
                    f"{other['bidder']} ({other['bid_amount']} {other['currency']}); "
                    "unaward that bid with a reason first — nothing changed"
                )
        history = (row["history"] + f"\nawarded: {reason}").strip()
        self.conn.execute("UPDATE tender_bids SET awarded='yes', history=? WHERE id=?", (history, bid_id))
        self.conn.commit()


@archived_guard("tender_bid", "unaward_tender_bid")
def _unaward_tender_bid(self: Store, bid_id: int, reason: str) -> None:
    with self.immediate():
        row = _standing_bid(self, bid_id)
        reason = _reason(reason)
        if not row["awarded"]:
            raise ValueError(f"bid of {row['bidder']} is not awarded — nothing changed")
        history = (row["history"] + f"\naward withdrawn: {reason}").strip()
        self.conn.execute("UPDATE tender_bids SET awarded='', history=? WHERE id=?", (history, bid_id))
        self.conn.commit()


@archived_guard("tender_bid", "set_tender_bid_status")
def _set_tender_bid_status(self: Store, bid_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_tender_bid(self, bid_id)
        if not row:
            raise ValueError("tender bid not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(f"bid of {row['bidder']} is {row['status']}; it cannot move to {status} — nothing changed")
        if status == "cancelled" and row["awarded"]:
            raise ValueError(
                f"bid of {row['bidder']} is awarded; unaward it with a reason before cancelling — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        self.conn.execute("UPDATE tender_bids SET status=?, history=? WHERE id=?", (status, history, bid_id))
        self.conn.commit()


def _tender_bid_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "compliant": 0,
        "non_compliant": 0,
        "cancelled": 0,
        "awarded": 0,
        "packages": {},
    }
    display: dict[tuple[str, str], tuple[str, str]] = {}
    for row in _list_tender_bids(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        totals[row["compliance"]] += 1
        if row["awarded"]:
            totals["awarded"] += 1
        # Case/space variants are one package; keep the first
        # spelling seen as the display key.
        identity = (identity_key(row["package"]), identity_key(row["currency"]))
        key = display.setdefault(identity, (row["package"], row["currency"]))
        pkg = totals["packages"].setdefault(
            key,
            {
                "bids": 0,
                "lowest_overall": None,
                "lowest_overall_amount": None,
                "lowest_compliant": None,
                "lowest_compliant_amount": None,
                "awarded_bidder": None,
            },
        )
        pkg["bids"] += 1
        if row["is_lowest_overall"]:
            pkg["lowest_overall"] = row["bidder"]
            pkg["lowest_overall_amount"] = row["amount"]
        if row["is_lowest_compliant"]:
            pkg["lowest_compliant"] = row["bidder"]
            pkg["lowest_compliant_amount"] = row["amount"]
        if row["awarded"]:
            pkg["awarded_bidder"] = row["bidder"]
    return totals

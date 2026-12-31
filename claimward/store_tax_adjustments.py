"""Tax adjustment register (SPD GCC 47.1).

The Project Manager shall adjust the Contract Price if
taxes, duties, and other levies are changed between the date
28 days before the submission of bids for the Contract and
the date of the last Completion certificate.  The adjustment
shall be the change in the amount of tax payable by the
Contractor, provided such changes are not already reflected
in the Contract Price or are a result of GCC Clause 49.

Each entry records the levy kind chosen explicitly (never
defaulted), when it changed, the bid submission date (the
window opens 28 days before it), the last Completion
certificate date when issued, the signed change in the
amount payable as Decimal in a named currency, and whether
the change is already reflected in the Contract Price or is
a GCC 49 result, each chosen explicitly.  An entry is
eligible only inside the window (judged inclusive at both
ends) and neither already reflected nor a GCC 49 result;
every exclusion is named.  The Project Manager's adjustment
is a recorded fact on an eligible entry only: adjusting an
excluded entry is refused named, and an adjustment cannot
be recorded twice.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, optional_date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "tax": "tax",
    "duty": "duty",
    "other_levy": "other levy",
}

YES_NO = {"yes": "yes", "no": "no"}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


_optional_date = optional_date_field


ENTRY_FIELDS = (
    "reference",
    "levy_kind",
    "change_date",
    "bid_submission_date",
    "last_completion_certificate_date",
    "amount_change",
    "currency",
    "already_reflected",
    "price_adjustment_result",
    "description",
)


def _amount(fields: dict[str, Any]) -> Decimal:
    raw = str(fields.get("amount_change") or "").strip()
    if not raw:
        raise ValueError("amount_change is required — refused, nothing stored")
    amount = parse_decimal(raw, "amount_change")
    if amount == 0:
        raise ValueError("amount_change is zero; a change of zero adjusts nothing — refused, nothing stored")
    return amount


def window_start(bid_submission_date: str) -> str:
    """GCC 47.1 window opens 28 days before bid submission."""
    return (date.fromisoformat(bid_submission_date) - timedelta(days=28)).isoformat()


def exclusion_reason(row: dict[str, Any]) -> str | None:
    """Named GCC 47.1 exclusion, or None when eligible."""
    start = window_start(row["bid_submission_date"])
    if row["change_date"] < start:
        return (
            f"changed {row['change_date']}, before the GCC 47.1 window "
            f"opening {start} (28 days before bid submission "
            f"{row['bid_submission_date']}) — excluded, no adjustment"
        )
    last = row["last_completion_certificate_date"]
    if last and row["change_date"] > last:
        return (
            f"changed {row['change_date']}, after the last Completion "
            f"certificate {last} closing the GCC 47.1 window — "
            "excluded, no adjustment"
        )
    if row["already_reflected"] == "yes":
        return "already reflected in the Contract Price — excluded under GCC 47.1, no adjustment"
    if row["price_adjustment_result"] == "yes":
        return "a result of GCC Clause 49 price adjustment — excluded under GCC 47.1, no adjustment"
    return None


def tax_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    excluded = exclusion_reason(row)
    if excluded:
        return excluded
    if row["adjusted_date"]:
        return (
            f"eligible and adjusted {row['adjusted_date']} "
            f"({row['adjustment_reference']}) by {row['amount_change']} "
            f"{row['currency']} under GCC 47.1"
        )
    return (
        f"eligible under GCC 47.1 — awaiting the Project Manager's "
        f"adjustment of {row['amount_change']} {row['currency']}"
    )


def _list_tax_adjustments(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM tax_adjustments WHERE contract_id=? ORDER BY change_date, id",
            (contract_id,),
        )
    ]


def _get_tax_adjustment(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM tax_adjustments WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_tax_adjustment(self, entry_id), "tax adjustment")


@archived_guard("contract", "create_tax_adjustment")
def _create_tax_adjustment(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "levy_kind", KINDS)
        change_date = _date(fields, "change_date")
        bid_date = _date(fields, "bid_submission_date")
        last_cert = _optional_date(fields, "last_completion_certificate_date")
        amount = _amount(fields)
        currency = _required(fields, "currency")
        reflected = _choice(fields, "already_reflected", YES_NO)
        gcc49 = _choice(fields, "price_adjustment_result", YES_NO)
        description = _required(fields, "description")
        for row in _list_tax_adjustments(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "tax_adjustments",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                change_date,
                bid_date,
                last_cert,
                str(amount),
                currency,
                reflected,
                gcc49,
                description,
                f"{kind} changed {change_date} by {amount} {currency}: {description}",
            ),
        )


@archived_guard("tax_adjustment", "record_tax_adjustment")
def _record_tax_adjustment(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        excluded = exclusion_reason(row)
        if excluded:
            raise ValueError(
                f"entry {row['reference']} is {excluded}; the Project "
                "Manager adjusts only eligible changes under GCC 47.1 "
                "— refused, nothing changed"
            )
        if row["adjusted_date"]:
            raise ValueError(
                f"entry {row['reference']} already adjusted on "
                f"{row['adjusted_date']}; withdraw it with a reason "
                "before recording another — nothing changed"
            )
        adjusted = _date(fields, "adjusted_date")
        if adjusted < row["change_date"]:
            raise ValueError(
                f"adjusted_date {adjusted} is before the change date "
                f"{row['change_date']} of entry {row['reference']} "
                "— refused, nothing changed"
            )
        adj_ref = _required(fields, "adjustment_reference")
        history = (
            row["history"] + f"\nadjusted {adjusted} ({adj_ref}) by {row['amount_change']} {row['currency']}"
        ).strip()
        update_entry(
            self.conn,
            "tax_adjustments",
            ("adjusted_date", "adjustment_reference", "history"),
            (adjusted, adj_ref, history),
            entry_id,
        )


@archived_guard("tax_adjustment", "withdraw_tax_adjustment")
def _withdraw_tax_adjustment(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_tax_adjustment(self, entry_id)
        if not row:
            raise ValueError("tax adjustment entry not found — nothing changed")
        reason = _reason(reason)
        if not row["adjusted_date"]:
            raise ValueError(
                f"entry {row['reference']} has no adjustment recorded; there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\nadjustment withdrawn (was {row['adjusted_date']}"
            f" {row['adjustment_reference']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE tax_adjustments SET adjusted_date=NULL, adjustment_reference=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("tax_adjustment", "correct_tax_adjustment")
def _correct_tax_adjustment(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["adjusted_date"]:
            raise ValueError(
                f"entry {row['reference']} is adjusted on "
                f"{row['adjusted_date']}; withdraw the adjustment "
                "before correcting the amount — nothing changed"
            )
        amount = _amount(fields)
        currency = _required(fields, "currency")
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected amount/description (was {row['amount_change']}"
            f" {row['currency']}: {row['description']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "tax_adjustments",
            ("amount_change", "currency", "description", "history"),
            (str(amount), currency, description, history),
            entry_id,
        )


@archived_guard("tax_adjustment", "set_tax_adjustment_status")
def _set_tax_adjustment_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "tax_adjustments", _get_tax_adjustment(self, entry_id), status, reason, "tax adjustment"
        )


def _tax_adjustment_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "eligible": 0,
        "excluded": 0,
        "adjusted": 0,
        "awaiting_adjustment": 0,
        "currencies": {},
    }
    for row in _list_tax_adjustments(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if exclusion_reason(row):
            totals["excluded"] += 1
            continue
        totals["eligible"] += 1
        bucket = totals["currencies"].setdefault(row["currency"], {"eligible": Decimal("0"), "adjusted": Decimal("0")})
        bucket["eligible"] += Decimal(row["amount_change"])
        if row["adjusted_date"]:
            totals["adjusted"] += 1
            bucket["adjusted"] += Decimal(row["amount_change"])
        else:
            totals["awaiting_adjustment"] += 1
    for bucket in totals["currencies"].values():
        bucket["eligible"] = str(bucket["eligible"])
        bucket["adjusted"] = str(bucket["adjusted"])
    return totals

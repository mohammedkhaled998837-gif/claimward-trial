"""Suspension of Bank Loan or Credit register (SPD GCC 65.1).

If the Bank suspends the Loan or Credit to the Employer, from
which part of the payments to the Contractor are being made:
(a) the Employer is obligated to notify the Contractor of the
suspension within 7 days of having received the Bank's
suspension notice; (b) if the Contractor has not received sums
due to it within the 28 days for payment provided for in GCC
45.1, the Contractor may immediately issue a 14-day termination
notice (GCC 65.1).

Each entry records one suspension: loan or credit chosen
explicitly, the Bank notice reference, and the date the
Employer received it; the notify deadline (received + 7 days)
is derived, never typed.  Employer notification, sums due
(Decimal amount in a named currency, payment period start,
received yes/no chosen explicitly) and any termination notice
are recorded as facts, each withdrawable with a written reason.
A termination notice is refused naming GCC 65.1(b) unless sums
are recorded, still unreceived, and the notice date is after
the 28-day payment deadline; its effective date (notice + 14
days) is derived.  Awaiting/overdue notification is judged
only at a chosen as-of date.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_identity import identity_key
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

FACILITY_KINDS = {
    "loan": "Loan",
    "credit": "Credit",
}

RECEIVED_CHOICES = {
    "yes": "received",
    "no": "not received",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "facility_kind",
    "bank_notice_reference",
    "employer_received_date",
    "description",
)


def notify_deadline(row: dict[str, Any]) -> str:
    return (date.fromisoformat(row["employer_received_date"]) + timedelta(days=7)).isoformat()


def payment_deadline(row: dict[str, Any]) -> str | None:
    if not row["payment_period_start"]:
        return None
    return (date.fromisoformat(row["payment_period_start"]) + timedelta(days=28)).isoformat()


def notice_effective(row: dict[str, Any]) -> str | None:
    if not row["notice_date"]:
        return None
    return (date.fromisoformat(row["notice_date"]) + timedelta(days=14)).isoformat()


def _list_loan_suspensions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM loan_suspensions WHERE contract_id=? ORDER BY employer_received_date, id",
            (contract_id,),
        )
    ]


def _get_loan_suspension(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM loan_suspensions WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_loan_suspension(self, entry_id), "loan suspension")


@archived_guard("contract", "create_loan_suspension")
def _create_loan_suspension(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        facility_kind = _choice(fields, "facility_kind", FACILITY_KINDS)
        bank_notice_reference = _required(fields, "bank_notice_reference")
        received = _date(fields, "employer_received_date")
        description = _required(fields, "description")
        for row in _list_loan_suspensions(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "loan_suspensions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                facility_kind,
                bank_notice_reference,
                received,
                description,
                f"Bank suspended the {facility_kind} (notice "
                f"{bank_notice_reference}); Employer received it {received}, "
                f"notify Contractor by "
                f"{(date.fromisoformat(received) + timedelta(days=7)).isoformat()} "
                f"(GCC 65.1(a)): {description}",
            ),
        )


@archived_guard("loan_suspension", "notify_loan_suspension")
def _notify_loan_suspension(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["notified_date"]:
            raise ValueError(
                f"entry {row['reference']} was already notified on "
                f"{row['notified_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        notified = _date(fields, "notified_date")
        if notified < row["employer_received_date"]:
            raise ValueError(
                f"notified_date {notified} is before the Employer received "
                f"the Bank notice {row['employer_received_date']} for entry "
                f"{row['reference']} — refused, nothing changed"
            )
        deadline = notify_deadline(row)
        verdict = (
            "on time"
            if notified <= deadline
            else (f"late by {(date.fromisoformat(notified) - date.fromisoformat(deadline)).days} days")
        )
        history = (
            row["history"] + f"\nEmployer notified Contractor {notified} ({verdict}; deadline {deadline}, GCC 65.1(a))"
        ).strip()
        update_entry(self.conn, "loan_suspensions", ("notified_date", "history"), (notified, history), entry_id)


@archived_guard("loan_suspension", "record_loan_suspension_sums")
def _record_loan_suspension_sums(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["sums_amount"]:
            raise ValueError(
                f"entry {row['reference']} already has sums recorded; "
                "withdraw them with a reason before recording others — "
                "nothing changed"
            )
        start = _date(fields, "payment_period_start")
        raw_amount = _required(fields, "amount")
        try:
            amount = Decimal(raw_amount)
        except InvalidOperation:
            raise ValueError(f"amount {raw_amount!r} is not a number — refused, nothing stored") from None
        if not amount.is_finite() or amount <= 0:
            raise ValueError(f"amount {raw_amount!r} must be greater than zero — refused, nothing stored")
        currency = _required(fields, "currency")
        received = _choice(fields, "received", RECEIVED_CHOICES)
        received_date = _optional(fields, "received_date")
        if received == "yes" and not received_date:
            raise ValueError("received_date is required when received is yes — refused, nothing stored")
        if received == "no" and received_date:
            raise ValueError(f"received_date {received_date!r} cannot stand with received no — refused, nothing stored")
        if received_date:
            received_date = parse_date(received_date, "received_date")
            if received_date < start:
                raise ValueError(
                    f"received_date {received_date} is before the payment "
                    f"period start {start} — refused, nothing changed"
                )
        deadline = (date.fromisoformat(start) + timedelta(days=28)).isoformat()
        amount_text = format(amount.normalize(), "f")
        history = (
            row["history"] + f"\nsums due {amount_text} {currency}, payment period from "
            f"{start}, 28-day deadline {deadline} (GCC 45.1); "
            + (f"received {received_date}" if received == "yes" else "not received")
        ).strip()
        update_entry(
            self.conn,
            "loan_suspensions",
            ("payment_period_start", "sums_amount", "sums_currency", "sums_received", "sums_received_date", "history"),
            (start, amount_text, currency, received, received_date or None, history),
            entry_id,
        )


@archived_guard("loan_suspension", "termination_notice_loan_suspension")
def _termination_notice_loan_suspension(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["notice_date"]:
            raise ValueError(
                f"entry {row['reference']} already has a termination notice "
                f"dated {row['notice_date']}; withdraw it with a reason "
                "before recording another — nothing changed"
            )
        notice = _date(fields, "notice_date")
        deadline = payment_deadline(row)
        if deadline is None or row["sums_received"] != "no" or notice <= deadline:
            raise ValueError(
                "a 14-day termination notice under GCC 65.1(b) needs sums "
                "recorded, still not received, and a notice date after the "
                f"28-day payment deadline ({deadline or 'no sums recorded'}) "
                f"for entry {row['reference']} — refused, nothing changed"
            )
        effective = (date.fromisoformat(notice) + timedelta(days=14)).isoformat()
        history = (
            row["history"] + f"\n14-day termination notice issued {notice}, effective {effective} (GCC 65.1(b))"
        ).strip()
        update_entry(self.conn, "loan_suspensions", ("notice_date", "history"), (notice, history), entry_id)


@archived_guard("loan_suspension", "withdraw_loan_suspension_fact")
def _withdraw_loan_suspension_fact(self: Store, entry_id: int, fact: str, reason: str) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        reason = _reason(reason)
        columns = {
            "notification": ("notified_date",),
            "sums": ("payment_period_start", "sums_amount", "sums_currency", "sums_received", "sums_received_date"),
            "notice": ("notice_date",),
        }[fact]
        if not row[columns[0]]:
            raise ValueError(
                f"entry {row['reference']} has no {fact} recorded; there is nothing to withdraw — nothing changed"
            )
        if fact == "sums" and row["notice_date"]:
            raise ValueError(
                f"entry {row['reference']} has a termination notice standing "
                "on these sums; withdraw the notice first — nothing changed"
            )
        was = ", ".join(str(row[c]) for c in columns if row[c])
        history = (row["history"] + f"\n{fact} withdrawn (was {was}): {reason}").strip()
        assignments = ", ".join(f"{c}=NULL" for c in columns)
        self.conn.execute(
            f"UPDATE loan_suspensions SET {assignments}, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("loan_suspension", "correct_loan_suspension")
def _correct_loan_suspension(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected description (was {row['description']}): {reason}").strip()
        update_entry(self.conn, "loan_suspensions", ("description", "history"), (description, history), entry_id)


@archived_guard("loan_suspension", "set_loan_suspension_status")
def _set_loan_suspension_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "loan_suspensions", _get_loan_suspension(self, entry_id), status, reason, "loan suspension"
        )


def loan_suspension_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one suspension at the chosen as-of date."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    deadline = notify_deadline(row)
    if row["notified_date"]:
        if row["notified_date"] <= deadline:
            note = f"notified {row['notified_date']} on time (deadline {deadline}, GCC 65.1(a))"
        else:
            late = (date.fromisoformat(row["notified_date"]) - date.fromisoformat(deadline)).days
            note = f"notified {row['notified_date']} late by {late} days (deadline {deadline}, GCC 65.1(a))"
    elif as_of is None:
        note = f"not yet notified; deadline {deadline} (GCC 65.1(a)) — choose an as_of date to judge"
    elif as_of.isoformat() > deadline:
        overdue = (as_of - date.fromisoformat(deadline)).days
        note = f"not notified at {as_of.isoformat()}: {overdue} days past the {deadline} deadline (GCC 65.1(a))"
    else:
        note = f"awaiting notification at {as_of.isoformat()}; deadline {deadline} (GCC 65.1(a))"
    if row["sums_amount"]:
        pdeadline = payment_deadline(row)
        if row["sums_received"] == "yes":
            note += (
                f"; sums {row['sums_amount']} {row['sums_currency']} received "
                f"{row['sums_received_date']} (28-day deadline {pdeadline})"
            )
        else:
            note += (
                f"; sums {row['sums_amount']} {row['sums_currency']} not "
                f"received, 28-day deadline {pdeadline} (GCC 45.1)"
            )
    if row["notice_date"]:
        note += f"; 14-day termination notice {row['notice_date']}, effective {notice_effective(row)} (GCC 65.1(b))"
    return note


def _loan_suspension_totals(self: Store, contract_id: int) -> dict[str, int]:
    totals = {"standing": 0, "notified": 0, "on_time": 0, "late": 0, "notices": 0, "unpaid": 0}
    for row in _list_loan_suspensions(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        if row["notified_date"]:
            totals["notified"] += 1
            totals["on_time" if row["notified_date"] <= notify_deadline(row) else "late"] += 1
        if row["notice_date"]:
            totals["notices"] += 1
        if row["sums_amount"] and row["sums_received"] == "no":
            totals["unpaid"] += 1
    return totals

"""Final account submissions register (SPD GCC 59.1).

The Contractor shall supply the Project Manager with a detailed
account of the total amount that the Contractor considers
payable under the Contract before the end of the Defects
Liability Period.  The Project Manager shall issue a Defects
Liability Certificate and certify any final payment due within
56 days of receiving the Contractor's account if it is correct
and complete; if it is not, the Project Manager shall issue
within 56 days a schedule stating the scope of the corrections
or additions necessary.  If the Final Account is still
unsatisfactory after it has been resubmitted, the Project
Manager shall decide on the amount payable and issue a payment
certificate (GCC 59.1).

Each entry is one final account submission: reference,
submitted date, Defects Liability Period end date as typed,
and the claimed total as a non-negative Decimal in a named
currency (zero is written zero).  A submission on or after
the period end is named late against the clause, not refused:
the record states what happened.  The response state is
chosen explicitly with no default.  Awaiting carries no
response fields and is named against the 56-day deadline
computed from the submitted date.  Certified needs the
response date (not before submission), the Defects Liability
Certificate reference, and the certified final payment as a
non-negative Decimal in the same currency.  A corrections
schedule needs the response date, the schedule reference, and
the scope of corrections or additions as typed, and no final
amount.  PM decided needs the resubmitted date, a decision
date not before resubmission, the decided amount, and the
payment certificate reference, and is named still
unsatisfactory after resubmission.  An initial response (certified or corrections schedule)
after the 56-day deadline is named late by exact days; the
clause states no period for the PM decision after
resubmission, so none is invented for it.  Cross-state
fields are refused.  Correction of the response state and
cancel/restore need a written reason and history is
preserved.  Money is Decimal end to end, stored as TEXT, and
claimed and final totals are per currency, separate, never
mixed.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

RESPONSE_STATES = {
    "awaiting": "Awaiting PM response",
    "certified": "Correct and complete, certified",
    "corrections_schedule": "Schedule of corrections issued",
    "pm_decided": "Still unsatisfactory, PM decided",
}

_RESPONSE_FIELDS = (
    "response_date",
    "dlc_reference",
    "final_amount",
    "schedule_reference",
    "schedule_scope",
    "resubmitted_date",
    "payment_certificate_reference",
)


_required = required_field


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


def _amount(fields: dict[str, Any], name: str) -> str:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — refused, nothing stored")
    amount = parse_decimal(raw, name)
    if amount < 0:
        raise ValueError(f"{name} {amount} is negative — refused, nothing stored")
    return str(amount)


def _blank() -> dict[str, Any]:
    return {name: "" for name in _RESPONSE_FIELDS}


def _response(fields: dict[str, Any], submitted_date: str) -> dict[str, Any]:
    state = _choice(fields, "response_state", RESPONSE_STATES)
    out = _blank()
    out["response_state"] = state
    if state == "awaiting":
        carried = [name for name in _RESPONSE_FIELDS if str(fields.get(name) or "").strip()]
        if carried:
            raise ValueError(f"awaiting carries no {', '.join(carried)} — refused, nothing stored")
        return out
    response_date = _date(fields, "response_date")
    if response_date < submitted_date:
        raise ValueError(
            f"response_date {response_date} is before submitted_date {submitted_date} — refused, nothing stored"
        )
    out["response_date"] = response_date
    if state == "certified":
        carried = [
            name
            for name in ("schedule_reference", "schedule_scope", "resubmitted_date", "payment_certificate_reference")
            if str(fields.get(name) or "").strip()
        ]
        if carried:
            raise ValueError(
                f"certified carries no {', '.join(carried)}; the account is correct and "
                "complete (GCC 59.1) — refused, nothing stored"
            )
        out["dlc_reference"] = _required(fields, "dlc_reference")
        out["final_amount"] = _amount(fields, "final_amount")
        return out
    if state == "corrections_schedule":
        carried = [
            name
            for name in ("dlc_reference", "final_amount", "resubmitted_date", "payment_certificate_reference")
            if str(fields.get(name) or "").strip()
        ]
        if carried:
            raise ValueError(f"corrections_schedule carries no {', '.join(carried)} — refused, nothing stored")
        out["schedule_reference"] = _required(fields, "schedule_reference")
        out["schedule_scope"] = _required(fields, "schedule_scope")
        return out
    carried = [
        name
        for name in ("dlc_reference", "schedule_reference", "schedule_scope")
        if str(fields.get(name) or "").strip()
    ]
    if carried:
        raise ValueError(f"pm_decided carries no {', '.join(carried)} — refused, nothing stored")
    resubmitted = _date(fields, "resubmitted_date")
    if resubmitted < submitted_date:
        raise ValueError(
            f"resubmitted_date {resubmitted} is before submitted_date {submitted_date} — refused, nothing stored"
        )
    if response_date < resubmitted:
        raise ValueError(
            f"response_date {response_date} is before resubmitted_date {resubmitted}; the Project "
            "Manager decides only after the Final Account has been resubmitted (GCC 59.1) "
            "— refused, nothing stored"
        )
    out["resubmitted_date"] = resubmitted
    out["final_amount"] = _amount(fields, "final_amount")
    out["payment_certificate_reference"] = _required(fields, "payment_certificate_reference")
    return out


def response_deadline(submitted_date: str) -> str:
    """GCC 59.1: PM response within 56 days of receiving the account."""
    return (date.fromisoformat(submitted_date) + timedelta(days=56)).isoformat()


def final_account_standing(row: dict[str, Any]) -> str:
    """Named standing of one submission; lateness named by exact days."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    text = f"{row['reference']}: claimed {row['claimed_amount']} {row['currency']}, submitted {row['submitted_date']}"
    if row["submitted_date"] >= row["dlp_end_date"]:
        text += (
            f", submitted after the end of the Defects Liability Period ({row['dlp_end_date']}), named against GCC 59.1"
        )
    deadline = response_deadline(row["submitted_date"])
    state = row["response_state"]
    if state == "awaiting":
        return text + f"; awaiting the Project Manager response due within 56 days, by {deadline} (GCC 59.1)"
    days = (date.fromisoformat(row["response_date"]) - date.fromisoformat(row["submitted_date"])).days
    timing = f"responded {row['response_date']} ({days} days)"
    if state in ("certified", "corrections_schedule") and row["response_date"] > deadline:
        late = (date.fromisoformat(row["response_date"]) - date.fromisoformat(deadline)).days
        timing += f", {late} days after the 56-day deadline {deadline}, named against GCC 59.1"
    if state == "certified":
        return (
            text + f"; correct and complete, Defects Liability Certificate {row['dlc_reference']} "
            f"issued and final payment {row['final_amount']} {row['currency']} certified, {timing} (GCC 59.1)"
        )
    if state == "corrections_schedule":
        return (
            text + f"; not correct and complete, schedule {row['schedule_reference']} of corrections "
            f"or additions issued ({row['schedule_scope']}), {timing} (GCC 59.1)"
        )
    return (
        text + f"; still unsatisfactory after resubmission {row['resubmitted_date']}, the Project "
        f"Manager decided {row['final_amount']} {row['currency']} payable and issued payment "
        f"certificate {row['payment_certificate_reference']}, {timing} (GCC 59.1)"
    )


def _list_final_accounts(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM final_accounts WHERE contract_id=? ORDER BY submitted_date, reference, id",
            (contract_id,),
        )
    ]


def _get_final_account(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM final_accounts WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_final_account(self, entry_id), "final account")


def _history_response(response: dict[str, Any]) -> str:
    text = f"response {response['response_state']}"
    if response["response_date"]:
        text += f" {response['response_date']}"
    if response["dlc_reference"]:
        text += f", Defects Liability Certificate {response['dlc_reference']}"
    if response["final_amount"]:
        text += f", final {response['final_amount']}"
    if response["schedule_reference"]:
        text += f", schedule {response['schedule_reference']}: {response['schedule_scope']}"
    if response["resubmitted_date"]:
        text += f", resubmitted {response['resubmitted_date']}"
    if response["payment_certificate_reference"]:
        text += f", payment certificate {response['payment_certificate_reference']}"
    return text


_COLUMNS = ("response_state",) + _RESPONSE_FIELDS


@archived_guard("contract", "create_final_account")
def _create_final_account(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        submitted_date = _date(fields, "submitted_date")
        dlp_end_date = _date(fields, "dlp_end_date")
        claimed_amount = _amount(fields, "claimed_amount")
        currency = _required(fields, "currency")
        response = _response(fields, submitted_date)
        refuse_duplicate_reference(_list_final_accounts(self, contract_id), reference)
        history = (
            f"submitted {submitted_date}, Defects Liability Period ends {dlp_end_date}, "
            f"claimed {claimed_amount} {currency}; " + _history_response(response)
        )
        cur = self.conn.execute(
            "INSERT INTO final_accounts (contract_id, reference, "
            "submitted_date, dlp_end_date, claimed_amount, currency, "
            + ", ".join(_COLUMNS)
            + ", history) VALUES (?, ?, ?, ?, ?, ?, "
            + ", ".join("?" for _ in _COLUMNS)
            + ", ?)",
            (
                contract_id,
                reference,
                submitted_date,
                dlp_end_date,
                claimed_amount,
                currency,
                *(response[name] for name in _COLUMNS),
                history,
            ),
        )
        self.conn.commit()
        return cur.lastrowid


@archived_guard("final_account", "correct_final_account")
def _correct_final_account(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        response = _response(fields, row["submitted_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected response state (was {row['response_state']}, "
            + _history_response(response)
            + f"): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE final_accounts SET " + ", ".join(f"{name}=?" for name in _COLUMNS) + ", history=? WHERE id=?",
            (*(response[name] for name in _COLUMNS), history, entry_id),
        )
        self.conn.commit()


@archived_guard("final_account", "set_final_account_status")
def _set_final_account_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "final_accounts", _get_final_account(self, entry_id), status, reason, "final account"
        )


def _final_account_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_final_accounts(self, contract_id) if r["status"] == "standing"]
    claimed_by_currency: dict[str, Decimal] = {}
    final_by_currency: dict[str, Decimal] = {}
    for row in rows:
        claimed_by_currency[row["currency"]] = claimed_by_currency.get(row["currency"], Decimal("0")) + Decimal(
            row["claimed_amount"]
        )
        if row["response_state"] in ("certified", "pm_decided"):
            final_by_currency[row["currency"]] = final_by_currency.get(row["currency"], Decimal("0")) + Decimal(
                row["final_amount"]
            )
    return {
        "standing": len(rows),
        "awaiting": sum(1 for r in rows if r["response_state"] == "awaiting"),
        "certified": sum(1 for r in rows if r["response_state"] == "certified"),
        "corrections_schedule": sum(1 for r in rows if r["response_state"] == "corrections_schedule"),
        "pm_decided": sum(1 for r in rows if r["response_state"] == "pm_decided"),
        "submitted_late": sum(1 for r in rows if r["submitted_date"] >= r["dlp_end_date"]),
        "response_late": sum(
            1
            for r in rows
            if r["response_state"] in ("certified", "corrections_schedule")
            and r["response_date"] > response_deadline(r["submitted_date"])
        ),
        "claimed_by_currency": claimed_by_currency,
        "final_by_currency": final_by_currency,
    }

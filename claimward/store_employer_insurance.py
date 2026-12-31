"""Employer-effected insurance premium recovery (SPD GCC 13.2).

If the Contractor does not provide any of the policies and
certificates required, the Employer may effect the insurance
which the Contractor should have provided and recover the
premiums the Employer has paid from payments otherwise due to
the Contractor or, if no payment is due, the payment of the
premiums shall be a debt due (GCC 13.2).

Each entry names what was not provided (policy, certificate, or
both), the insured event chosen explicitly, the policy the
Employer effected, and the premium the Employer paid as Decimal
money in a named currency.  The recovery state is chosen
explicitly -- recover from payments otherwise due, debt due
because no payment is due, or recovered with its reference and
date -- and is never guessed.  Outstanding and recovered money
are totalled per currency and never mixed.  Correction and
cancel/restore need a written reason and history is preserved.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import name_too_long
from .store_insurance import EVENTS
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

MISSING_KINDS = {
    "policy": "policy not provided",
    "certificate": "certificate not provided",
    "both": "policy and certificate not provided",
}

RECOVERY_STATES = {
    "from_payments_due": "recover from payments otherwise due to the Contractor",
    "debt_due": "debt due, no payment due",
    "recovered": "recovered",
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "missing_kind",
    "event_kind",
    "other_event",
    "description",
    "insurer",
    "policy_reference",
    "effected_date",
    "premium",
    "currency",
    "premium_paid_date",
    "recovery_state",
    "recovery_reference",
    "recovery_date",
)


def _recovery(fields: dict[str, Any], premium_paid_date: str) -> tuple[str, str, str]:
    state = str(fields.get("recovery_state") or "").strip()
    if state not in RECOVERY_STATES:
        raise ValueError(
            f"recovery_state must be chosen explicitly as one of "
            f"{sorted(RECOVERY_STATES)} (got {state!r}); GCC 13.2 "
            "recovers from payments otherwise due or, if no "
            "payment is due, as a debt due — never guessed, "
            "refused, nothing stored"
        )
    reference = str(fields.get("recovery_reference") or "").strip()
    raw_date = str(fields.get("recovery_date") or "").strip()
    if state != "recovered" and (reference or raw_date):
        raise ValueError(
            "recovery_reference/recovery_date named but the premium "
            "is not recorded as recovered — refused, nothing stored"
        )
    if state == "recovered":
        if not reference:
            raise ValueError(
                "recovery_reference is required: a recovered premium must name its recovery — refused, nothing stored"
            )
        too_long = name_too_long("recovery_reference", reference)
        if too_long:
            raise ValueError(too_long)
        if not raw_date:
            raise ValueError(
                "recovery_date is required: a recovered premium must "
                "name when it was recovered — refused, nothing stored"
            )
        recovery_date = parse_date(raw_date, "recovery_date")
        if premium_paid_date and recovery_date < premium_paid_date:
            raise ValueError(
                f"recovery_date {recovery_date} is before "
                f"premium_paid_date {premium_paid_date}; a premium "
                "cannot be recovered before the Employer paid it "
                "(GCC 13.2) — refused, nothing stored"
            )
        return state, reference, recovery_date
    return state, "", ""


def employer_insurance_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    label = (
        f"{row['reference']}: {MISSING_KINDS[row['missing_kind']]}, "
        f"premium {row['premium']} {row['currency']} paid by the "
        f"Employer on {row['premium_paid_date']}"
    )
    if row["recovery_state"] == "recovered":
        return f"{label}; recovered {row['recovery_date']} ({row['recovery_reference']}) — GCC 13.2"
    if row["recovery_state"] == "debt_due":
        return f"{label}; no payment is due, so the premium is a debt due — GCC 13.2"
    return f"{label}; to be recovered from payments otherwise due to the Contractor — GCC 13.2"


def _list_employer_insurance(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM employer_insurance WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_employer_insurance(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM employer_insurance WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_employer_insurance(self, entry_id), "employer insurance")


@archived_guard("contract", "create_employer_insurance")
def _create_employer_insurance(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        missing_kind = str(fields.get("missing_kind") or "").strip()
        if missing_kind not in MISSING_KINDS:
            raise ValueError(
                f"missing_kind must be chosen explicitly as one of "
                f"{sorted(MISSING_KINDS)} (got {missing_kind!r}); "
                "what the Contractor did not provide is never "
                "guessed — refused, nothing stored"
            )
        event_kind = str(fields.get("event_kind") or "").strip()
        if event_kind not in EVENTS:
            raise ValueError("event_kind is required: choose the insured event explicitly — refused, nothing stored")
        other_event = str(fields.get("other_event") or "").strip()
        if event_kind == "other" and not other_event:
            raise ValueError("other_event is required: name the other insured event — refused, nothing stored")
        if event_kind != "other" and other_event:
            raise ValueError(
                f"other_event {other_event} named on a listed event; "
                "name it only for the other event — refused, "
                "nothing stored"
            )
        if other_event:
            too_long = name_too_long("other_event", other_event)
            if too_long:
                raise ValueError(too_long)
        description = _required(fields, "description")
        insurer = _required(fields, "insurer")
        policy_reference = _required(fields, "policy_reference")
        effected_date = parse_date(_required(fields, "effected_date"), "effected_date")
        premium_raw = str(fields.get("premium") or "").strip()
        if not premium_raw:
            raise ValueError(
                "premium is required: write the premium the Employer paid explicitly — refused, nothing stored"
            )
        premium = parse_decimal(premium_raw, "premium")
        if premium <= 0:
            raise ValueError(
                f"premium {premium} must be above zero; GCC 13.2 "
                "recovers premiums the Employer has paid — refused, "
                "nothing stored"
            )
        currency = _required(fields, "currency")
        premium_paid_date = parse_date(_required(fields, "premium_paid_date"), "premium_paid_date")
        if premium_paid_date < effected_date:
            raise ValueError(
                f"premium_paid_date {premium_paid_date} is before "
                f"effected_date {effected_date}; the premium cannot "
                "be paid before the Employer effected the insurance "
                "— refused, nothing stored"
            )
        state, recovery_reference, recovery_date = _recovery(fields, premium_paid_date)
        refuse_duplicate_reference(_list_employer_insurance(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "employer_insurance",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                missing_kind,
                event_kind,
                other_event,
                description,
                insurer,
                policy_reference,
                effected_date,
                format(premium, "f"),
                currency,
                premium_paid_date,
                state,
                recovery_reference,
                recovery_date,
                (
                    f"{missing_kind} not provided ({event_kind}); "
                    f"Employer effected {policy_reference} with "
                    f"{insurer}, premium {format(premium, 'f')} "
                    f"{currency} paid {premium_paid_date}, {state}"
                ),
            ),
        )


@archived_guard("employer_insurance", "correct_employer_insurance")
def _correct_employer_insurance(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        state, recovery_reference, recovery_date = _recovery(fields, row["premium_paid_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected recovery (was {row['recovery_state']} "
            f"{row['recovery_reference']!r} {row['recovery_date']!r}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "employer_insurance",
            ("recovery_state", "recovery_reference", "recovery_date", "history"),
            (state, recovery_reference, recovery_date, history),
            entry_id,
        )


@archived_guard("employer_insurance", "set_employer_insurance_status")
def _set_employer_insurance_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "employer_insurance",
            _get_employer_insurance(self, entry_id),
            status,
            reason,
            "employer insurance",
        )


def _employer_insurance_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_employer_insurance(self, contract_id) if r["status"] == "standing"]
    outstanding: dict[str, Decimal] = {}
    recovered_money: dict[str, Decimal] = {}
    for row in rows:
        bucket = recovered_money if row["recovery_state"] == "recovered" else outstanding
        bucket[row["currency"]] = bucket.get(row["currency"], Decimal("0")) + Decimal(row["premium"])
    totals: dict[str, Any] = {
        "standing": len(rows),
        "outstanding": outstanding,
        "recovered_money": recovered_money,
    }
    for kind in MISSING_KINDS:
        totals[kind] = sum(1 for r in rows if r["missing_kind"] == kind)
    for state in RECOVERY_STATES:
        totals[state] = sum(1 for r in rows if r["recovery_state"] == state)
    return totals

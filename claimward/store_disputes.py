"""Dispute procedure register (SPD GCC 24.1-24.4).

If the Contractor believes a Project Manager decision was
outside the authority given to the Project Manager by the
Contract or was wrongly taken, the decision is referred to the
Adjudicator within 14 days of notification of the PM decision
(GCC 24.1).  The Adjudicator gives a decision in writing within
28 days of receipt of a notification of a dispute (GCC 24.2),
is paid by the hour at the PCC rate together with PCC
reimbursable expenses, and the cost is divided equally between
the Employer and the Contractor whatever decision is reached.
Either party may refer the Adjudicator's decision to an
Arbitrator within 28 days of the written decision; if neither
does, the decision is final and binding (GCC 24.3).  Arbitration
is conducted under the institution and in the place specified
in the PCC (GCC 24.4).

The register records each dispute exactly as it happens — the
ground, the outcome, and the party referring to arbitration are
chosen explicitly, never defaulted.  A late referral, decision,
or arbitration referral is a recorded fact named late by its
days, not refused; final-and-binding and overdue judgements are
made only at a chosen as-of date.  Money is Decimal end to end
and currencies are never mixed.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

GROUNDS = {
    "outside_authority": "outside the PM's authority",
    "wrongly_taken": "wrongly taken",
}

OUTCOMES = {
    "pm_decision_upheld": "PM decision upheld",
    "pm_decision_overturned": "PM decision overturned",
    "other": "other outcome, as written",
}

PARTIES = {
    "employer": "Employer",
    "contractor": "Contractor",
}

REFERRAL_DAYS = 14
DECISION_DAYS = 28
ARBITRATION_DAYS = 28


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "pm_decision_reference",
    "pm_decision_notified_date",
    "ground",
    "description",
)


def _amount(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required (write 0 if none) — refused, nothing stored")
    value = parse_decimal(raw, name)
    if value < 0:
        raise ValueError(f"{name} must not be negative (got {raw!r}) — refused, nothing stored")
    return value


def _list_disputes(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "disputes", contract_id, "pm_decision_notified_date")


def _get_dispute(self: Store, dispute_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "disputes", dispute_id)


def _standing_row(self: Store, dispute_id: int) -> dict[str, Any]:
    row = _get_dispute(self, dispute_id)
    if not row:
        raise ValueError("dispute not found — nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"dispute {row['reference']} is {row['status']} — nothing changed")
    return row


@archived_guard("contract", "create_dispute")
def _create_dispute(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        pm_reference = _required(fields, "pm_decision_reference")
        notified = _date(fields, "pm_decision_notified_date")
        ground = _choice(fields, "ground", GROUNDS)
        description = _required(fields, "description")
        for row in _list_disputes(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"dispute {reference} is the same dispute as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one dispute) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "disputes",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                pm_reference,
                notified,
                ground,
                description,
                f"PM decision {pm_reference} notified {notified}, ground {ground}: {description}",
            ),
        )


@archived_guard("dispute", "record_dispute_referral")
def _record_dispute_referral(self: Store, dispute_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, dispute_id)
        if row["referral_date"]:
            raise ValueError(
                f"dispute {row['reference']} already has a referral to the "
                f"Adjudicator on {row['referral_date']}; withdraw it with a "
                "reason before recording another — nothing changed"
            )
        referral = _date(fields, "referral_date")
        if referral < row["pm_decision_notified_date"]:
            raise ValueError(
                f"referral_date {referral} is before the PM decision "
                f"notification date {row['pm_decision_notified_date']} of "
                f"dispute {row['reference']} — refused, nothing changed"
            )
        days = (date.fromisoformat(referral) - date.fromisoformat(row["pm_decision_notified_date"])).days
        late = f", late by {days - REFERRAL_DAYS} days" if days > REFERRAL_DAYS else ""
        history = (row["history"] + f"\nreferred to the Adjudicator {referral} ({days} days{late})").strip()
        update_entry(self.conn, "disputes", ("referral_date", "history"), (referral, history), dispute_id)


@archived_guard("dispute", "record_dispute_decision")
def _record_dispute_decision(self: Store, dispute_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, dispute_id)
        if not row["referral_date"]:
            raise ValueError(
                f"dispute {row['reference']} has no referral to the "
                "Adjudicator recorded; record the referral before the "
                "decision — refused, nothing changed"
            )
        if row["decision_date"]:
            raise ValueError(
                f"dispute {row['reference']} already has an Adjudicator "
                f"decision on {row['decision_date']}; withdraw it with a "
                "reason before recording another — nothing changed"
            )
        decision = _date(fields, "decision_date")
        outcome = _choice(fields, "outcome", OUTCOMES)
        summary = _required(fields, "summary")
        if decision < row["referral_date"]:
            raise ValueError(
                f"decision_date {decision} is before the referral date "
                f"{row['referral_date']} of dispute {row['reference']} "
                "— refused, nothing changed"
            )
        days = (date.fromisoformat(decision) - date.fromisoformat(row["referral_date"])).days
        late = f", late by {days - DECISION_DAYS} days" if days > DECISION_DAYS else ""
        history = (
            row["history"] + f"\nAdjudicator decision {decision} ({days} days{late}) {outcome}: {summary}"
        ).strip()
        update_entry(
            self.conn,
            "disputes",
            ("decision_date", "outcome", "summary", "history"),
            (decision, outcome, summary, history),
            dispute_id,
        )


@archived_guard("dispute", "record_dispute_arbitration")
def _record_dispute_arbitration(self: Store, dispute_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, dispute_id)
        if not row["decision_date"]:
            raise ValueError(
                f"dispute {row['reference']} has no Adjudicator decision "
                "recorded; record the decision before an arbitration "
                "referral — refused, nothing changed"
            )
        if row["arbitration_date"]:
            raise ValueError(
                f"dispute {row['reference']} already has an arbitration "
                f"referral on {row['arbitration_date']}; withdraw it with a "
                "reason before recording another — nothing changed"
            )
        party = _choice(fields, "party", PARTIES)
        arbitration = _date(fields, "arbitration_date")
        institution = _required(fields, "institution")
        if arbitration < row["decision_date"]:
            raise ValueError(
                f"arbitration_date {arbitration} is before the Adjudicator "
                f"decision date {row['decision_date']} of dispute "
                f"{row['reference']} — refused, nothing changed"
            )
        days = (date.fromisoformat(arbitration) - date.fromisoformat(row["decision_date"])).days
        late = f", late by {days - ARBITRATION_DAYS} days" if days > ARBITRATION_DAYS else ""
        history = (
            row["history"] + f"\nreferred to arbitration by {party} {arbitration} ({days} days{late}) at {institution}"
        ).strip()
        update_entry(
            self.conn,
            "disputes",
            ("arbitration_party", "arbitration_date", "arbitration_institution", "history"),
            (party, arbitration, institution, history),
            dispute_id,
        )


@archived_guard("dispute", "record_dispute_cost")
def _record_dispute_cost(self: Store, dispute_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, dispute_id)
        if row["cost_currency"]:
            raise ValueError(
                f"dispute {row['reference']} already has an Adjudicator "
                "cost recorded; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        hours = _amount(fields, "hours")
        hourly_rate = _amount(fields, "hourly_rate")
        expenses = _amount(fields, "expenses")
        currency = _required(fields, "currency")
        total = hours * hourly_rate + expenses
        history = (
            row["history"]
            + f"\nAdjudicator cost {hours} h x {hourly_rate} + {expenses} expenses"
            + f" = {total} {currency}, each party half {total / 2} {currency}"
        ).strip()
        update_entry(
            self.conn,
            "disputes",
            ("cost_hours", "cost_hourly_rate", "cost_expenses", "cost_currency", "history"),
            (str(hours), str(hourly_rate), str(expenses), currency, history),
            dispute_id,
        )


# fact -> (columns to clear, label)
_WITHDRAWABLE = {
    "referral": (("referral_date",), "referral to the Adjudicator"),
    "decision": (("decision_date", "outcome", "summary"), "Adjudicator decision"),
    "arbitration": (
        ("arbitration_party", "arbitration_date", "arbitration_institution"),
        "arbitration referral",
    ),
    "cost": (
        ("cost_hours", "cost_hourly_rate", "cost_expenses", "cost_currency"),
        "Adjudicator cost",
    ),
}


@archived_guard("dispute", "withdraw_dispute_fact")
def _withdraw_dispute_fact(self: Store, dispute_id: int, fact: str, reason: str) -> None:
    columns, label = _WITHDRAWABLE[fact]
    with self.immediate():
        row = _get_dispute(self, dispute_id)
        if not row:
            raise ValueError("dispute not found — nothing changed")
        reason = _reason(reason)
        if not row[columns[0]] and not (fact == "cost" and row["cost_currency"]):
            raise ValueError(
                f"dispute {row['reference']} has no {label}; there is nothing to withdraw — nothing changed"
            )
        if fact == "referral" and row["decision_date"]:
            raise ValueError(
                f"dispute {row['reference']} has an Adjudicator decision; "
                "withdraw the decision before the referral — nothing changed"
            )
        if fact == "decision" and row["arbitration_date"]:
            raise ValueError(
                f"dispute {row['reference']} has an arbitration referral; "
                "withdraw the arbitration before the decision — nothing changed"
            )
        was = ", ".join(str(row[c]) for c in columns if row[c])
        history = (row["history"] + f"\n{label} withdrawn (was {was}): {reason}").strip()
        assignments = ", ".join(f"{c}=NULL" for c in columns)
        self.conn.execute(
            f"UPDATE disputes SET {assignments}, history=? WHERE id=?",
            (history, dispute_id),
        )
        self.conn.commit()


@archived_guard("dispute", "set_dispute_status")
def _set_dispute_status(self: Store, dispute_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_dispute(self, dispute_id)
        if not row:
            raise ValueError("dispute not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"dispute {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "disputes", ("status", "history"), (status, history), dispute_id)


def dispute_cost(row: dict[str, Any]) -> tuple[Decimal, Decimal] | None:
    """(total, each party half) of the recorded Adjudicator cost."""
    if not row["cost_currency"]:
        return None
    total = Decimal(row["cost_hours"]) * Decimal(row["cost_hourly_rate"]) + Decimal(row["cost_expenses"])
    return total, total / 2


def dispute_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one dispute at the chosen as-of date."""
    if row["status"] != "standing":
        return f"dispute {row['status']} — not counted"
    notified = date.fromisoformat(row["pm_decision_notified_date"])
    if not row["referral_date"]:
        deadline = notified + timedelta(days=REFERRAL_DAYS)
        if as_of is None:
            return (
                f"not referred to the Adjudicator yet — referral deadline "
                f"{deadline.isoformat()} (GCC 24.1); choose an as_of date "
                "to judge lateness"
            )
        if as_of > deadline:
            return (
                f"not referred — {(as_of - deadline).days} days past the "
                f"{REFERRAL_DAYS}-day referral deadline {deadline.isoformat()} "
                f"at {as_of.isoformat()} (GCC 24.1)"
            )
        return (
            f"not referred yet — {(deadline - as_of).days} days left to the "
            f"referral deadline {deadline.isoformat()} at {as_of.isoformat()} (GCC 24.1)"
        )
    referral = date.fromisoformat(row["referral_date"])
    referral_days = (referral - notified).days
    referral_note = (
        f"referred {referral_days} days after notification, late by {referral_days - REFERRAL_DAYS} days (GCC 24.1); "
        if referral_days > REFERRAL_DAYS
        else ""
    )
    if not row["decision_date"]:
        due = referral + timedelta(days=DECISION_DAYS)
        if as_of is None:
            return (
                f"{referral_note}awaiting Adjudicator decision — due "
                f"{due.isoformat()} (GCC 24.2); choose an as_of date to "
                "judge overdue days"
            )
        if as_of > due:
            return (
                f"{referral_note}awaiting Adjudicator decision — "
                f"{(as_of - due).days} days overdue at {as_of.isoformat()} "
                f"(due {due.isoformat()}, GCC 24.2)"
            )
        return (
            f"{referral_note}awaiting Adjudicator decision — "
            f"{(due - as_of).days} days left at {as_of.isoformat()} "
            f"(due {due.isoformat()}, GCC 24.2)"
        )
    decision = date.fromisoformat(row["decision_date"])
    decision_days = (decision - referral).days
    decision_note = (
        f"decision {decision_days} days after referral, late by {decision_days - DECISION_DAYS} days (GCC 24.2); "
        if decision_days > DECISION_DAYS
        else ""
    )
    if row["arbitration_date"]:
        arbitration = date.fromisoformat(row["arbitration_date"])
        arbitration_days = (arbitration - decision).days
        late = f", late by {arbitration_days - ARBITRATION_DAYS} days" if arbitration_days > ARBITRATION_DAYS else ""
        return (
            f"{referral_note}{decision_note}in arbitration — referred by "
            f"{row['arbitration_party']} {arbitration_days} days after the "
            f"decision{late} (GCC 24.3)"
        )
    deadline = decision + timedelta(days=ARBITRATION_DAYS)
    if as_of is None:
        return (
            f"{referral_note}{decision_note}Adjudicator decision recorded — "
            f"either party may refer it to arbitration by "
            f"{deadline.isoformat()} (GCC 24.3); choose an as_of date to "
            "judge finality"
        )
    if as_of > deadline:
        return (
            f"{referral_note}{decision_note}final and binding — no "
            f"arbitration referral within {ARBITRATION_DAYS} days of the "
            f"decision (deadline {deadline.isoformat()}) at "
            f"{as_of.isoformat()} (GCC 24.3)"
        )
    return (
        f"{referral_note}{decision_note}decision recorded — "
        f"{(deadline - as_of).days} days left to refer to arbitration "
        f"(deadline {deadline.isoformat()}) at {as_of.isoformat()} (GCC 24.3)"
    )


def _dispute_totals(self: Store, contract_id: int) -> dict[str, int]:
    totals = {
        "standing": 0,
        "not_referred": 0,
        "awaiting_decision": 0,
        "decided": 0,
        "in_arbitration": 0,
        "late_referral": 0,
        "late_decision": 0,
    }
    for row in _list_disputes(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        notified = date.fromisoformat(row["pm_decision_notified_date"])
        if not row["referral_date"]:
            totals["not_referred"] += 1
            continue
        referral = date.fromisoformat(row["referral_date"])
        if (referral - notified).days > REFERRAL_DAYS:
            totals["late_referral"] += 1
        if not row["decision_date"]:
            totals["awaiting_decision"] += 1
            continue
        totals["decided"] += 1
        if (date.fromisoformat(row["decision_date"]) - referral).days > DECISION_DAYS:
            totals["late_decision"] += 1
        if row["arbitration_date"]:
            totals["in_arbitration"] += 1
    return totals


def _dispute_cost_totals(self: Store, contract_id: int) -> dict[str, dict[str, Decimal]]:
    totals: dict[str, dict[str, Decimal]] = {}
    for row in _list_disputes(self, contract_id):
        if row["status"] != "standing":
            continue
        cost = dispute_cost(row)
        if cost is None:
            continue
        total, _half = cost
        bucket = totals.setdefault(row["cost_currency"], {"total": Decimal(0), "each_half": Decimal(0)})
        bucket["total"] += total
        bucket["each_half"] = bucket["total"] / 2
    return totals

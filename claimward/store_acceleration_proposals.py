"""Acceleration proposals register (SPD GCC 32.1-32.2).

When the Employer wants the Contractor to finish before the
Intended Completion Date, the Project Manager shall obtain
priced proposals for achieving the necessary acceleration from
the Contractor; if the Employer accepts these proposals, the
Intended Completion Date shall be adjusted accordingly and
confirmed by both the Employer and the Contractor (GCC 32.1).
Accepted priced proposals are incorporated in the Contract
Price and treated as a Variation (GCC 32.2).

Each entry is one priced proposal: reference and scope as
typed, proposal date, priced amount Decimal money with a named
currency (nothing invented), and the proposed earlier finish
date as typed, not before the proposal date.  Decision state
is chosen explicitly, never defaulted: accepted carries the
acceptance date (not before the proposal date), its reference
and the Variation reference it is treated as, and is named
incorporated in the Contract Price against GCC 32.2;
not_accepted carries the decision date and reference and no
Variation reference; not_yet carries none of those and is
named awaiting the Employer's acceptance against GCC 32.1 --
the clause states no period for deciding and none is
invented.  Correction of the decision state and cancel/restore
need a written reason and history is preserved.  Money is
Decimal end to end, stored as TEXT, and totals are per
currency, never mixed.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, money_field, reason_text, required_field
from .store_identity import name_too_long
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


_money = money_field


ENTRY_FIELDS = (
    "reference",
    "scope",
    "proposal_date",
    "priced_amount",
    "currency",
    "target_date",
    "decision_state",
    "decision_date",
    "decision_reference",
    "variation_reference",
)


def _decision(fields: dict[str, Any], proposal_date: str) -> tuple[str, str, str, str]:
    state = str(fields.get("decision_state") or "").strip()
    if state not in ("accepted", "not_accepted", "not_yet"):
        raise ValueError(
            f"decision_state must be chosen explicitly as accepted, "
            f"not_accepted or not_yet (got {state!r}); acceptance is "
            "never assumed — refused, nothing stored"
        )
    decision_date = _date(fields, "decision_date", required=False)
    reference = str(fields.get("decision_reference") or "").strip()
    variation = str(fields.get("variation_reference") or "").strip()
    if state == "not_yet":
        if decision_date or reference or variation:
            raise ValueError(
                "not_yet carries no decision_date, decision_reference or "
                "variation_reference; name the decision or clear them "
                "all — refused, nothing stored"
            )
        return state, "", "", ""
    if not decision_date:
        raise ValueError(f"{state} requires decision_date — refused, nothing stored")
    if decision_date < proposal_date:
        raise ValueError(
            f"decision_date {decision_date} is before proposal_date {proposal_date} — refused, nothing stored"
        )
    if not reference:
        raise ValueError(f"{state} requires decision_reference — refused, nothing stored")
    too_long = name_too_long("decision_reference", reference)
    if too_long:
        raise ValueError(too_long)
    if state == "not_accepted":
        if variation:
            raise ValueError(
                "not_accepted carries no variation_reference; only an "
                "accepted proposal is treated as a Variation (GCC 32.2) "
                "— refused, nothing stored"
            )
        return state, decision_date, reference, ""
    if not variation:
        raise ValueError(
            "accepted requires variation_reference: an accepted priced "
            "proposal is incorporated in the Contract Price and treated "
            "as a Variation (GCC 32.2) — refused, nothing stored"
        )
    too_long = name_too_long("variation_reference", variation)
    if too_long:
        raise ValueError(too_long)
    return state, decision_date, reference, variation


def acceleration_proposals_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    priced = Decimal(row["priced_amount"])
    currency = row["currency"]
    if row["decision_state"] == "accepted":
        standing = (
            f"accepted {row['decision_date']} ({row['decision_reference']}): "
            f"{currency} {format(priced, 'f')} incorporated in the Contract "
            f"Price and treated as Variation {row['variation_reference']} "
            "against GCC 32.2"
        )
    elif row["decision_state"] == "not_accepted":
        standing = (
            f"not accepted {row['decision_date']} ({row['decision_reference']}); "
            f"the priced {currency} {format(priced, 'f')} is not incorporated "
            "in the Contract Price"
        )
    else:
        standing = (
            f"not yet decided since proposal {row['proposal_date']}, awaiting "
            "the Employer's acceptance against GCC 32.1 — the clause states "
            "no period and none is invented"
        )
    return f"{row['reference']} {row['scope']}: {standing}"


def _list_acceleration_proposals(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "acceleration_proposals", contract_id, "proposal_date, reference")


def _get_acceleration_proposals(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "acceleration_proposals", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_acceleration_proposals(self, entry_id), "acceleration proposal")


@archived_guard("contract", "create_acceleration_proposals")
def _create_acceleration_proposals(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        scope = _required(fields, "scope")
        proposal_date = _date(fields, "proposal_date", required=True)
        priced = _money(fields, "priced_amount")
        if priced <= 0:
            raise ValueError(f"priced_amount {format(priced, 'f')} is not positive — refused, nothing stored")
        currency = _required(fields, "currency")
        target_date = _date(fields, "target_date", required=True)
        if target_date < proposal_date:
            raise ValueError(
                f"target_date {target_date} is before proposal_date {proposal_date} — refused, nothing stored"
            )
        decision_state, decision_date, decision_reference, variation_reference = _decision(fields, proposal_date)
        refuse_duplicate_reference(_list_acceleration_proposals(self, contract_id), reference)
        history = (
            f"{scope} priced {currency} {format(priced, 'f')} {proposal_date} "
            f"target {target_date}; decision {decision_state}"
        )
        return insert_entry(
            self.conn,
            "acceleration_proposals",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                scope,
                proposal_date,
                format(priced, "f"),
                currency,
                target_date,
                decision_state,
                decision_date,
                decision_reference,
                variation_reference,
                history,
            ),
        )


@archived_guard("acceleration_proposals", "correct_acceleration_proposals")
def _correct_acceleration_proposals(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        decision_state, decision_date, decision_reference, variation_reference = _decision(fields, row["proposal_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected decision (was {row['decision_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "acceleration_proposals",
            ("decision_state", "decision_date", "decision_reference", "variation_reference", "history"),
            (decision_state, decision_date, decision_reference, variation_reference, history),
            entry_id,
        )


@archived_guard("acceleration_proposals", "set_acceleration_proposals_status")
def _set_acceleration_proposals_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "acceleration_proposals",
            _get_acceleration_proposals(self, entry_id),
            status,
            reason,
            "acceleration proposal",
        )


def _acceleration_proposals_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_acceleration_proposals(self, contract_id) if r["status"] == "standing"]
    proposed_by: dict[str, Decimal] = {}
    incorporated_by: dict[str, Decimal] = {}
    for row in rows:
        proposed_by[row["currency"]] = proposed_by.get(row["currency"], Decimal(0)) + Decimal(row["priced_amount"])
        if row["decision_state"] == "accepted":
            incorporated_by[row["currency"]] = incorporated_by.get(row["currency"], Decimal(0)) + Decimal(
                row["priced_amount"]
            )
    return {
        "standing": len(rows),
        "accepted": sum(1 for r in rows if r["decision_state"] == "accepted"),
        "not_accepted": sum(1 for r in rows if r["decision_state"] == "not_accepted"),
        "not_yet": sum(1 for r in rows if r["decision_state"] == "not_yet"),
        "proposed_by_currency": proposed_by,
        "incorporated_by_currency": incorporated_by,
    }

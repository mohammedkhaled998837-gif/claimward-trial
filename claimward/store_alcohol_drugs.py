"""Alcoholic liquor or drugs register (SPD GCC 9.4.11).

The Contractor shall not, otherwise than in accordance with
the laws of the Country, import, sell, give, barter or
otherwise dispose of any alcoholic liquor or drugs, or permit
or allow importation, sale, gift, barter or disposal thereto
by Contractor's Personnel (GCC 9.4.11).

Each entry is one prohibition control: the substance, the act
guarded against and the actor group are chosen explicitly
with no default, the place, the control measure and the
laws-of-the-Country reference are recorded as typed (no law
is invented), and the effective date is required.  Review
state is explicit: reviewed needs its date and outcome, not
yet reviewed is named and no review interval is invented for
the standing prohibition.  Incident state is explicit: an
occurred incident needs its date, description and action
taken and is named against GCC 9.4.11; no incident carrying
incident fields is refused.  Correction of the review state
and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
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

SUBSTANCE_TYPES = {
    "alcoholic_liquor": "Alcoholic liquor",
    "drugs": "Drugs",
}

ACTS = {
    "import": "Import",
    "sell": "Sell",
    "give": "Give",
    "barter": "Barter",
    "dispose": "Otherwise dispose of",
    "permit_personnel": "Permit or allow by Personnel",
}

ACTOR_GROUPS = {
    "contractor": "Contractor",
    "personnel": "Contractor's Personnel",
}

REVIEW_STATES = {
    "reviewed": "Reviewed",
    "not_yet": "Not yet reviewed",
}

INCIDENT_STATES = {
    "none": "No incident",
    "occurred": "Incident occurred",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "substance_type",
    "act",
    "actor_group",
    "place",
    "control_measure",
    "law_reference",
    "effective_date",
    "review_state",
    "review_date",
    "review_outcome",
    "incident_state",
    "incident_date",
    "incident_description",
    "incident_action",
)


def _review(fields: dict[str, Any], effective: str) -> tuple[str, str, str]:
    state = _choice(fields, "review_state", REVIEW_STATES)
    review_date = _optional(fields, "review_date")
    outcome = _optional(fields, "review_outcome")
    if state == "reviewed":
        if not review_date or not outcome:
            raise ValueError("reviewed control needs review_date and review_outcome — refused, nothing stored")
        review_date = parse_date(review_date, "review_date")
        if date.fromisoformat(review_date) < date.fromisoformat(effective):
            raise ValueError(
                f"review_date {review_date} is before effective_date {effective} — refused, nothing stored"
            )
    elif review_date or outcome:
        raise ValueError("not_yet reviewed control carries no review_date or review_outcome — refused, nothing stored")
    return state, review_date, outcome


def _incident(fields: dict[str, Any], effective: str) -> tuple[str, str, str, str]:
    state = _choice(fields, "incident_state", INCIDENT_STATES)
    incident_date = _optional(fields, "incident_date")
    description = _optional(fields, "incident_description")
    action = _optional(fields, "incident_action")
    if state == "occurred":
        if not incident_date or not description or not action:
            raise ValueError(
                "occurred incident needs incident_date, "
                "incident_description and incident_action (GCC 9.4.11) "
                "— refused, nothing stored"
            )
        incident_date = parse_date(incident_date, "incident_date")
        if date.fromisoformat(incident_date) < date.fromisoformat(effective):
            raise ValueError(
                f"incident_date {incident_date} is before effective_date {effective} — refused, nothing stored"
            )
    elif incident_date or description or action:
        raise ValueError(
            "no-incident control carries no incident_date, "
            "incident_description or incident_action — refused, "
            "nothing stored"
        )
    return state, incident_date, description, action


def alcohol_drugs_standing(row: dict[str, Any]) -> str:
    """Named standing of one control; incident named against the clause."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    review = f"reviewed {row['review_date']}" if row["review_state"] == "reviewed" else "not yet reviewed"
    incident = (
        f"incident occurred {row['incident_date']} — against GCC 9.4.11"
        if row["incident_state"] == "occurred"
        else "no incident"
    )
    return (
        f"{row['reference']} {row['substance_type']} {row['act']} "
        f"({row['actor_group']}) at {row['place']}: {review}, "
        f"{incident} (GCC 9.4.11)"
    )


def _list_alcohol_drugs(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "alcohol_drugs", contract_id, "effective_date, reference")


def _get_alcohol_drugs(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "alcohol_drugs", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_alcohol_drugs(self, entry_id), "alcohol/drugs")


@archived_guard("contract", "create_alcohol_drugs")
def _create_alcohol_drugs(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        substance = _choice(fields, "substance_type", SUBSTANCE_TYPES)
        act = _choice(fields, "act", ACTS)
        actor = _choice(fields, "actor_group", ACTOR_GROUPS)
        place = _required(fields, "place")
        measure = _required(fields, "control_measure")
        law_reference = _required(fields, "law_reference")
        effective = _date(fields, "effective_date")
        review_state, review_date, outcome = _review(fields, effective)
        incident_state, incident_date, description, action = _incident(fields, effective)
        refuse_duplicate_reference(_list_alcohol_drugs(self, contract_id), reference)
        history = (
            f"{substance} {act} ({actor}) at {place} from {effective}; "
            f"measure: {measure}; law: {law_reference}; "
            f"review {review_state}"
            + (f" {review_date}: {outcome}" if review_state == "reviewed" else "")
            + f"; incident {incident_state}"
            + (f" {incident_date}: {description}; action: {action}" if incident_state == "occurred" else "")
        )
        return insert_entry(
            self.conn,
            "alcohol_drugs",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                substance,
                act,
                actor,
                place,
                measure,
                law_reference,
                effective,
                review_state,
                review_date,
                outcome,
                incident_state,
                incident_date,
                description,
                action,
                history,
            ),
        )


@archived_guard("alcohol_drugs", "correct_alcohol_drugs")
def _correct_alcohol_drugs(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        review_state, review_date, outcome = _review(fields, row["effective_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected review state (was {row['review_state']}, "
            + f"now {review_state}"
            + (f" {review_date}: {outcome}" if review_state == "reviewed" else "")
            + f"): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "alcohol_drugs",
            ("review_state", "review_date", "review_outcome", "history"),
            (review_state, review_date, outcome, history),
            entry_id,
        )


@archived_guard("alcohol_drugs", "set_alcohol_drugs_status")
def _set_alcohol_drugs_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "alcohol_drugs", _get_alcohol_drugs(self, entry_id), status, reason, "alcohol/drugs"
        )


def _alcohol_drugs_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_alcohol_drugs(self, contract_id) if r["status"] == "standing"]
    totals: dict[str, Any] = {
        "standing": len(rows),
        "reviewed": sum(1 for r in rows if r["review_state"] == "reviewed"),
        "not_yet_reviewed": sum(1 for r in rows if r["review_state"] == "not_yet"),
        "no_incident": sum(1 for r in rows if r["incident_state"] == "none"),
        "incident_occurred": sum(1 for r in rows if r["incident_state"] == "occurred"),
    }
    for substance in SUBSTANCE_TYPES:
        totals[substance] = sum(1 for r in rows if r["substance_type"] == substance)
    return totals

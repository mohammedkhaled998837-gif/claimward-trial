"""Arms and ammunition register (SPD GCC 9.4.12).

The Contractor shall not give, barter, or otherwise dispose
of, to any person, any arms or ammunition of any kind, or
allow Contractor's Personnel to do so (GCC 9.4.12).

Each entry is one prohibition control: the item kind (arms /
ammunition) and the act (give / barter / dispose / allow
Contractor's Personnel) chosen explicitly from the clause's
words, never defaulted, the actor group, the place, the
control measure as typed, and the date the control took
effect.  Review state is chosen explicitly: reviewed carries
a date and outcome, not yet reviewed carries neither -- the
clause states no review interval and none is invented.
Incident state is chosen explicitly: none recorded, or
occurred with its date, description and the action taken, so
a control that was breached is named against GCC 9.4.12
rather than hidden.  Review and incident dates cannot
precede the effective date.  Correction of the review state
and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, incident_state_field, reason_text, required_field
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

ITEM_KINDS = {
    "arms": "arms",
    "ammunition": "ammunition",
}

ACTS = {
    "give": "give to any person",
    "barter": "barter",
    "dispose": "otherwise dispose of",
    "allow_personnel": "allow Contractor's Personnel to do so",
}


_required = required_field


_reason = reason_text
_incident = incident_state_field


_date = partial(date_field, parser="iso")


_choice = partial(choice_field, style="dict_never_guessed")


ENTRY_FIELDS = (
    "reference",
    "item_kind",
    "act",
    "actor_group",
    "place",
    "control_measure",
    "effective_date",
    "review_state",
    "review_date",
    "review_outcome",
    "incident_state",
    "incident_date",
    "incident_description",
    "incident_action",
)


def _review(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str]:
    state = str(fields.get("review_state") or "").strip()
    if state not in ("reviewed", "not_yet"):
        raise ValueError(
            f"review_state must be chosen explicitly as reviewed or "
            f"not_yet (got {state!r}); review is never assumed — "
            "refused, nothing stored"
        )
    review_date = _date(fields, "review_date", required=False)
    outcome = str(fields.get("review_outcome") or "").strip()
    if state == "reviewed" and (not review_date or not outcome):
        raise ValueError("reviewed requires review_date and review_outcome together — refused, nothing stored")
    if state == "not_yet" and (review_date or outcome):
        raise ValueError(
            "not yet reviewed carries no review_date or review_outcome; "
            "name it reviewed or clear both — refused, nothing stored"
        )
    if review_date and review_date < effective_date:
        raise ValueError(
            f"review_date {review_date} is before effective_date "
            f"{effective_date}; a control cannot be reviewed before it "
            "took effect — refused, nothing stored"
        )
    too_long = name_too_long("review_outcome", outcome) if outcome else None
    if too_long:
        raise ValueError(too_long)
    return state, review_date, outcome


def arms_ammunition_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = []
    if row["review_state"] == "reviewed":
        parts.append(f"reviewed {row['review_date']}: {row['review_outcome']}")
    else:
        parts.append(
            f"not yet reviewed since {row['effective_date']} — GCC 9.4.12 "
            "states no review interval and none is invented"
        )
    if row["incident_state"] == "occurred":
        parts.append(
            f"incident occurred {row['incident_date']} against GCC 9.4.12: "
            f"{row['incident_description']}; action taken: {row['incident_action']}"
        )
    else:
        parts.append("no incident recorded")
    return f"{row['reference']} {row['item_kind']} / {row['act']} ({row['actor_group']}, {row['place']}): " + "; ".join(
        parts
    )


def _list_arms_ammunition(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "arms_ammunition", contract_id, "effective_date, reference")


def _get_arms_ammunition(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "arms_ammunition", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_arms_ammunition(self, entry_id), "arms and ammunition")


@archived_guard("contract", "create_arms_ammunition")
def _create_arms_ammunition(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        item_kind = _choice(fields, "item_kind", ITEM_KINDS)
        act = _choice(fields, "act", ACTS)
        actor_group = _required(fields, "actor_group")
        place = _required(fields, "place")
        control_measure = _required(fields, "control_measure")
        effective_date = _date(fields, "effective_date", required=True)
        review_state, review_date, review_outcome = _review(fields, effective_date)
        incident_state, incident_date, incident_description, incident_action = _incident(fields, effective_date)
        refuse_duplicate_reference(_list_arms_ammunition(self, contract_id), reference)
        history = (
            f"{item_kind} / {act} control for {actor_group} at {place} "
            f"from {effective_date}: {control_measure}; review "
            f"{review_state}; incident {incident_state}"
        )
        return insert_entry(
            self.conn,
            "arms_ammunition",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                item_kind,
                act,
                actor_group,
                place,
                control_measure,
                effective_date,
                review_state,
                review_date,
                review_outcome,
                incident_state,
                incident_date,
                incident_description,
                incident_action,
                history,
            ),
        )


@archived_guard("arms_ammunition", "correct_arms_ammunition")
def _correct_arms_ammunition(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        review_state, review_date, review_outcome = _review(fields, row["effective_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected review (was {row['review_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "arms_ammunition",
            ("review_state", "review_date", "review_outcome", "history"),
            (review_state, review_date, review_outcome, history),
            entry_id,
        )


@archived_guard("arms_ammunition", "set_arms_ammunition_status")
def _set_arms_ammunition_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "arms_ammunition", _get_arms_ammunition(self, entry_id), status, reason, "arms and ammunition"
        )


def _arms_ammunition_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_arms_ammunition(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "arms": sum(1 for r in rows if r["item_kind"] == "arms"),
        "ammunition": sum(1 for r in rows if r["item_kind"] == "ammunition"),
        "reviewed": sum(1 for r in rows if r["review_state"] == "reviewed"),
        "not_yet": sum(1 for r in rows if r["review_state"] == "not_yet"),
        "none": sum(1 for r in rows if r["incident_state"] == "none"),
        "occurred": sum(1 for r in rows if r["incident_state"] == "occurred"),
    }

"""Regulator interactions register (SPD Appendix B(c)).

Progress reports include interactions with regulators:
identify agency, dates, subjects, outcomes (report the
negative if none) (Appendix B(c)).

Each entry is one reporting-period record: the reference and
reporting period are recorded as typed; nothing is invented.
Interaction state is chosen explicitly, never defaulted:
interaction carries the agency, the interaction date and the
subject, with outcome state chosen explicitly too -- recorded
carries the outcome as typed, not yet carries none and is
named awaiting the outcome, and Appendix B states no period
for it so none is invented; negative carries no agency, date,
subject or outcome fields and is named the negative reported
for the period, as Appendix B(c) requires.  Correction of the
outcome state and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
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

_INTERACTION_STATES = ("interaction", "negative")
_OUTCOME_STATES = ("recorded", "not_yet")


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "interaction_state",
    "agency",
    "interaction_date",
    "subject",
    "outcome_state",
    "outcome",
)


def _outcome(fields: dict[str, Any]) -> tuple[str, str]:
    state = str(fields.get("outcome_state") or "").strip()
    if state not in _OUTCOME_STATES:
        raise ValueError(
            f"outcome_state must be chosen explicitly as recorded "
            f"or not_yet (got {state!r}); an outcome is never "
            "assumed — refused, nothing stored"
        )
    outcome = str(fields.get("outcome") or "").strip()
    if state == "not_yet":
        if outcome:
            raise ValueError(
                "not yet recorded carries no outcome; name it recorded or clear the outcome — refused, nothing stored"
            )
        return state, ""
    if not outcome:
        raise ValueError("recorded requires outcome — refused, nothing stored")
    too_long = name_too_long("outcome", outcome)
    if too_long:
        raise ValueError(too_long)
    return state, outcome


def _interaction(fields: dict[str, Any]) -> tuple[str, str, str, str, str, str]:
    state = str(fields.get("interaction_state") or "").strip()
    if state not in _INTERACTION_STATES:
        raise ValueError(
            f"interaction_state must be chosen explicitly as "
            f"interaction or negative (got {state!r}); the "
            "negative is reported, never assumed — refused, "
            "nothing stored"
        )
    if state == "negative":
        carried = [
            name
            for name in ("agency", "interaction_date", "subject", "outcome_state", "outcome")
            if str(fields.get(name) or "").strip()
        ]
        if carried:
            raise ValueError(
                f"negative carries no {', '.join(carried)}; name "
                "it interaction or clear those fields — refused, "
                "nothing stored"
            )
        return state, "", "", "", "", ""
    agency = _required(fields, "agency")
    interaction_date = _date(fields, "interaction_date")
    subject = _required(fields, "subject")
    outcome_state, outcome = _outcome(fields)
    return state, agency, interaction_date, subject, outcome_state, outcome


def regulator_interaction_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} period {row['reporting_period']}"
    if row["interaction_state"] == "negative":
        return f"{head} — no interactions with regulators: the negative reported for the period (Appendix B(c))"
    head = f"{head}: {row['agency']} {row['interaction_date']} — {row['subject']}"
    if row["outcome_state"] == "recorded":
        return f"{head} — outcome: {row['outcome']} (Appendix B(c))"
    return f"{head} — awaiting the outcome (Appendix B(c))"


def _list_regulator_interactions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "regulator_interactions", contract_id, "reference")


def _get_regulator_interaction(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "regulator_interactions", entry_id)


@archived_guard("contract", "create_regulator_interaction")
def _create_regulator_interaction(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        state, agency, interaction_date, subject, outcome_state, outcome = _interaction(fields)
        refuse_duplicate_reference(_list_regulator_interactions(self, contract_id), reference)
        history = (
            f"period {reporting_period}; interaction {state}; "
            f"agency {agency}; date {interaction_date}; "
            f"subject {subject}; outcome {outcome_state}"
        )
        return insert_entry(
            self.conn,
            "regulator_interactions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                state,
                agency,
                interaction_date,
                subject,
                outcome_state,
                outcome,
                history,
            ),
        )


@archived_guard("regulator_interaction", "correct_regulator_interaction")
def _correct_regulator_interaction(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_regulator_interaction(self, entry_id), "regulator interaction")
        if row["interaction_state"] != "interaction":
            raise ValueError(
                f"entry {row['reference']} reports the negative; it carries no outcome to correct — nothing changed"
            )
        outcome_state, outcome = _outcome(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected outcome (was {row['outcome_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "regulator_interactions",
            ("outcome_state", "outcome", "history"),
            (outcome_state, outcome, history),
            entry_id,
        )


@archived_guard("regulator_interaction", "set_regulator_interaction_status")
def _set_regulator_interaction_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "regulator_interactions",
            _get_regulator_interaction(self, entry_id),
            status,
            reason,
            "regulator interaction",
        )


def _regulator_interaction_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_regulator_interactions(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "interactions": sum(1 for r in rows if r["interaction_state"] == "interaction"),
        "negative": sum(1 for r in rows if r["interaction_state"] == "negative"),
        "outcome_recorded": sum(1 for r in rows if r["outcome_state"] == "recorded"),
        "awaiting_outcome": sum(1 for r in rows if r["outcome_state"] == "not_yet"),
    }

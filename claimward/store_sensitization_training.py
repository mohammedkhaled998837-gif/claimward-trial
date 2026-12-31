"""Sensitization training register (Appendix B(i)(iii)).

Progress reports give, for training, the number and dates
of communicable diseases (including STDs) sensitization
and/or training and the number of workers receiving
training in the reporting period and in the past, and the
same questions for gender sensitization and flag person
training (Appendix B(i)(iii)).

Each entry is one topic in one reporting period: the
reference and reporting period are recorded as typed and
the topic is chosen explicitly, never defaulted, from the
three questions the source asks.  Events and workers
receiving training in the reporting period and in the past
are whole counts as typed (zero allowed; negative or
non-whole refused named).  Training state is chosen
explicitly, never defaulted: held carries at least one
event and the event dates as typed, each a valid date;
not_yet carries zero events, no dates and zero workers in
the reporting period (the past count is still recorded as
typed) and is named sensitization/training not yet held
against Appendix B(i)(iii), and no period is invented.
Workers in the past is a cumulative count, shown per entry
and never summed across entries.  Correction of the counts
and training fields and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, whole_field
from .store_identity import reason_too_long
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

_TOPICS = ("communicable_diseases", "gender", "flag_person")
_TOPIC_LABELS = {
    "communicable_diseases": "communicable diseases (including STDs) sensitization/training",
    "gender": "gender sensitization",
    "flag_person": "flag person training",
}
_STATES = ("held", "not_yet")


_required = required_field


_reason = reason_text


_whole = partial(whole_field, style="count")


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "topic",
    "events",
    "event_dates",
    "workers_in_period",
    "workers_in_past",
    "training_state",
)


def _topic(fields: dict[str, Any]) -> str:
    topic = str(fields.get("topic") or "").strip()
    if topic not in _TOPICS:
        raise ValueError(
            f"topic must be chosen explicitly as communicable_diseases, "
            f"gender or flag_person (got {topic!r}); the Appendix "
            "B(i)(iii) question is never assumed — refused, nothing stored"
        )
    return topic


def _training(fields: dict[str, Any]) -> tuple[int, str, int, int, str]:
    events = _whole(fields, "events")
    workers_in_period = _whole(fields, "workers_in_period")
    workers_in_past = _whole(fields, "workers_in_past")
    state = str(fields.get("training_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"training_state must be chosen explicitly as held "
            f"or not_yet (got {state!r}); the training standing is "
            "never assumed — refused, nothing stored"
        )
    dates = str(fields.get("event_dates") or "").strip()
    if state == "not_yet":
        if events or dates or workers_in_period:
            raise ValueError(
                "not_yet carries zero events, no event dates and zero "
                "workers receiving training in the reporting period; "
                "clear them or name held — refused, nothing stored"
            )
        return events, "", workers_in_period, workers_in_past, state
    if events < 1:
        raise ValueError(
            "held requires at least one sensitization/training event (Appendix B(i)(iii)) — refused, nothing stored"
        )
    if not dates:
        raise ValueError(
            "held requires the dates of the sensitization/training "
            "events (Appendix B(i)(iii)) — refused, nothing stored"
        )
    too_long = reason_too_long("event_dates", dates)
    if too_long:
        raise ValueError(too_long)
    for part in dates.split(","):
        part = part.strip()
        try:
            date.fromisoformat(part)
        except ValueError:
            raise ValueError(f"event_dates {part!r} is not a valid date — refused, nothing stored") from None
    return events, dates, workers_in_period, workers_in_past, state


def sensitization_training_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    label = _TOPIC_LABELS.get(str(row["topic"]), str(row["topic"]))
    head = f"{row['reference']} {row['reporting_period']} {label}"
    if row["training_state"] == "not_yet":
        return (
            f"{head} — sensitization/training not yet held in the "
            f"reporting period, {row['workers_in_past']} workers "
            "received training in the past (Appendix B(i)(iii))"
        )
    return (
        f"{head} — {row['events']} events on {row['event_dates']}, "
        f"{row['workers_in_period']} workers received training in "
        f"the reporting period, {row['workers_in_past']} in the "
        "past (Appendix B(i)(iii))"
    )


def _list_sensitization_training(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "sensitization_training", contract_id, "reference")


def _get_sensitization_training(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "sensitization_training", entry_id)


@archived_guard("contract", "create_sensitization_training")
def _create_sensitization_training(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        topic = _topic(fields)
        events, dates, workers_in_period, workers_in_past, state = _training(fields)
        refuse_duplicate_reference(_list_sensitization_training(self, contract_id), reference)
        history = (
            f"period {reporting_period}; topic {topic}; events {events}; "
            f"dates {dates}; workers in period {workers_in_period}; "
            f"workers in past {workers_in_past}; state {state}"
        )
        return insert_entry(
            self.conn,
            "sensitization_training",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                topic,
                events,
                dates,
                workers_in_period,
                workers_in_past,
                state,
                history,
            ),
        )


@archived_guard("sensitization_training", "correct_sensitization_training")
def _correct_sensitization_training(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_sensitization_training(self, entry_id), "sensitization training")
        events, dates, workers_in_period, workers_in_past, state = _training(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected counts/state (was events {row['events']} "
            f"workers in period {row['workers_in_period']} workers in past "
            f"{row['workers_in_past']} state {row['training_state']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "sensitization_training",
            ("events", "event_dates", "workers_in_period", "workers_in_past", "training_state", "history"),
            (events, dates, workers_in_period, workers_in_past, state, history),
            entry_id,
        )


@archived_guard("sensitization_training", "set_sensitization_training_status")
def _set_sensitization_training_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "sensitization_training",
            _get_sensitization_training(self, entry_id),
            status,
            reason,
            "sensitization training",
        )


def _sensitization_training_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_sensitization_training(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "held": sum(1 for r in rows if r["training_state"] == "held"),
        "not_yet": sum(1 for r in rows if r["training_state"] == "not_yet"),
        "events": sum(int(r["events"]) for r in rows),
        "workers_in_period": sum(int(r["workers_in_period"]) for r in rows),
    }

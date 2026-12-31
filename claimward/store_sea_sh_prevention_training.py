"""SEA/SH prevention training register (SPD Appendix B(i)(iv)).

Progress reports include training: number and date of SEA
and SH prevention sensitization and/or training events,
including number of workers receiving training on Code of
Conduct for Contractor's Personnel (in the reporting
period and in the past), etc. (Appendix B(i)(iv)).

Each entry is one reporting period: the reference and
reporting period are recorded as typed; prevention events
and workers receiving Code of Conduct training in the
reporting period and in the past are typed whole numbers,
zero allowed, negative or non-whole refused named.
Training state is explicit, never defaulted: held carries
events at least 1 and the event dates as typed, each a
valid date; not_yet carries events 0, no dates and workers
in period 0 (the past count is still recorded as typed)
and is named SEA/SH prevention training not yet held
against Appendix B(i)(iv), the metric states no period and
none is invented.  Workers in the past is a cumulative
count, shown per record and never summed across records.
Correction of the counts and state and cancel/restore need
a written reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, whole_field
from .store_identity import reason_too_long
from .store_register import (
    get_entry,
    insert_metric_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_STATES = ("held", "not_yet")


_required = required_field


_reason = reason_text


_count = whole_field


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    state = str(fields.get("training_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"training_state must be chosen explicitly as held or "
            f"not_yet (got {state!r}); the SEA/SH prevention "
            "training standing is never assumed — refused, nothing stored"
        )
    events = _count(fields, "prevention_events")
    dates = str(fields.get("event_dates") or "").strip()
    workers_period = _count(fields, "workers_in_period")
    workers_past = _count(fields, "workers_in_past")
    if state == "held":
        if events < 1:
            raise ValueError(
                "held carries prevention_events at least 1; name it "
                "not_yet if no event was held — refused, nothing stored"
            )
        if not dates:
            raise ValueError("held requires the event dates as typed (Appendix B(i)(iv)) — refused, nothing stored")
        too_long = reason_too_long("event_dates", dates)
        if too_long:
            raise ValueError(too_long)
        for part in dates.split(","):
            value = part.strip()
            try:
                date.fromisoformat(value)
            except ValueError:
                raise ValueError(f"event_dates {value!r} is not a valid date — refused, nothing stored") from None
    else:
        if events != 0:
            raise ValueError(
                "not_yet carries prevention_events 0; name it held with the event dates — refused, nothing stored"
            )
        if dates:
            raise ValueError(
                "not_yet carries no event_dates; name it held, or clear the dates — refused, nothing stored"
            )
        if workers_period != 0:
            raise ValueError(
                "not_yet carries workers_in_period 0; workers trained "
                "in the period mean an event was held — refused, nothing stored"
            )
    return {
        "prevention_events": events,
        "event_dates": dates,
        "workers_in_period": workers_period,
        "workers_in_past": workers_past,
        "training_state": state,
    }


def sea_sh_prevention_training_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']}: "
        f"{row['prevention_events']} SEA/SH prevention events, "
        f"{row['workers_in_period']} workers receiving Code of "
        f"Conduct training in the reporting period, "
        f"{row['workers_in_past']} in the past"
    )
    if row["training_state"] == "held":
        return f"{head} — held on {row['event_dates']} (Appendix B(i)(iv))"
    return f"{head} — SEA/SH prevention training not yet held against Appendix B(i)(iv)"


def _list_sea_sh_prevention_training(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "sea_sh_prevention_training", contract_id, "reference")


def _get_sea_sh_prevention_training(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "sea_sh_prevention_training", entry_id)


_COLUMNS = (
    "prevention_events",
    "event_dates",
    "workers_in_period",
    "workers_in_past",
    "training_state",
)


@archived_guard("contract", "create_sea_sh_prevention_training")
def _create_sea_sh_prevention_training(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_sea_sh_prevention_training(self, contract_id), reference)
        history = (
            f"period {reporting_period}; events {metric['prevention_events']}; "
            f"workers in period {metric['workers_in_period']}, "
            f"in past {metric['workers_in_past']}; "
            f"training {metric['training_state']}"
        )
        return insert_metric_entry(
            self.conn, "sea_sh_prevention_training", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


@archived_guard("sea_sh_prevention_training", "correct_sea_sh_prevention_training")
def _correct_sea_sh_prevention_training(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_sea_sh_prevention_training(self, entry_id), "SEA/SH prevention training")
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected events {row['prevention_events']}->{metric['prevention_events']}, "
            f"workers in period {row['workers_in_period']}->{metric['workers_in_period']}, "
            f"in past {row['workers_in_past']}->{metric['workers_in_past']}, "
            f"training (was {row['training_state']}): {reason}"
        ).strip()
        update_metric_entry(self.conn, "sea_sh_prevention_training", _COLUMNS, metric, history, entry_id)


@archived_guard("sea_sh_prevention_training", "set_sea_sh_prevention_training_status")
def _set_sea_sh_prevention_training_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "sea_sh_prevention_training",
            _get_sea_sh_prevention_training(self, entry_id),
            status,
            reason,
            "SEA/SH prevention training",
        )


def _sea_sh_prevention_training_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_sea_sh_prevention_training(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "held": sum(1 for r in rows if r["training_state"] == "held"),
        "not_yet": sum(1 for r in rows if r["training_state"] == "not_yet"),
        "prevention_events": sum(r["prevention_events"] for r in rows),
        "workers_in_period": sum(r["workers_in_period"] for r in rows),
    }

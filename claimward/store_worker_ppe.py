"""Worker PPE and violations metric register (SPD Appendix B(e)(ii)).

Health and safety supervision metrics: number of workers,
work hours, metric of PPE use (percentage of workers with
full personal protection equipment (PPE), partial, etc.),
worker violations observed (by type of violation, PPE or
otherwise), warnings given, repeat warnings given, follow-up
actions taken (if any) (Appendix B(e)(ii)).

Each entry is one reporting period record: the reference
and reporting period are recorded as typed; number of
workers (whole, at least 1), work hours (whole, zero
allowed), and PPE full and partial percentages as typed
Decimal between 0 and 100 each, full plus partial above
100 refused named, and the neither-full-nor-partial
percentage computed 100 minus full minus partial — nothing
is invented.  Violations state is chosen explicitly, never
defaulted: observed carries the violations by type as
typed; none carries no text and is named no worker
violations observed.  Warnings given and repeat warnings
given are typed whole numbers, repeat above warnings
refused named.  Follow-up state is explicit: taken carries
the follow-up actions text and only stands while warnings
were given; not_yet carries no text, only while warnings
were given, and is named follow-up actions not yet recorded
against Appendix B(e)(ii), the metric states no period and
none is invented; none carries no text and only stands
when no warnings were given, named no follow-up actions to
take (if any).  Correction of the metric fields and states
and cancel/restore need a written reason and history is
preserved.  PPE percentages are not summed across periods.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, whole_field
from .store_identity import reason_too_long
from .store_register import (
    insert_metric_entry,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_VIOLATION_STATES = ("observed", "none")
_FOLLOW_STATES = ("taken", "not_yet", "none")


_required = required_field


_reason = reason_text


_count = whole_field


def _percent(fields: dict[str, Any], name: str) -> Decimal:
    value = str(fields.get(name) or "").strip()
    if not value:
        raise ValueError(f"{name} is required — refused, nothing stored")
    try:
        percent = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"{name} {value!r} is not a percentage — refused, nothing stored") from None
    if not percent.is_finite() or percent < 0 or percent > 100:
        raise ValueError(f"{name} {value!r} is outside 0 to 100 percent (Appendix B(e)(ii)) — refused, nothing stored")
    return percent.normalize()


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    workers = _count(fields, "number_workers")
    if workers < 1:
        raise ValueError(
            f"number_workers {workers} is below 1; a worker PPE "
            "record names at least one worker — refused, nothing stored"
        )
    hours = _count(fields, "work_hours")
    full = _percent(fields, "ppe_full_percent")
    partial = _percent(fields, "ppe_partial_percent")
    if full + partial > 100:
        raise ValueError(
            f"ppe_full_percent {full} plus ppe_partial_percent "
            f"{partial} is above 100 percent (Appendix B(e)(ii)) "
            "— refused, nothing stored"
        )
    violations_state = str(fields.get("violations_state") or "").strip()
    if violations_state not in _VIOLATION_STATES:
        raise ValueError(
            f"violations_state must be chosen explicitly as observed "
            f"or none (got {violations_state!r}); the violations "
            "standing is never assumed — refused, nothing stored"
        )
    violations = str(fields.get("violations_by_type") or "").strip()
    if violations_state == "none":
        if violations:
            raise ValueError(
                "none carries no violations_by_type text; name it observed or clear the text — refused, nothing stored"
            )
    else:
        if not violations:
            raise ValueError("observed requires the violations by type — refused, nothing stored")
        too_long = reason_too_long("violations_by_type", violations)
        if too_long:
            raise ValueError(too_long)
    warnings = _count(fields, "warnings_given")
    repeat = _count(fields, "repeat_warnings")
    if repeat > warnings:
        raise ValueError(
            f"repeat_warnings {repeat} is above warnings_given "
            f"{warnings}; repeat warnings cannot exceed warnings "
            "given (Appendix B(e)(ii)) — refused, nothing stored"
        )
    follow_state = str(fields.get("follow_up_state") or "").strip()
    if follow_state not in _FOLLOW_STATES:
        raise ValueError(
            f"follow_up_state must be chosen explicitly as taken, "
            f"not_yet or none (got {follow_state!r}); the follow-up "
            "standing is never assumed — refused, nothing stored"
        )
    follow = str(fields.get("follow_up_actions") or "").strip()
    if follow_state == "none":
        if warnings:
            raise ValueError(
                f"none cannot stand while {warnings} warnings were "
                "given; name taken or not_yet (Appendix B(e)(ii)) "
                "— refused, nothing stored"
            )
        if follow:
            raise ValueError(
                "none carries no follow_up_actions text; name it taken or clear the text — refused, nothing stored"
            )
    elif not warnings:
        raise ValueError(
            f"{follow_state} cannot stand when no warnings were "
            "given; name none (Appendix B(e)(ii)) — refused, "
            "nothing stored"
        )
    elif follow_state == "not_yet":
        if follow:
            raise ValueError(
                "not_yet carries no follow_up_actions text; name it taken or clear the text — refused, nothing stored"
            )
    else:
        if not follow:
            raise ValueError("taken requires the follow-up actions text — refused, nothing stored")
        too_long = reason_too_long("follow_up_actions", follow)
        if too_long:
            raise ValueError(too_long)
    return {
        "number_workers": workers,
        "work_hours": hours,
        "ppe_full_percent": str(full),
        "ppe_partial_percent": str(partial),
        "violations_state": violations_state,
        "violations_by_type": violations,
        "warnings_given": warnings,
        "repeat_warnings": repeat,
        "follow_up_state": follow_state,
        "follow_up_actions": follow,
    }


def _fmt(percent: Decimal) -> str:
    return format(percent.normalize(), "f")


def worker_ppe_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    full = Decimal(row["ppe_full_percent"])
    partial = Decimal(row["ppe_partial_percent"])
    neither = Decimal(100) - full - partial
    head = (
        f"{row['reference']} {row['reporting_period']}: "
        f"{row['number_workers']} workers, {row['work_hours']} "
        f"work hours, full PPE {_fmt(full)}%, partial PPE "
        f"{_fmt(partial)}%, neither full nor partial PPE "
        f"{_fmt(neither)}%, warnings given {row['warnings_given']}, "
        f"repeat warnings given {row['repeat_warnings']}"
    )
    if row["violations_state"] == "observed":
        head += f" — worker violations observed by type: {row['violations_by_type']}"
    else:
        head += " — no worker violations observed"
    if row["follow_up_state"] == "taken":
        return f"{head} — follow-up actions taken: {row['follow_up_actions']} (Appendix B(e)(ii))"
    if row["follow_up_state"] == "not_yet":
        return f"{head} — follow-up actions not yet recorded against Appendix B(e)(ii)"
    return f"{head} — no follow-up actions to take (if any) (Appendix B(e)(ii))"


def _list_worker_ppe(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM worker_ppe WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_worker_ppe(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM worker_ppe WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_worker_ppe(self, entry_id), "worker PPE")


_COLUMNS = (
    "number_workers",
    "work_hours",
    "ppe_full_percent",
    "ppe_partial_percent",
    "violations_state",
    "violations_by_type",
    "warnings_given",
    "repeat_warnings",
    "follow_up_state",
    "follow_up_actions",
)


def _create_worker_ppe(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_worker_ppe(self, contract_id), reference)
        history = (
            f"period {reporting_period}; workers {metric['number_workers']}; "
            f"hours {metric['work_hours']}; violations "
            f"{metric['violations_state']}; warnings "
            f"{metric['warnings_given']}; follow-up {metric['follow_up_state']}"
        )
        return insert_metric_entry(
            self.conn, "worker_ppe", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


def _correct_worker_ppe(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected warnings {row['warnings_given']}->{metric['warnings_given']}, "
            f"violations (was {row['violations_state']}), "
            f"follow-up (was {row['follow_up_state']}): {reason}"
        ).strip()
        update_metric_entry(self.conn, "worker_ppe", _COLUMNS, metric, history, entry_id)


def _set_worker_ppe_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "worker_ppe", _get_worker_ppe(self, entry_id), status, reason, "worker PPE")


def _worker_ppe_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_worker_ppe(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "workers": sum(r["number_workers"] for r in rows),
        "work_hours": sum(r["work_hours"] for r in rows),
        "observed": sum(1 for r in rows if r["violations_state"] == "observed"),
        "none": sum(1 for r in rows if r["violations_state"] == "none"),
        "warnings": sum(r["warnings_given"] for r in rows),
        "repeat_warnings": sum(r["repeat_warnings"] for r in rows),
        "taken": sum(1 for r in rows if r["follow_up_state"] == "taken"),
        "not_yet": sum(1 for r in rows if r["follow_up_state"] == "not_yet"),
        "follow_none": sum(1 for r in rows if r["follow_up_state"] == "none"),
    }

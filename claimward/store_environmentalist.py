"""Environmentalist supervision register (Appendix B(j)(i)).

Progress reports give, for environmental and social
supervision, the environmentalist: days worked, areas
inspected and numbers of inspections of each (road
section, work camp, accommodations, quarries, borrow
areas, spoil areas, swamps, forest crossings, etc.),
highlights of activities/findings (including violations
of environmental and/or social best practices, actions
taken), and reports to environmental and/or social
specialist/construction/site management
(Appendix B(j)(i)).

Each entry is one reporting period: the reference,
reporting period and environmentalist are recorded as
typed and nothing is invented.  Days worked is a whole
count as typed (zero allowed; negative or non-whole
refused named).  Areas inspected with the numbers of
inspections of each, and highlights of
activities/findings, are text as typed; the source
example areas are not a closed list.  Reports state is
chosen explicitly, never defaulted: reported carries
the reports as typed; not_reported carries no reports
text and is named reports not yet recorded against
Appendix B(j)(i), and no period is invented.
Correction of the days, areas, highlights and reports
fields and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field, whole_field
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

_STATES = ("reported", "not_reported")


_required = required_field


_text = text_field


_reason = reason_text


_whole = partial(whole_field, style="count")


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "environmentalist",
    "days_worked",
    "areas_inspected",
    "highlights",
    "reports_state",
    "reports",
)


def _supervision(fields: dict[str, Any]) -> tuple[str, int, str, str, str, str]:
    environmentalist = _required(fields, "environmentalist")
    days = _whole(fields, "days_worked")
    areas = _text(fields, "areas_inspected")
    highlights = _text(fields, "highlights")
    state = str(fields.get("reports_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"reports_state must be chosen explicitly as reported "
            f"or not_reported (got {state!r}); the reports "
            "standing is never assumed — refused, nothing stored"
        )
    reports = str(fields.get("reports") or "").strip()
    if state == "not_reported":
        if reports:
            raise ValueError(
                "not_reported carries no reports text; name it reported or clear the text — refused, nothing stored"
            )
        return environmentalist, days, areas, highlights, state, ""
    if not reports:
        raise ValueError(
            "reported requires the reports to environmental "
            "and/or social specialist/construction/site "
            "management (Appendix B(j)(i)) — refused, nothing stored"
        )
    too_long = reason_too_long("reports", reports)
    if too_long:
        raise ValueError(too_long)
    return environmentalist, days, areas, highlights, state, reports


def environmentalist_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']} {row['environmentalist']}"
    if row["reports_state"] == "not_reported":
        return (
            f"{head} — {row['days_worked']} days worked, areas "
            f"inspected: {row['areas_inspected']}; highlights: "
            f"{row['highlights']}; reports to environmental "
            "and/or social specialist/construction/site "
            "management not yet recorded (Appendix B(j)(i))"
        )
    return (
        f"{head} — {row['days_worked']} days worked, areas "
        f"inspected: {row['areas_inspected']}; highlights: "
        f"{row['highlights']}; reports: {row['reports']} "
        "(Appendix B(j)(i))"
    )


def _list_environmentalist(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "environmentalist", contract_id, "reference")


def _get_environmentalist(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "environmentalist", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_environmentalist(self, entry_id), "environmentalist")


@archived_guard("contract", "create_environmentalist")
def _create_environmentalist(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        environmentalist, days, areas, highlights, state, reports = _supervision(fields)
        refuse_duplicate_reference(_list_environmentalist(self, contract_id), reference)
        history = f"period {reporting_period}; days {days}; reports {state}"
        return insert_entry(
            self.conn,
            "environmentalist",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                environmentalist,
                days,
                areas,
                highlights,
                state,
                reports,
                history,
            ),
        )


@archived_guard("environmentalist", "correct_environmentalist")
def _correct_environmentalist(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        environmentalist, days, areas, highlights, state, reports = _supervision(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected supervision (was days {row['days_worked']} "
            f"reports {row['reports_state']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "environmentalist",
            ("environmentalist", "days_worked", "areas_inspected", "highlights", "reports_state", "reports", "history"),
            (environmentalist, days, areas, highlights, state, reports, history),
            entry_id,
        )


@archived_guard("environmentalist", "set_environmentalist_status")
def _set_environmentalist_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "environmentalist", _get_environmentalist(self, entry_id), status, reason, "environmentalist"
        )


def _environmentalist_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_environmentalist(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "days_worked": sum(int(r["days_worked"]) for r in rows),
        "reported": sum(1 for r in rows if r["reports_state"] == "reported"),
        "not_reported": sum(1 for r in rows if r["reports_state"] == "not_reported"),
    }

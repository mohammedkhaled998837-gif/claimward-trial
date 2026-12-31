"""Community liaison supervision register (Appendix B(j)(iii)).

Progress reports give, for environmental and social
supervision, the community liaison person(s): days
worked (hours community center open), number of people
met, highlights of activities (issues raised, etc.) and
reports to environmental and/or social
specialist/construction/site management
(Appendix B(j)(iii)).

Each entry is one reporting period: the reference,
reporting period and community liaison person(s) are
recorded as typed and nothing is invented.  Days worked,
hours the community center was open and number of people
met are whole counts as typed (zero allowed; negative or
non-whole refused named; no relation between them is
invented, the source states none).  Highlights of
activities are recorded as typed.  Reports state is
chosen explicitly, never defaulted: reported carries the
reports as typed; not_reported carries no reports text
and is named community liaison reports not yet recorded
against Appendix B(j)(iii), and no period is invented.
Correction and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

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

_STATES = ("reported", "not_reported")


_required = required_field


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "liaison_persons",
    "days_worked",
    "center_hours",
    "people_met",
    "highlights",
    "reports_state",
    "reports",
)


def _long_text(fields: dict[str, Any], name: str) -> str:
    value = _required(fields, name)
    too_long = reason_too_long(name, value)
    if too_long:
        raise ValueError(too_long)
    return value


_reason = reason_text


_whole = partial(whole_field, style="count")


def _liaison(fields: dict[str, Any]) -> tuple[str, int, int, int, str, str, str]:
    persons = _required(fields, "liaison_persons")
    days = _whole(fields, "days_worked")
    hours = _whole(fields, "center_hours")
    people = _whole(fields, "people_met")
    highlights = _long_text(fields, "highlights")
    state = str(fields.get("reports_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"reports_state must be chosen explicitly as reported "
            f"or not_reported (got {state!r}); the reports standing is "
            "never assumed — refused, nothing stored"
        )
    reports = str(fields.get("reports") or "").strip()
    if state == "not_reported":
        if reports:
            raise ValueError(
                "not_reported carries no reports text; clear it or name reported — refused, nothing stored"
            )
        return persons, days, hours, people, highlights, state, ""
    if not reports:
        raise ValueError(
            "reported requires the reports to environmental and/or "
            "social specialist/construction/site management "
            "(Appendix B(j)(iii)) — refused, nothing stored"
        )
    too_long = reason_too_long("reports", reports)
    if too_long:
        raise ValueError(too_long)
    return persons, days, hours, people, highlights, state, reports


def community_liaison_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}"
    counts = (
        f"{row['days_worked']} days worked, {row['center_hours']} "
        f"hours community center open, {row['people_met']} people met"
    )
    if row["reports_state"] == "not_reported":
        return f"{head} — {counts}, community liaison reports not yet recorded (Appendix B(j)(iii))"
    return f"{head} — {counts}, reports: {row['reports']} (Appendix B(j)(iii))"


def _list_community_liaison(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "community_liaison", contract_id, "reference")


def _get_community_liaison(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "community_liaison", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_community_liaison(self, entry_id), "community liaison")


@archived_guard("contract", "create_community_liaison")
def _create_community_liaison(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        persons, days, hours, people, highlights, state, reports = _liaison(fields)
        refuse_duplicate_reference(_list_community_liaison(self, contract_id), reference)
        history = (
            f"period {reporting_period}; persons {persons}; days {days}; "
            f"hours {hours}; people {people}; reports {state}"
        )
        return insert_entry(
            self.conn,
            "community_liaison",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                persons,
                days,
                hours,
                people,
                highlights,
                state,
                reports,
                history,
            ),
        )


@archived_guard("community_liaison", "correct_community_liaison")
def _correct_community_liaison(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        persons, days, hours, people, highlights, state, reports = _liaison(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected liaison (was {row['reports_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "community_liaison",
            (
                "liaison_persons",
                "days_worked",
                "center_hours",
                "people_met",
                "highlights",
                "reports_state",
                "reports",
                "history",
            ),
            (persons, days, hours, people, highlights, state, reports, history),
            entry_id,
        )


@archived_guard("community_liaison", "set_community_liaison_status")
def _set_community_liaison_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "community_liaison", _get_community_liaison(self, entry_id), status, reason, "community liaison"
        )


def _community_liaison_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_community_liaison(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "days_worked": sum(int(r["days_worked"]) for r in rows),
        "center_hours": sum(int(r["center_hours"]) for r in rows),
        "people_met": sum(int(r["people_met"]) for r in rows),
        "reported": sum(1 for r in rows if r["reports_state"] == "reported"),
        "not_reported": sum(1 for r in rows if r["reports_state"] == "not_reported"),
    }

"""Toolbox talks register (Appendix B(i)(ii)).

Progress reports include training: number and dates of
toolbox talks, number of workers receiving Occupational
Health and Safety (OHS), environmental and social training
(Appendix B(i)(ii)).

Each entry is one reporting period: the reference and
reporting period are recorded as typed, toolbox talks and
workers receiving OHS, environmental and social training
as typed whole numbers (zero allowed; negative or
non-whole refused named).  Talks state is chosen
explicitly, never defaulted: held carries at least one
talk and the dates of the toolbox talks as typed, each a
valid date; not_yet carries zero talks and no dates and
is named toolbox talks not yet held against Appendix
B(i)(ii), and no period is invented.  Correction of the
counts and state and cancel/restore need a written reason
and history is preserved.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, whole_field
from .store_identity import reason_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_STATES = ("held", "not_yet")


_required = required_field


_reason = reason_text


_count = whole_field


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "talks",
    "workers_trained",
    "talks_state",
    "talk_dates",
)


def _talks(fields: dict[str, Any], talks: int) -> tuple[str, str]:
    state = str(fields.get("talks_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"talks_state must be chosen explicitly as held "
            f"or not_yet (got {state!r}); the toolbox talks "
            "standing is never assumed — refused, nothing stored"
        )
    dates = str(fields.get("talk_dates") or "").strip()
    if state == "not_yet":
        if talks:
            raise ValueError(
                "not_yet carries zero toolbox talks; name it held or clear the count — refused, nothing stored"
            )
        if dates:
            raise ValueError("not_yet carries no talk dates; name it held or clear the dates — refused, nothing stored")
        return state, ""
    if talks < 1:
        raise ValueError(
            "held requires at least one toolbox talk as typed (Appendix B(i)(ii)) — refused, nothing stored"
        )
    if not dates:
        raise ValueError(
            "held requires the dates of the toolbox talks as typed (Appendix B(i)(ii)) — refused, nothing stored"
        )
    for part in dates.replace(";", ",").split(","):
        part = part.strip()
        try:
            date.fromisoformat(part)
        except ValueError:
            raise ValueError(f"talk_dates {part!r} is not a valid date — refused, nothing stored") from None
    too_long = reason_too_long("talk_dates", dates)
    if too_long:
        raise ValueError(too_long)
    return state, dates


def toolbox_talk_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']} toolbox talks {row['talks']} "
        f"workers receiving OHS, environmental and social training "
        f"{row['workers_trained']}"
    )
    if row["talks_state"] == "held":
        return f"{head} — talk dates: {row['talk_dates']} (Appendix B(i)(ii))"
    return f"{head} — toolbox talks not yet held (Appendix B(i)(ii))"


def _list_toolbox_talks(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM toolbox_talks WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_toolbox_talk(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM toolbox_talks WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_toolbox_talk(self, entry_id), "toolbox talks")


def _create_toolbox_talk(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        talks = _count(fields, "talks")
        workers_trained = _count(fields, "workers_trained")
        state, dates = _talks(fields, talks)
        refuse_duplicate_reference(_list_toolbox_talks(self, contract_id), reference)
        history = f"period {reporting_period}; talks {talks}; workers trained {workers_trained}; talks {state}"
        return insert_entry(
            self.conn,
            "toolbox_talks",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                talks,
                workers_trained,
                state,
                dates,
                history,
            ),
        )


def _correct_toolbox_talk(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        talks = _count(fields, "talks")
        workers_trained = _count(fields, "workers_trained")
        state, dates = _talks(fields, talks)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected counts/state (was talks {row['talks']} "
            f"workers trained {row['workers_trained']} talks {row['talks_state']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "toolbox_talks",
            ("talks", "workers_trained", "talks_state", "talk_dates", "history"),
            (talks, workers_trained, state, dates, history),
            entry_id,
        )


def _set_toolbox_talk_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "toolbox_talks", _get_toolbox_talk(self, entry_id), status, reason, "toolbox talks")


def _toolbox_talk_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_toolbox_talks(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "talks": sum(int(r["talks"]) for r in rows),
        "workers_trained": sum(int(r["workers_trained"]) for r in rows),
        "held": sum(1 for r in rows if r["talks_state"] == "held"),
        "not_yet": sum(1 for r in rows if r["talks_state"] == "not_yet"),
    }

"""Worker accommodations metric register (Appendix B(f)).

Progress reports give, for worker accommodations: the
number of expats housed in accommodations and the number
of locals; the date of last inspection and highlights of
inspection including the status of accommodations'
compliance with national and local law and good practice,
including sanitation and space; and actions taken to
recommend or require improved conditions, or to improve
conditions (Appendix B(f)).

Each entry is one accommodation in one reporting period:
the reference, accommodation and reporting period are
recorded as typed, expats housed and locals housed as
typed whole numbers (zero allowed), and the total housed
is computed — nothing is invented.  Inspection state is
chosen explicitly, never defaulted: inspected carries the
date of last inspection and the inspection highlights as
typed; not_inspected carries no date or highlights and is
named last inspection not yet recorded against Appendix
B(f)(ii), and no period is invented.  Actions state is
also explicit: taken carries the actions text; not_yet
carries no text and is named improvement actions not yet
recorded against Appendix B(f)(iii); none carries no text
and is named no improvement actions recorded.  Correction
of the counts and states and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import inspected_date_highlights, reason_text, required_field, text_field, whole_field
from .store_register import (
    get_entry,
    insert_entry,
    list_entries,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
)

if TYPE_CHECKING:
    from .store import Store

_INSPECTION_STATES = ("inspected", "not_inspected")
_ACTIONS_STATES = ("taken", "not_yet", "none")


_required = required_field


_reason = reason_text


_count = whole_field


_text = partial(text_field, required=False)


ENTRY_FIELDS = (
    "reference",
    "accommodation",
    "reporting_period",
    "expats_housed",
    "locals_housed",
    "inspection_state",
    "last_inspection_date",
    "inspection_highlights",
    "actions_state",
    "actions_taken",
)


def _inspection(fields: dict[str, Any]) -> tuple[str, str, str]:
    state = str(fields.get("inspection_state") or "").strip()
    if state not in _INSPECTION_STATES:
        raise ValueError(
            f"inspection_state must be chosen explicitly as inspected "
            f"or not_inspected (got {state!r}); the inspection "
            "standing is never assumed — refused, nothing stored"
        )
    last_date = str(fields.get("last_inspection_date") or "").strip()
    highlights = _text(fields, "inspection_highlights")
    if state == "not_inspected":
        if last_date or highlights:
            raise ValueError(
                "not_inspected carries no last_inspection_date or "
                "inspection_highlights; clear them or name inspected "
                "— refused, nothing stored"
            )
        return state, "", ""
    inspected_date_highlights(last_date, highlights, the=True)
    return state, last_date, highlights


def _actions(fields: dict[str, Any]) -> tuple[str, str]:
    state = str(fields.get("actions_state") or "").strip()
    if state not in _ACTIONS_STATES:
        raise ValueError(
            f"actions_state must be chosen explicitly as taken, "
            f"not_yet or none (got {state!r}); the actions "
            "standing is never assumed — refused, nothing stored"
        )
    text = _text(fields, "actions_taken")
    if state == "taken":
        if not text:
            raise ValueError(
                "taken requires the actions taken to recommend or "
                "require improved conditions, or to improve "
                "conditions (Appendix B(f)(iii)) — refused, nothing stored"
            )
        return state, text
    if text:
        raise ValueError(
            f"{state} carries no actions_taken text; name it taken or clear the text — refused, nothing stored"
        )
    return state, ""


def _metric(fields: dict[str, Any]) -> tuple[int, int, str, str, str, str, str]:
    expats = _count(fields, "expats_housed")
    locals_housed = _count(fields, "locals_housed")
    inspection_state, last_date, highlights = _inspection(fields)
    actions_state, actions_text = _actions(fields)
    return (
        expats,
        locals_housed,
        inspection_state,
        last_date,
        highlights,
        actions_state,
        actions_text,
    )


def worker_accommodations_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    housed = row["expats_housed"] + row["locals_housed"]
    head = (
        f"{row['reference']} {row['accommodation']} {row['reporting_period']} — "
        f"expats housed {row['expats_housed']}, locals housed "
        f"{row['locals_housed']}, housed {housed} (Appendix B(f)(i))"
    )
    if row["inspection_state"] == "inspected":
        inspection = (
            f"last inspection {row['last_inspection_date']}: {row['inspection_highlights']} (Appendix B(f)(ii))"
        )
    else:
        inspection = "last inspection not yet recorded against Appendix B(f)(ii)"
    if row["actions_state"] == "taken":
        actions = f"improvement actions taken: {row['actions_taken']} (Appendix B(f)(iii))"
    elif row["actions_state"] == "not_yet":
        actions = "improvement actions not yet recorded against Appendix B(f)(iii)"
    else:
        actions = "no improvement actions recorded (Appendix B(f)(iii))"
    return f"{head}; {inspection}; {actions}"


def _list_worker_accommodations(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "worker_accommodations", contract_id, "reference")


def _get_worker_accommodations(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "worker_accommodations", entry_id)


@archived_guard("contract", "create_worker_accommodations")
def _create_worker_accommodations(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        accommodation = _required(fields, "accommodation")
        reporting_period = _required(fields, "reporting_period")
        expats, locals_housed, inspection_state, last_date, highlights, actions_state, actions_text = _metric(fields)
        refuse_duplicate_reference(_list_worker_accommodations(self, contract_id), reference)
        history = (
            f"accommodation {accommodation}; period {reporting_period}; "
            f"expats {expats}; locals {locals_housed}; "
            f"inspection {inspection_state}; actions {actions_state}"
        )
        return insert_entry(
            self.conn,
            "worker_accommodations",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                accommodation,
                reporting_period,
                expats,
                locals_housed,
                inspection_state,
                last_date,
                highlights,
                actions_state,
                actions_text,
                history,
            ),
        )


@archived_guard("worker_accommodations", "correct_worker_accommodations")
def _correct_worker_accommodations(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_worker_accommodations(self, entry_id), "worker accommodations")
        expats, locals_housed, inspection_state, last_date, highlights, actions_state, actions_text = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected expats {row['expats_housed']}->{expats} "
            f"locals {row['locals_housed']}->{locals_housed} "
            f"inspection (was {row['inspection_state']}) "
            f"actions (was {row['actions_state']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE worker_accommodations SET expats_housed=?, locals_housed=?, "
            "inspection_state=?, last_inspection_date=?, inspection_highlights=?, "
            "actions_state=?, actions_taken=?, history=? WHERE id=?",
            (
                expats,
                locals_housed,
                inspection_state,
                last_date,
                highlights,
                actions_state,
                actions_text,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


@archived_guard("worker_accommodations", "set_worker_accommodations_status")
def _set_worker_accommodations_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "worker_accommodations",
            _get_worker_accommodations(self, entry_id),
            status,
            reason,
            "worker accommodations",
        )


def _worker_accommodations_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_worker_accommodations(self, contract_id) if r["status"] == "standing"]
    expats = sum(r["expats_housed"] for r in rows)
    locals_housed = sum(r["locals_housed"] for r in rows)
    return {
        "standing": len(rows),
        "expats_housed": expats,
        "locals_housed": locals_housed,
        "housed": expats + locals_housed,
        "inspected": sum(1 for r in rows if r["inspection_state"] == "inspected"),
        "not_inspected": sum(1 for r in rows if r["inspection_state"] == "not_inspected"),
        "actions_taken": sum(1 for r in rows if r["actions_state"] == "taken"),
        "actions_not_yet": sum(1 for r in rows if r["actions_state"] == "not_yet"),
        "actions_none": sum(1 for r in rows if r["actions_state"] == "none"),
    }

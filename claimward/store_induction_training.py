"""Induction training register (Appendix B(i)(i)).

Progress reports give, for training, the number of new
workers, the number receiving induction training and
the dates of induction training (Appendix B(i)(i)).

Each entry is one reporting period: the reference and
reporting period are recorded as typed and nothing is
invented.  New workers and workers receiving induction
training are whole counts as typed (zero allowed;
negative or non-whole refused named; no cap between
them is invented, the source does not state receiving
is a subset).  Training state is chosen explicitly,
never defaulted: held carries at least one receiving
worker and the dates of induction training as typed,
each a valid date; not_yet carries zero receiving and
no dates and is named induction training not yet held
against Appendix B(i)(i), and no period is invented.
Correction of the counts and training fields and
cancel/restore need a written reason and history is
preserved.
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

_STATES = ("held", "not_yet")


_required = required_field


_reason = reason_text


_whole = partial(whole_field, style="count")


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "new_workers",
    "receiving_workers",
    "training_state",
    "training_dates",
)


def _training(fields: dict[str, Any]) -> tuple[int, int, str, str]:
    new_workers = _whole(fields, "new_workers")
    receiving = _whole(fields, "receiving_workers")
    state = str(fields.get("training_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"training_state must be chosen explicitly as held "
            f"or not_yet (got {state!r}); the training standing is "
            "never assumed — refused, nothing stored"
        )
    dates = str(fields.get("training_dates") or "").strip()
    if state == "not_yet":
        if receiving or dates:
            raise ValueError(
                "not_yet carries zero receiving workers and no "
                "training dates; clear them or name held "
                "— refused, nothing stored"
            )
        return new_workers, receiving, state, ""
    if receiving < 1:
        raise ValueError(
            "held requires at least one worker receiving "
            "induction training (Appendix B(i)(i)) — refused, "
            "nothing stored"
        )
    if not dates:
        raise ValueError("held requires the dates of induction training (Appendix B(i)(i)) — refused, nothing stored")
    too_long = reason_too_long("training_dates", dates)
    if too_long:
        raise ValueError(too_long)
    for part in dates.split(","):
        part = part.strip()
        try:
            date.fromisoformat(part)
        except ValueError:
            raise ValueError(f"training_dates {part!r} is not a valid date — refused, nothing stored") from None
    return new_workers, receiving, state, dates


def induction_training_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}"
    if row["training_state"] == "not_yet":
        return f"{head} — {row['new_workers']} new workers, induction training not yet held (Appendix B(i)(i))"
    return (
        f"{head} — {row['new_workers']} new workers, "
        f"{row['receiving_workers']} receiving induction "
        f"training on {row['training_dates']} (Appendix B(i)(i))"
    )


def _list_induction_training(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "induction_training", contract_id, "reference")


def _get_induction_training(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "induction_training", entry_id)


@archived_guard("contract", "create_induction_training")
def _create_induction_training(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        new_workers, receiving, state, dates = _training(fields)
        refuse_duplicate_reference(_list_induction_training(self, contract_id), reference)
        history = f"period {reporting_period}; new {new_workers}; receiving {receiving}; training {state}"
        return insert_entry(
            self.conn,
            "induction_training",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                new_workers,
                receiving,
                state,
                dates,
                history,
            ),
        )


@archived_guard("induction_training", "correct_induction_training")
def _correct_induction_training(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_induction_training(self, entry_id), "induction training")
        new_workers, receiving, state, dates = _training(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected training (was {row['training_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "induction_training",
            ("new_workers", "receiving_workers", "training_state", "training_dates", "history"),
            (new_workers, receiving, state, dates, history),
            entry_id,
        )


@archived_guard("induction_training", "set_induction_training_status")
def _set_induction_training_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "induction_training",
            _get_induction_training(self, entry_id),
            status,
            reason,
            "induction training",
        )


def _induction_training_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_induction_training(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "new_workers": sum(int(r["new_workers"]) for r in rows),
        "receiving_workers": sum(int(r["receiving_workers"]) for r in rows),
        "held": sum(1 for r in rows if r["training_state"] == "held"),
        "not_yet": sum(1 for r in rows if r["training_state"] == "not_yet"),
    }

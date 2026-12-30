"""Safety officer supervision register (Appendix B(e)(i)).

Progress reports include health and safety supervision:
safety officer — number days worked, number of full
inspections & partial inspections, reports to
construction/project management (Appendix B(e)(i)).

Each entry is one safety officer in one reporting period:
the reference, safety officer and reporting period are
recorded as typed, days worked and full/partial inspection
counts as typed whole numbers (zero allowed; negative or
non-whole refused named), and nothing is invented.
Reports state is chosen explicitly, never defaulted:
reported carries the reports to construction/project
management as typed; not_reported carries no text and is
named reports to construction/project management not yet
recorded against Appendix B(e)(i), and no period is
invented.  Correction of the counts and reports state and
cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import (
    reason_text,
    required_field,
    supervision_correction_history,
    supervision_counts,
    supervision_reports,
)
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_STATES = ("reported", "not_reported")


_required = required_field


_reason = reason_text


_counts = supervision_counts
_reports = partial(
    supervision_reports,
    required_message="reported requires the reports to construction/project management as typed (Appendix B(e)(i)) — refused, nothing stored",
)


def safety_officer_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['safety_officer']} {row['reporting_period']} "
        f"days {row['days_worked']} full {row['full_inspections']} "
        f"partial {row['partial_inspections']}"
    )
    if row["reports_state"] == "reported":
        return f"{head} — reports to construction/project management: {row['reports']} (Appendix B(e)(i))"
    return f"{head} — reports to construction/project management not yet recorded (Appendix B(e)(i))"


def _list_safety_officer(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM safety_officer WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_safety_officer(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM safety_officer WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_safety_officer(self, entry_id), "safety officer")


def _create_safety_officer(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        safety_officer = _required(fields, "safety_officer")
        reporting_period = _required(fields, "reporting_period")
        days, full, partial = _counts(fields)
        state, text = _reports(fields)
        refuse_duplicate_reference(_list_safety_officer(self, contract_id), reference)
        history = (
            f"safety officer {safety_officer}; period {reporting_period}; "
            f"days {days}; full {full}; partial {partial}; reports {state}"
        )
        cur = self.conn.execute(
            "INSERT INTO safety_officer (contract_id, reference, "
            "safety_officer, reporting_period, days_worked, "
            "full_inspections, partial_inspections, reports_state, "
            "reports, history) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, safety_officer, reporting_period, days, full, partial, state, text, history),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_safety_officer(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        days, full, partial = _counts(fields)
        state, text = _reports(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = supervision_correction_history(row, reason)
        update_entry(
            self.conn,
            "safety_officer",
            ("days_worked", "full_inspections", "partial_inspections", "reports_state", "reports", "history"),
            (days, full, partial, state, text, history),
            entry_id,
        )


def _set_safety_officer_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "safety_officer", _get_safety_officer(self, entry_id), status, reason, "safety officer"
        )


def _safety_officer_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_safety_officer(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "days_worked": sum(int(r["days_worked"]) for r in rows),
        "full_inspections": sum(int(r["full_inspections"]) for r in rows),
        "partial_inspections": sum(int(r["partial_inspections"]) for r in rows),
        "reported": sum(1 for r in rows if r["reports_state"] == "reported"),
        "not_reported": sum(1 for r in rows if r["reports_state"] == "not_reported"),
    }

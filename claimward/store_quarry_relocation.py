"""Quarry relocation and compensation register (Appendix B(d)(ii)).

Progress reports give, for quarries, the status of
relocation and compensation: completed, or details of
activities and current status in the reporting period
(Appendix B(d)(ii)).

Each entry is one quarry in one reporting period: the
reference, quarry and reporting period are recorded as
typed and nothing is invented.  Relocation/compensation
state is chosen explicitly, never defaulted: completed
carries no details text and is named relocation and
compensation completed; not_completed carries details of
activities and current status in the reporting period as
typed, named not completed against Appendix B(d)(ii), and
no period is invented.  Correction of the state and
cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field
from .store_identity import reason_too_long
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_STATES = ("completed", "not_completed")


_required = required_field


_reason = reason_text


def _state(fields: dict[str, Any]) -> tuple[str, str]:
    state = str(fields.get("relocation_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"relocation_state must be chosen explicitly as completed "
            f"or not_completed (got {state!r}); the relocation and "
            "compensation standing is never assumed — refused, "
            "nothing stored"
        )
    details = str(fields.get("details") or "").strip()
    if state == "completed":
        if details:
            raise ValueError(
                "completed carries no details text; clear it or name not_completed — refused, nothing stored"
            )
        return state, ""
    if not details:
        raise ValueError(
            "not_completed requires details of activities and current "
            "status in the reporting period (Appendix B(d)(ii)) — "
            "refused, nothing stored"
        )
    too_long = reason_too_long("details", details)
    if too_long:
        raise ValueError(too_long)
    return state, details


def quarry_relocation_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['quarry']} {row['reporting_period']}"
    if row["relocation_state"] == "completed":
        return f"{head} — relocation and compensation completed (Appendix B(d)(ii))"
    return f"{head} — relocation and compensation not completed: {row['details']} (Appendix B(d)(ii))"


def _list_quarry_relocation(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM quarry_relocation WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_quarry_relocation(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM quarry_relocation WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_quarry_relocation(self, entry_id), "quarry relocation")


def _create_quarry_relocation(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        quarry = _required(fields, "quarry")
        reporting_period = _required(fields, "reporting_period")
        state, details = _state(fields)
        refuse_duplicate_reference(_list_quarry_relocation(self, contract_id), reference)
        history = f"quarry {quarry}; period {reporting_period}; relocation {state}"
        cur = self.conn.execute(
            "INSERT INTO quarry_relocation (contract_id, reference, "
            "quarry, reporting_period, relocation_state, details, "
            "history) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, quarry, reporting_period, state, details, history),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_quarry_relocation(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        state, details = _state(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected relocation (was {row['relocation_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "quarry_relocation",
            ("relocation_state", "details", "history"),
            (state, details, history),
            entry_id,
        )


def _set_quarry_relocation_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "quarry_relocation", _get_quarry_relocation(self, entry_id), status, reason, "quarry relocation"
        )


def _quarry_relocation_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_quarry_relocation(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "completed": sum(1 for r in rows if r["relocation_state"] == "completed"),
        "not_completed": sum(1 for r in rows if r["relocation_state"] == "not_completed"),
    }

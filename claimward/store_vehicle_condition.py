"""Vehicle/equipment condition register (Appendix B(l)(iii)).

Progress reports give, under traffic, road safety and
vehicles/equipment, the overall condition of
vehicles/equipment (subjective judgment by
environmentalist) and non-routine repairs and maintenance
needed to improve safety and/or environmental performance
(to control smoke, etc.) (Appendix B(l)(iii)).

Each entry is one reporting period: the reference,
reporting period, environmentalist and overall condition
are recorded as typed and nothing is invented.  Repairs
state is chosen explicitly, never defaulted: needed
carries the non-routine repairs and maintenance needed as
typed; none_needed carries no text and is named no
non-routine repairs or maintenance needed against
Appendix B(l)(iii).  Correction of the environmentalist,
overall condition and repairs fields and cancel/restore
need a written reason and history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_fields import reason_text, required_field, text_field
from .store_identity import reason_too_long
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

_STATES = ("needed", "none_needed")


_required = required_field


_text = text_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "environmentalist",
    "overall_condition",
    "repairs_state",
    "repairs_needed",
)


def _condition(fields: dict[str, Any]) -> tuple[str, str, str, str]:
    environmentalist = _required(fields, "environmentalist")
    overall_condition = _text(fields, "overall_condition")
    state = str(fields.get("repairs_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"repairs_state must be chosen explicitly as needed "
            f"or none_needed (got {state!r}); the repairs "
            "standing is never assumed — refused, nothing stored"
        )
    repairs = str(fields.get("repairs_needed") or "").strip()
    if state == "none_needed":
        if repairs:
            raise ValueError(
                "none_needed carries no repairs text; name it needed or clear the text — refused, nothing stored"
            )
        return environmentalist, overall_condition, state, ""
    if not repairs:
        raise ValueError(
            "needed requires the non-routine repairs and "
            "maintenance needed to improve safety and/or "
            "environmental performance (Appendix B(l)(iii)) "
            "— refused, nothing stored"
        )
    too_long = reason_too_long("repairs_needed", repairs)
    if too_long:
        raise ValueError(too_long)
    return environmentalist, overall_condition, state, repairs


def vehicle_condition_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']} {row['environmentalist']}"
    if row["repairs_state"] == "none_needed":
        return (
            f"{head} — overall condition of vehicles/equipment: "
            f"{row['overall_condition']}; no non-routine repairs "
            "or maintenance needed (Appendix B(l)(iii))"
        )
    return (
        f"{head} — overall condition of vehicles/equipment: "
        f"{row['overall_condition']}; non-routine repairs and "
        f"maintenance needed: {row['repairs_needed']} "
        "(Appendix B(l)(iii))"
    )


def _list_vehicle_condition(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM vehicle_condition WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_vehicle_condition(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM vehicle_condition WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_vehicle_condition(self, entry_id), "vehicle condition")


def _create_vehicle_condition(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        environmentalist, overall_condition, state, repairs = _condition(fields)
        refuse_duplicate_reference(_list_vehicle_condition(self, contract_id), reference)
        history = f"period {reporting_period}; repairs {state}"
        return insert_entry(
            self.conn,
            "vehicle_condition",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                environmentalist,
                overall_condition,
                state,
                repairs,
                history,
            ),
        )


def _correct_vehicle_condition(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        environmentalist, overall_condition, state, repairs = _condition(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected condition (was repairs {row['repairs_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "vehicle_condition",
            ("environmentalist", "overall_condition", "repairs_state", "repairs_needed", "history"),
            (environmentalist, overall_condition, state, repairs, history),
            entry_id,
        )


def _set_vehicle_condition_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "vehicle_condition", _get_vehicle_condition(self, entry_id), status, reason, "vehicle condition"
        )


def _vehicle_condition_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_vehicle_condition(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "needed": sum(1 for r in rows if r["repairs_state"] == "needed"),
        "none_needed": sum(1 for r in rows if r["repairs_state"] == "none_needed"),
    }

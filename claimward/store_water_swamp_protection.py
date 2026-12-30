"""Water/swamp protection register (SPD Appendix B(m)(viii)).

Progress reports include environmental mitigations and
issues: details of water and swamp protection mitigations
required undertaken in the reporting period
(Appendix B(m)(viii)).

Each entry is one required mitigation in a reporting
period: the reference, reporting period, area and required
mitigation are recorded as typed.  Undertaken state is
explicit, never defaulted: undertaken carries the details
undertaken in the reporting period as typed;
none_undertaken carries no text and is named no water/swamp
protection mitigation undertaken against
Appendix B(m)(viii).  Correction and cancel/restore need a
written reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, reason_text, required_field, text_field
from .store_register import (
    insert_metric_entry,
    refuse_duplicate_reference,
    set_entry_status,
    standing_entry,
    update_metric_entry,
)

if TYPE_CHECKING:
    from .store import Store

_STATES = ("undertaken", "none_undertaken")


_required = required_field


_long = text_field


_reason = reason_text


_choice = partial(choice_field, style="tuple_or_assumed")


def _metric(fields: dict[str, Any]) -> dict[str, Any]:
    area = _required(fields, "area")
    required_mitigation = _long(fields, "required_mitigation")
    undertaken_state = _choice(fields, "undertaken_state", _STATES)
    details = str(fields.get("undertaken_details") or "").strip()
    if undertaken_state == "undertaken":
        details = _long(fields, "undertaken_details")
    elif details:
        raise ValueError(
            "undertaken_state none_undertaken carries no undertaken_details "
            "text; name it undertaken, or clear the text — refused, nothing stored"
        )
    return {
        "area": area,
        "required_mitigation": required_mitigation,
        "undertaken_state": undertaken_state,
        "undertaken_details": details,
    }


def water_swamp_protection_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = (
        f"{row['reference']} {row['reporting_period']}: water/swamp protection "
        f"at {row['area']}, required mitigation {row['required_mitigation']}"
    )
    if row["undertaken_state"] == "undertaken":
        return f"{head} — undertaken: {row['undertaken_details']} (Appendix B(m)(viii))"
    return f"{head} — no water/swamp protection mitigation undertaken against Appendix B(m)(viii)"


def _list_water_swamp_protection(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM water_swamp_protection WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_water_swamp_protection(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM water_swamp_protection WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_water_swamp_protection(self, entry_id), "water/swamp protection")


_COLUMNS = (
    "area",
    "required_mitigation",
    "undertaken_state",
    "undertaken_details",
)


def _create_water_swamp_protection(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        metric = _metric(fields)
        refuse_duplicate_reference(_list_water_swamp_protection(self, contract_id), reference)
        history = f"period {reporting_period}; area {metric['area']}; undertaken {metric['undertaken_state']}"
        return insert_metric_entry(
            self.conn, "water_swamp_protection", contract_id, reference, reporting_period, _COLUMNS, metric, history
        )


def _correct_water_swamp_protection(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        metric = _metric(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected area {row['area']}->{metric['area']}, "
            f"undertaken (was {row['undertaken_state']})"
            f"->{metric['undertaken_state']}: {reason}"
        ).strip()
        update_metric_entry(self.conn, "water_swamp_protection", _COLUMNS, metric, history, entry_id)


def _set_water_swamp_protection_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "water_swamp_protection",
            _get_water_swamp_protection(self, entry_id),
            status,
            reason,
            "water/swamp protection",
        )


def _water_swamp_protection_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_water_swamp_protection(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "undertaken": sum(1 for r in rows if r["undertaken_state"] == "undertaken"),
        "none_undertaken": sum(1 for r in rows if r["undertaken_state"] == "none_undertaken"),
    }

"""Blasting register (Appendix B(m)(iv)).

Progress reports give, under environmental mitigations and
issues, blasting: number of blasts (and locations), status
of implementation of blasting plan (including notices,
evacuations, etc.), incidents of off-site damage or
complaints (cross-reference other sections as needed)
(Appendix B(m)(iv)).

Each entry is one reporting period: the reference and
reporting period are recorded as typed and nothing is
invented.  The number of blasts is a whole number, zero
allowed; locations are required above zero and must be
empty at zero, named no blasts in the period.  Off-site
incidents state is chosen explicitly, never defaulted:
occurred carries the incidents and the cross-reference as
typed; none carries neither text and is named no incidents
of off-site damage or complaints against Appendix
B(m)(iv).  Correction and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field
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

_STATES = ("occurred", "none")
_WHOLE = re.compile(r"^\d+$")


_required = required_field


_text = text_field


ENTRY_FIELDS = (
    "reference",
    "reporting_period",
    "blasts_count",
    "locations",
    "plan_status",
    "incidents_state",
    "incidents",
    "cross_reference",
)


def _optional_text(fields: dict[str, Any], name: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value:
        too_long = reason_too_long(name, value)
        if too_long:
            raise ValueError(too_long)
    return value


_reason = reason_text


def _blasting(fields: dict[str, Any]) -> tuple[int, str, str, str, str, str]:
    raw_count = str(fields.get("blasts_count") or "").strip()
    if not raw_count:
        raise ValueError("blasts_count is required — refused, nothing stored")
    if not _WHOLE.match(raw_count):
        raise ValueError(f"blasts_count {raw_count!r} is not a whole number — refused, nothing stored")
    count = int(raw_count)
    locations = _optional_text(fields, "locations")
    if count > 0 and not locations:
        raise ValueError(
            "locations are required when blasts were fired "
            "(number of blasts and locations, Appendix "
            "B(m)(iv)) — refused, nothing stored"
        )
    if count == 0 and locations:
        raise ValueError(
            "zero blasts carries no locations; name the count "
            "above zero or clear the locations — refused, "
            "nothing stored"
        )
    plan_status = _text(fields, "plan_status")
    state = str(fields.get("incidents_state") or "").strip()
    if state not in _STATES:
        raise ValueError(
            f"incidents_state must be chosen explicitly as "
            f"occurred or none (got {state!r}); the off-site "
            "incidents standing is never assumed — refused, "
            "nothing stored"
        )
    incidents = _optional_text(fields, "incidents")
    cross_reference = _optional_text(fields, "cross_reference")
    if state == "none":
        if incidents or cross_reference:
            raise ValueError(
                "none carries no incidents or cross-reference "
                "text; name it occurred or clear the text — "
                "refused, nothing stored"
            )
        return count, locations, plan_status, state, "", ""
    if not incidents:
        raise ValueError(
            "occurred requires the incidents of off-site "
            "damage or complaints (Appendix B(m)(iv)) — "
            "refused, nothing stored"
        )
    if not cross_reference:
        raise ValueError(
            "occurred requires the cross-reference to other sections (Appendix B(m)(iv)) — refused, nothing stored"
        )
    return count, locations, plan_status, state, incidents, cross_reference


def blasting_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['reporting_period']}"
    if row["blasts_count"] == 0:
        blasts = "no blasts in the period"
    else:
        blasts = f"{row['blasts_count']} blasts at {row['locations']}"
    if row["incidents_state"] == "none":
        return (
            f"{head} — {blasts}; blasting plan: "
            f"{row['plan_status']}; no incidents of off-site "
            "damage or complaints (Appendix B(m)(iv))"
        )
    return (
        f"{head} — {blasts}; blasting plan: "
        f"{row['plan_status']}; incidents of off-site damage "
        f"or complaints: {row['incidents']} "
        f"(cross-reference: {row['cross_reference']}) "
        "(Appendix B(m)(iv))"
    )


def _list_blasting(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "blasting", contract_id, "reference")


def _get_blasting(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "blasting", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_blasting(self, entry_id), "blasting")


@archived_guard("contract", "create_blasting")
def _create_blasting(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        reporting_period = _required(fields, "reporting_period")
        count, locations, plan_status, state, incidents, cross_reference = _blasting(fields)
        refuse_duplicate_reference(_list_blasting(self, contract_id), reference)
        history = f"period {reporting_period}; blasts {count}; incidents {state}"
        return insert_entry(
            self.conn,
            "blasting",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                reporting_period,
                count,
                locations,
                plan_status,
                state,
                incidents,
                cross_reference,
                history,
            ),
        )


@archived_guard("blasting", "correct_blasting")
def _correct_blasting(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        count, locations, plan_status, state, incidents, cross_reference = _blasting(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected blasting (was blasts {row['blasts_count']}, incidents {row['incidents_state']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "blasting",
            ("blasts_count", "locations", "plan_status", "incidents_state", "incidents", "cross_reference", "history"),
            (count, locations, plan_status, state, incidents, cross_reference, history),
            entry_id,
        )


@archived_guard("blasting", "set_blasting_status")
def _set_blasting_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "blasting", _get_blasting(self, entry_id), status, reason, "blasting")


def _blasting_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_blasting(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "blasts": sum(int(r["blasts_count"]) for r in rows),
        "occurred": sum(1 for r in rows if r["incidents_state"] == "occurred"),
        "none": sum(1 for r in rows if r["incidents_state"] == "none"),
    }

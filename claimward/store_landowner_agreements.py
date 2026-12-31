"""Landowner agreements register (SPD Appendix B(d)(ii)).

Progress reports list areas with landowner agreements
required (borrow and spoil areas, camp sites), dates of
agreements, dates submitted to resident engineer (or
equivalent) (Appendix B(d)(ii)).

Each entry is one area requiring a landowner agreement: the
reference, area and area kind are recorded as typed (the
source examples are examples, not a closed list); nothing
is invented.  Agreement state is chosen explicitly, never
defaulted: agreement made carries the agreement date and
the optional date submitted to the resident engineer (not
before the agreement; blank is named not yet submitted and
no date is invented); not yet carries no dates and is named
landowner agreement not yet made, and Appendix B states no
period for it so none is invented.  Correction of the
agreement state and cancel/restore need a written reason
and history is preserved.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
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

_AGREEMENT_STATES = ("agreement_made", "not_yet")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "area",
    "area_kind",
    "agreement_state",
    "agreement_date",
    "submitted_date",
)


def _date_value(name: str, value: str) -> str:
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{name} {value!r} is not a YYYY-MM-DD date — refused, nothing stored") from None
    return value


def _agreement(fields: dict[str, Any]) -> tuple[str, str, str]:
    state = str(fields.get("agreement_state") or "").strip()
    if state not in _AGREEMENT_STATES:
        raise ValueError(
            f"agreement_state must be chosen explicitly as "
            f"agreement_made or not_yet (got {state!r}); an "
            "agreement is never assumed — refused, nothing stored"
        )
    agreement_date = str(fields.get("agreement_date") or "").strip()
    submitted_date = str(fields.get("submitted_date") or "").strip()
    if state == "not_yet":
        carried = [
            name
            for name, value in (
                ("agreement_date", agreement_date),
                ("submitted_date", submitted_date),
            )
            if value
        ]
        if carried:
            raise ValueError(
                f"not yet made carries no {', '.join(carried)}; "
                "name it agreement_made or clear those fields — "
                "refused, nothing stored"
            )
        return state, "", ""
    if not agreement_date:
        raise ValueError("agreement_made requires agreement_date — refused, nothing stored")
    _date_value("agreement_date", agreement_date)
    if submitted_date:
        _date_value("submitted_date", submitted_date)
        if submitted_date < agreement_date:
            raise ValueError(
                f"submitted_date {submitted_date} is before agreement_date {agreement_date} — refused, nothing stored"
            )
    return state, agreement_date, submitted_date


def landowner_agreement_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['area']} ({row['area_kind']})"
    if row["agreement_state"] == "not_yet":
        return f"{head} — landowner agreement not yet made (Appendix B(d)(ii))"
    head = f"{head} — agreement {row['agreement_date']}"
    if row["submitted_date"]:
        return f"{head}, submitted to resident engineer {row['submitted_date']} (Appendix B(d)(ii))"
    return f"{head}, not yet submitted to resident engineer (Appendix B(d)(ii))"


def _list_landowner_agreements(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "landowner_agreements", contract_id, "reference")


def _get_landowner_agreement(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "landowner_agreements", entry_id)


@archived_guard("contract", "create_landowner_agreement")
def _create_landowner_agreement(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        area = _required(fields, "area")
        area_kind = _required(fields, "area_kind")
        state, agreement_date, submitted_date = _agreement(fields)
        refuse_duplicate_reference(_list_landowner_agreements(self, contract_id), reference)
        history = (
            f"area {area}; kind {area_kind}; agreement {state}; "
            f"agreement_date {agreement_date}; submitted {submitted_date}"
        )
        return insert_entry(
            self.conn,
            "landowner_agreements",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                area,
                area_kind,
                state,
                agreement_date,
                submitted_date,
                history,
            ),
        )


@archived_guard("landowner_agreement", "correct_landowner_agreement")
def _correct_landowner_agreement(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_landowner_agreement(self, entry_id), "landowner agreement")
        state, agreement_date, submitted_date = _agreement(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected agreement (was {row['agreement_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "landowner_agreements",
            ("agreement_state", "agreement_date", "submitted_date", "history"),
            (state, agreement_date, submitted_date, history),
            entry_id,
        )


@archived_guard("landowner_agreement", "set_landowner_agreement_status")
def _set_landowner_agreement_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "landowner_agreements",
            _get_landowner_agreement(self, entry_id),
            status,
            reason,
            "landowner agreement",
        )


def _landowner_agreement_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_landowner_agreements(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "agreement_made": sum(1 for r in rows if r["agreement_state"] == "agreement_made"),
        "not_yet": sum(1 for r in rows if r["agreement_state"] == "not_yet"),
        "submitted": sum(1 for r in rows if r["submitted_date"]),
    }

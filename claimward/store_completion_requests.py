"""Completion certificate request register (SPD GCC 57.1).

The Contractor shall request the Project Manager to issue a
Certificate of Completion of the Works, and the Project
Manager shall do so upon deciding that the whole of the Works
is completed (GCC 57.1).

Each entry is one request.  The scope and request date are
recorded as typed.  Decision state is chosen explicitly,
never defaulted: issued carries the certificate reference and
its date (not before the request date) as typed, with the
days from request computed; not yet issued carries neither
and is named awaiting the Project Manager's decision that
the whole of the Works is completed, with no interval
invented because the clause states none.  Correction of the
decision state and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import name_too_long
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


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "scope",
    "request_date",
    "decision_state",
    "certificate_reference",
    "certificate_date",
)


def _decision(fields: dict[str, Any], request_date: str) -> tuple[str, str, str]:
    state = str(fields.get("decision_state") or "").strip()
    if state not in ("issued", "not_yet"):
        raise ValueError(
            f"decision_state must be chosen explicitly as issued or "
            f"not_yet (got {state!r}); issuance is never assumed — "
            "refused, nothing stored"
        )
    certificate_reference = str(fields.get("certificate_reference") or "").strip()
    certificate_date = _date(fields, "certificate_date", required=False)
    if state == "issued" and (not certificate_reference or not certificate_date):
        raise ValueError(
            "issued requires certificate_reference and certificate_date together — refused, nothing stored"
        )
    if state == "not_yet" and (certificate_reference or certificate_date):
        raise ValueError(
            "not yet issued carries no certificate_reference or "
            "certificate_date; name it issued or clear both — refused, "
            "nothing stored"
        )
    if certificate_date and certificate_date < request_date:
        raise ValueError(
            f"certificate_date {certificate_date} is before request_date {request_date} — refused, nothing stored"
        )
    if certificate_reference:
        too_long = name_too_long("certificate_reference", certificate_reference)
        if too_long:
            raise ValueError(too_long)
    return state, certificate_reference, certificate_date


def completion_requests_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["decision_state"] == "issued":
        days = (date.fromisoformat(row["certificate_date"]) - date.fromisoformat(row["request_date"])).days
        part = (
            f"Certificate of Completion {row['certificate_reference']} "
            f"issued {row['certificate_date']}, {days} days after the request"
        )
    else:
        part = (
            f"not yet issued since {row['request_date']} — awaiting the "
            "Project Manager's decision that the whole of the Works "
            "is completed (GCC 57.1), and no interval is invented"
        )
    return f"{row['reference']} {row['scope']} (requested {row['request_date']}): {part}"


def _list_completion_requests(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "completion_requests", contract_id, "request_date, reference")


def _get_completion_requests(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "completion_requests", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_completion_requests(self, entry_id), "completion request")


@archived_guard("contract", "create_completion_requests")
def _create_completion_requests(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        scope = _required(fields, "scope")
        request_date = _date(fields, "request_date", required=True)
        decision_state, certificate_reference, certificate_date = _decision(fields, request_date)
        refuse_duplicate_reference(_list_completion_requests(self, contract_id), reference)
        history = f"{scope} requested {request_date}; decision {decision_state}"
        return insert_entry(
            self.conn,
            "completion_requests",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                scope,
                request_date,
                decision_state,
                certificate_reference,
                certificate_date,
                history,
            ),
        )


@archived_guard("completion_requests", "correct_completion_requests")
def _correct_completion_requests(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        decision_state, certificate_reference, certificate_date = _decision(fields, row["request_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected decision (was {row['decision_state']}): {reason}").strip()
        update_entry(
            self.conn,
            "completion_requests",
            ("decision_state", "certificate_reference", "certificate_date", "history"),
            (decision_state, certificate_reference, certificate_date, history),
            entry_id,
        )


@archived_guard("completion_requests", "set_completion_requests_status")
def _set_completion_requests_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "completion_requests",
            _get_completion_requests(self, entry_id),
            status,
            reason,
            "completion request",
        )


def _completion_requests_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_completion_requests(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "issued": sum(1 for r in rows if r["decision_state"] == "issued"),
        "not_yet": sum(1 for r in rows if r["decision_state"] == "not_yet"),
    }

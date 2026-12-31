"""Notification of Intention to Award register (Section X).

The Notification of Intention to Award is sent to each
Bidder that submitted a Bid (unless the Bidder has
previously received notice of exclusion at an interim
stage), transmitted to all Bidders simultaneously by
email/fax on a stated date; transmission begins the
Standstill Period.  It names the successful Bidder and
the reason/s why the recipient's Bid was unsuccessful.
During the Standstill Period the recipient may request a
debriefing and/or submit a Procurement-related Complaint
challenging the decision to award (Section X Contract
Forms).

Each entry is one notification sent to one Bidder: the
reference, transmission date, recipient and successful
Bidder are recorded as typed and nothing is invented.
Transmission method, recipient standing and response are
chosen explicitly, never defaulted: successful with no
unsuccessful reason, or unsuccessful with the reason as
typed; no response with its basis and no response
date/detail, or a debriefing request / complaint with
its date and detail as typed and no no-response basis,
named against the Section X form.  Crossed fields are
refused, and no standstill or deadline date is computed.
Correction and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field
from .store_register import get_entry, list_entries, refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

_METHODS = ("email", "fax")
_STANDINGS = ("successful", "unsuccessful")
_RESPONSES = ("no_response", "debriefing_requested", "complaint_submitted")


_required = required_field


_text = text_field


def _blank(fields: dict[str, Any], name: str, kind: str) -> str:
    value = str(fields.get(name) or "").strip()
    if value:
        raise ValueError(
            f"{name} must stay blank for a {kind} entry "
            "(Notification of Intention to Award, Section X) "
            "— refused, nothing stored"
        )
    return value


def _choice(fields: dict[str, Any], name: str, choices: tuple[str, ...]) -> str:
    value = str(fields.get(name) or "").strip()
    if value not in choices:
        raise ValueError(
            f"{name} must be chosen explicitly as one of "
            f"{', '.join(choices)} (got {value!r}); the "
            "Notification of Intention to Award begins the "
            "Standstill Period (Section X) — refused, "
            "nothing stored"
        )
    return value


_reason = reason_text


def _entry(
    fields: dict[str, Any],
) -> tuple[str, str, str, str, str, str, str, str, str]:
    recipient = _required(fields, "recipient_bidder")
    successful = _required(fields, "successful_bidder")
    method = _choice(fields, "transmission_method", _METHODS)
    standing = _choice(fields, "recipient_standing", _STANDINGS)
    if standing == "successful":
        unsuccessful_reason = _blank(fields, "unsuccessful_reason", standing)
    else:
        unsuccessful_reason = _text(fields, "unsuccessful_reason")
    response = _choice(fields, "response_kind", _RESPONSES)
    if response == "no_response":
        response_on = _blank(fields, "response_on", response)
        response_detail = _blank(fields, "response_detail", response)
        no_response_basis = _text(fields, "no_response_basis")
    else:
        response_on = _required(fields, "response_on")
        response_detail = _text(fields, "response_detail")
        no_response_basis = _blank(fields, "no_response_basis", response)
    return (
        recipient,
        successful,
        method,
        standing,
        unsuccessful_reason,
        response,
        response_on,
        response_detail,
        no_response_basis,
    )


def award_notifications_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    detail = row["no_response_basis"] if row["response_kind"] == "no_response" else row["response_detail"]
    reason = f"; reason: {row['unsuccessful_reason']}" if row["unsuccessful_reason"] else ""
    return (
        f"{row['reference']} transmitted {row['transmitted_on']} "
        f"by {row['transmission_method']} to "
        f"{row['recipient_bidder']} ({row['recipient_standing']}"
        f"{reason}); successful Bidder "
        f"{row['successful_bidder']}; response "
        f"{row['response_kind']}: {detail} "
        "(Notification of Intention to Award, Section X)"
    )


def _list_award_notifications(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "award_notifications", contract_id, "reference")


def _get_award_notifications(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "award_notifications", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_award_notifications(self, entry_id), "award notification")


@archived_guard("contract", "create_award_notifications")
def _create_award_notifications(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        transmitted_on = _required(fields, "transmitted_on")
        entry = _entry(fields)
        refuse_duplicate_reference(_list_award_notifications(self, contract_id), reference)
        history = f"standing {entry[3]}; response {entry[5]}"
        cur = self.conn.execute(
            "INSERT INTO award_notifications (contract_id, reference, "
            "transmitted_on, recipient_bidder, successful_bidder, "
            "transmission_method, recipient_standing, "
            "unsuccessful_reason, response_kind, response_on, "
            "response_detail, no_response_basis, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, transmitted_on, *entry, history),
        )
        self.conn.commit()
        return cur.lastrowid


@archived_guard("award_notifications", "correct_award_notifications")
def _correct_award_notifications(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        entry = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected entry (was standing {row['recipient_standing']}, "
            f"response {row['response_kind']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE award_notifications SET recipient_bidder=?, "
            "successful_bidder=?, transmission_method=?, "
            "recipient_standing=?, unsuccessful_reason=?, "
            "response_kind=?, response_on=?, response_detail=?, "
            "no_response_basis=?, history=? WHERE id=?",
            (*entry, history, entry_id),
        )
        self.conn.commit()


@archived_guard("award_notifications", "set_award_notifications_status")
def _set_award_notifications_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "award_notifications",
            _get_award_notifications(self, entry_id),
            status,
            reason,
            "award notification",
        )


def _award_notifications_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_award_notifications(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "successful": sum(1 for r in rows if r["recipient_standing"] == "successful"),
        "unsuccessful": sum(1 for r in rows if r["recipient_standing"] == "unsuccessful"),
        "debriefing_requested": sum(1 for r in rows if r["response_kind"] == "debriefing_requested"),
        "complaint_submitted": sum(1 for r in rows if r["response_kind"] == "complaint_submitted"),
        "no_response": sum(1 for r in rows if r["response_kind"] == "no_response"),
    }

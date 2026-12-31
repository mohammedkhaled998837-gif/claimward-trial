"""Stakeholder engagement register (SPD GCC 26.1).

The Contractor shall provide relevant contract-related
information, as the Employer and/or Project Manager may
reasonably request, to conduct stakeholder engagements.
"Stakeholder" refers to individuals or groups who are
affected or likely to be affected by the Contract, and who
may have an interest in the Contract.  The Contractor may
also directly participate in stakeholder engagements, as the
Employer and/or Project Manager may reasonably request
(GCC 26.1).

Each entry records one such request: its kind (information
to provide, or direct participation), who requested it, and
which stakeholder group it concerns, all chosen explicitly
(never defaulted), with the requested date and the due date
exactly as stated in the request -- the program invents no
deadline.  Fulfilment (information provided, or
participation done) is a recorded fact: fulfilling after
the due date is named late by its days, not refused;
awaiting and overdue judgements are made only at a chosen
as-of date.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "information_request": "information to provide",
    "participation": "direct participation",
}

REQUESTERS = {
    "employer": "Employer",
    "project_manager": "Project Manager",
}

STAKEHOLDERS = {
    "affected": "affected or likely to be affected",
    "interested": "may have an interest",
}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "requester",
    "stakeholder",
    "party",
    "requested_date",
    "due_date",
    "description",
)


def _list_stakeholder_requests(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "stakeholder_requests", contract_id, "due_date")


def _get_stakeholder_request(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "stakeholder_requests", entry_id)


@archived_guard("contract", "create_stakeholder_request")
def _create_stakeholder_request(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        requester = _choice(fields, "requester", REQUESTERS)
        stakeholder = _choice(fields, "stakeholder", STAKEHOLDERS)
        party = _required(fields, "party")
        requested = _date(fields, "requested_date")
        due = _date(fields, "due_date")
        if due < requested:
            raise ValueError(f"due_date {due} is before requested_date {requested} — refused, nothing stored")
        description = _required(fields, "description")
        for row in _list_stakeholder_requests(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "stakeholder_requests",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                requester,
                stakeholder,
                party,
                requested,
                due,
                description,
                f"{kind} requested by {requester} for {stakeholder} "
                f"stakeholder {party}, requested {requested}, due {due}: {description}",
            ),
        )


@archived_guard("stakeholder", "fulfil_stakeholder_request")
def _fulfil_stakeholder_request(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_stakeholder_request(self, entry_id), "stakeholder")
        if row["fulfilled_date"]:
            raise ValueError(
                f"entry {row['reference']} is already fulfilled on "
                f"{row['fulfilled_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        fulfilled = _date(fields, "fulfilled_date")
        if fulfilled < row["requested_date"]:
            raise ValueError(
                f"fulfilled_date {fulfilled} is before the requested date "
                f"{row['requested_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        delta = (date.fromisoformat(fulfilled) - date.fromisoformat(row["due_date"])).days
        if delta > 0:
            note = f", {delta} days late"
        elif delta < 0:
            note = f", {-delta} days before the due date"
        else:
            note = ", on the due date"
        history = (row["history"] + f"\nfulfilled {fulfilled}{note}").strip()
        update_entry(self.conn, "stakeholder_requests", ("fulfilled_date", "history"), (fulfilled, history), entry_id)


@archived_guard("stakeholder", "withdraw_stakeholder_fulfilment")
def _withdraw_stakeholder_fulfilment(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_stakeholder_request(self, entry_id)
        if not row:
            raise ValueError("stakeholder entry not found — nothing changed")
        reason = _reason(reason)
        if not row["fulfilled_date"]:
            raise ValueError(
                f"entry {row['reference']} has no fulfilment recorded; there is nothing to withdraw — nothing changed"
            )
        history = (row["history"] + f"\nfulfilment withdrawn (was {row['fulfilled_date']}): {reason}").strip()
        self.conn.execute(
            "UPDATE stakeholder_requests SET fulfilled_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("stakeholder", "correct_stakeholder_request")
def _correct_stakeholder_request(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_stakeholder_request(self, entry_id), "stakeholder")
        party = _required(fields, "party")
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected party/description (was {row['party']}: {row['description']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "stakeholder_requests",
            ("party", "description", "history"),
            (party, description, history),
            entry_id,
        )


@archived_guard("stakeholder", "set_stakeholder_status")
def _set_stakeholder_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "stakeholder_requests", _get_stakeholder_request(self, entry_id), status, reason, "stakeholder"
        )


def stakeholder_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one entry at the chosen as-of date."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    due = date.fromisoformat(row["due_date"])
    window = f"requested {row['requested_date']}, due {row['due_date']}"
    if row["fulfilled_date"]:
        delta = (date.fromisoformat(row["fulfilled_date"]) - due).days
        note = f", {delta} days late" if delta > 0 else ""
        return f"fulfilled {row['fulfilled_date']}{note} — {window} (GCC 26.1)"
    if as_of is None:
        return f"awaiting fulfilment — {window}; choose an as_of date to judge overdue (GCC 26.1)"
    if as_of > due:
        return f"awaiting fulfilment, overdue {(as_of - due).days} days at {as_of.isoformat()} — {window} (GCC 26.1)"
    if as_of == due:
        return f"awaiting fulfilment, due today at {as_of.isoformat()} — {window} (GCC 26.1)"
    return f"awaiting fulfilment, due in {(due - as_of).days} days at {as_of.isoformat()} — {window} (GCC 26.1)"


def _stakeholder_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, int]:
    totals = {
        "standing": 0,
        "information_requests": 0,
        "participations": 0,
        "fulfilled": 0,
        "fulfilled_late": 0,
        "awaiting": 0,
        "overdue": 0,
    }
    rows = [r for r in _list_stakeholder_requests(self, contract_id) if r["status"] == "standing"]
    judged = date.fromisoformat(as_of) if as_of else None
    for row in rows:
        totals["standing"] += 1
        if row["kind"] == "information_request":
            totals["information_requests"] += 1
        else:
            totals["participations"] += 1
        if row["fulfilled_date"]:
            totals["fulfilled"] += 1
            if row["fulfilled_date"] > row["due_date"]:
                totals["fulfilled_late"] += 1
        else:
            totals["awaiting"] += 1
            if judged is not None and judged > date.fromisoformat(row["due_date"]):
                totals["overdue"] += 1
    return totals

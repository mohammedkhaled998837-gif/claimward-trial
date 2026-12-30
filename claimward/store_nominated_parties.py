"""Nominated-party basis register (Appendix A footnote 2).

A nominated sub-contractor, consultant, manufacturer or
supplier, or service provider (different names are used
depending on the particular bidding document) is one
which has been: (i) included by the bidder in its
pre-qualification application or bid because it brings
specific and critical experience and know-how that allow
the bidder to meet the qualification requirements for
the particular bid; or (ii) appointed by the Borrower
(Appendix A footnote 2).

Each entry is one nominated party: the reference, date
recorded and party are recorded as typed and nothing is
invented.  Party kind and basis are chosen explicitly,
never defaulted.  Bidder-included is recorded with where
it was included, the specific and critical experience
and know-how, and the qualification requirement it
allows the bidder to meet, all as typed.  Borrower-
appointed is recorded with the appointment details as
typed.  Fields of the other basis are refused.
Correction and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import blank_field, choice_field, reason_text, required_field, text_field
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

_CLAUSE = "Appendix A footnote 2"
_KINDS = ("subcontractor", "consultant", "manufacturer", "supplier", "service_provider")
_BASES = ("bidder_included", "borrower_appointed")
_INCLUDED_IN = ("prequalification_application", "bid")


_required = required_field


_text = text_field


_blank = partial(blank_field, note=f"for this choice ({_CLAUSE})")


_choice = partial(choice_field, style="tuple_or_note", note=_CLAUSE)


_reason = reason_text


def _entry(fields: dict[str, Any]) -> tuple[str, ...]:
    recorded_on = _required(fields, "recorded_on")
    party = _required(fields, "party")
    party_kind = _choice(fields, "party_kind", _KINDS)
    basis = _choice(fields, "basis", _BASES)
    if basis == "bidder_included":
        included_in = _choice(fields, "included_in", _INCLUDED_IN)
        experience_details = _text(fields, "experience_details")
        qualification_requirement = _text(fields, "qualification_requirement")
        appointment_details = _blank(fields, "appointment_details")
    else:
        included_in = _blank(fields, "included_in")
        experience_details = _blank(fields, "experience_details")
        qualification_requirement = _blank(fields, "qualification_requirement")
        appointment_details = _text(fields, "appointment_details")
    return (
        recorded_on,
        party,
        party_kind,
        basis,
        included_in,
        experience_details,
        qualification_requirement,
        appointment_details,
    )


def nominated_party_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    head = f"{row['reference']} {row['recorded_on']}"
    who = f"{row['party']} (nominated {row['party_kind']})"
    if row["basis"] == "bidder_included":
        return (
            f"{head} — {who}; included by the bidder in its "
            f"{row['included_in']}: {row['experience_details']}; "
            f"qualification requirement met: "
            f"{row['qualification_requirement']} ({_CLAUSE})"
        )
    return f"{head} — {who}; appointed by the Borrower: {row['appointment_details']} ({_CLAUSE})"


def _list_nominated_parties(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM nominated_parties WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_nominated_party(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM nominated_parties WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_nominated_party(self, entry_id), "nominated party")


_COLUMNS = (
    "recorded_on, party, party_kind, basis, included_in, "
    "experience_details, qualification_requirement, appointment_details"
)


def _create_nominated_party(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        values = _entry(fields)
        refuse_duplicate_reference(_list_nominated_parties(self, contract_id), reference)
        history = f"basis {values[3]}"
        cur = self.conn.execute(
            f"INSERT INTO nominated_parties (contract_id, reference, {_COLUMNS}, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, *values, history),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_nominated_party(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        values = _entry(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected nominated party (was basis {row['basis']}): {reason}").strip()
        assignments = ", ".join(f"{c.strip()}=?" for c in _COLUMNS.split(","))
        self.conn.execute(
            f"UPDATE nominated_parties SET {assignments}, history=? WHERE id=?",
            (*values, history, entry_id),
        )
        self.conn.commit()


def _set_nominated_party_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "nominated_parties", _get_nominated_party(self, entry_id), status, reason, "nominated party"
        )


def _nominated_party_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_nominated_parties(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "bidder_included": sum(1 for r in rows if r["basis"] == "bidder_included"),
        "borrower_appointed": sum(1 for r in rows if r["basis"] == "borrower_appointed"),
    }

"""PM decisions, delegation & communications register.

SPD GCC 4.1: except where otherwise specifically stated, the
Project Manager decides contractual matters between the Employer
and the Contractor in the role representing the Employer.
GCC 5.1: unless otherwise specified in the PCC, the Project
Manager may delegate any of his duties and responsibilities to
other people, except to the Adjudicator, after notifying the
Contractor, and may revoke any delegation after notifying the
Contractor.  GCC 6.1: communications between parties that are
referred to in the Conditions are effective only when in
writing; a notice is effective only when it is delivered.

Each entry is recorded with its reference, its kind chosen
explicitly (never defaulted), who it concerns, the subject,
whether it is in writing (chosen explicitly), and the sent
date.  Delivery is a recorded fact; a written entry is
effective from its delivered date, never its sent date, and an
entry that is not in writing is recorded but never effective.
A delegation names the PCC position and whether the delegate
is the Adjudicator, both chosen explicitly: delegation to the
Adjudicator and delegation the PCC prohibits are refused by
name.  A decision by a delegate must name a delegation that
was effective on the decision's sent date and not yet revoked
by a delivered revocation; otherwise it is refused by name and
nothing is stored.  A revocation names the delegation it
revokes and takes effect only when delivered.  Every step can
be withdrawn or corrected from the screen with a written
reason; history is kept.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, reason_field, required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import get_entry, insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = ("pm_decision", "delegation", "revocation", "notice")
WRITTEN = ("written", "not_written")
DECIDED_BY = ("project_manager", "delegate")
PCC_POSITIONS = ("pcc_allows_or_silent", "pcc_prohibits")
ADJUDICATOR = ("not_adjudicator", "is_adjudicator")


_required = partial(required_field, check_length=False)


_choice = partial(choice_field, style="tuple_slash_required")


_reason = reason_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "party_name",
    "subject",
    "written",
    "sent_date",
    "decided_by",
    "delegation_reference",
    "revokes_reference",
    "pcc_position",
    "delegate_is_adjudicator",
)


def _list_pm_communications(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "pm_communications", contract_id, "sent_date")


def _get_pm_communication(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "pm_communications", entry_id)


def _by_reference(rows: list[dict[str, Any]], reference: str) -> dict[str, Any] | None:
    return next((r for r in rows if identity_key(r["reference"]) == identity_key(reference)), None)


def _revoked_on(rows: list[dict[str, Any]], delegation: dict[str, Any]) -> date | None:
    """Delivered revocation date for a delegation, if one stands."""
    dates = [
        date.fromisoformat(r["delivered_date"])
        for r in rows
        if r["status"] == "standing"
        and r["kind"] == "revocation"
        and r["delivered_date"]
        and identity_key(r["revokes_reference"] or "") == identity_key(delegation["reference"])
    ]
    return min(dates) if dates else None


@archived_guard("contract", "create_pm_communication")
def _create_pm_communication(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        too_long = name_too_long("entry reference", reference)
        if too_long:
            raise ValueError(too_long)
        kind = _choice(fields, "kind", KINDS)
        party_name = _required(fields, "party_name")
        too_long = name_too_long("party name", party_name)
        if too_long:
            raise ValueError(too_long)
        subject = _required(fields, "subject")
        too_long = reason_too_long("subject", subject)
        if too_long:
            raise ValueError(too_long)
        written = _choice(fields, "written", WRITTEN)
        sent_date = field_date(fields, "sent_date", required=True)
        sent_date = present(sent_date, "sent_date")
        rows = self.list_pm_communications(contract_id)
        dup = _by_reference(rows, reference)
        if dup:
            raise ValueError(
                f"entry {reference} is the same document as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        decided_by = ""
        delegation_reference = ""
        revokes_reference = ""
        pcc_position = ""
        delegate_is_adjudicator = ""
        if kind == "delegation":
            pcc_position = _choice(fields, "pcc_position", PCC_POSITIONS)
            if pcc_position == "pcc_prohibits":
                raise ValueError(
                    "the PCC prohibits delegation, so this delegation"
                    " cannot be recorded as effective (GCC 5.1: unless"
                    " otherwise specified in the PCC) — refused, nothing stored"
                )
            delegate_is_adjudicator = _choice(fields, "delegate_is_adjudicator", ADJUDICATOR)
            if delegate_is_adjudicator == "is_adjudicator":
                raise ValueError(
                    "the Project Manager may delegate to other people,"
                    " except to the Adjudicator (GCC 5.1) — delegation"
                    " to the Adjudicator refused, nothing stored"
                )
        elif kind == "pm_decision":
            decided_by = _choice(fields, "decided_by", DECIDED_BY)
            if decided_by == "delegate":
                delegation_reference = _required(fields, "delegation_reference")
                delegation = _by_reference(rows, delegation_reference)
                if delegation is None or delegation["kind"] != "delegation":
                    raise ValueError(
                        f"delegation {delegation_reference} is not a recorded"
                        " delegation on this contract — a delegate decision"
                        " must name its delegation; refused, nothing stored"
                    )
                if delegation["status"] != "standing" or not delegation["delivered_date"]:
                    raise ValueError(
                        f"delegation {delegation['reference']} was not effective"
                        f" on {sent_date.isoformat()} (a communication is"
                        " effective only when in writing and delivered,"
                        " GCC 6.1) — delegate decision refused, nothing stored"
                    )
                effective = date.fromisoformat(delegation["delivered_date"])
                if sent_date < effective:
                    raise ValueError(
                        f"delegation {delegation['reference']} became effective"
                        f" {effective.isoformat()}, after this decision was sent"
                        f" {sent_date.isoformat()} — delegate decision refused,"
                        " nothing stored"
                    )
                revoked = _revoked_on(rows, delegation)
                if revoked is not None and sent_date >= revoked:
                    raise ValueError(
                        f"delegation {delegation['reference']} was revoked with"
                        f" effect {revoked.isoformat()}, before this decision was"
                        f" sent {sent_date.isoformat()} — delegate decision"
                        " refused, nothing stored"
                    )
                delegation_reference = delegation["reference"]
        elif kind == "revocation":
            revokes_reference = _required(fields, "revokes_reference")
            delegation = _by_reference(rows, revokes_reference)
            if delegation is None or delegation["kind"] != "delegation":
                raise ValueError(
                    f"{revokes_reference} is not a recorded delegation on this"
                    " contract — a revocation must name the delegation it"
                    " revokes (GCC 5.1); refused, nothing stored"
                )
            revokes_reference = delegation["reference"]
        history = f"{kind} sent {sent_date.isoformat()} ({written}): {subject}"
        return insert_entry(
            self.conn,
            "pm_communications",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                party_name,
                subject,
                written,
                sent_date.isoformat(),
                decided_by,
                delegation_reference,
                revokes_reference,
                pcc_position,
                delegate_is_adjudicator,
                history,
            ),
        )


def _standing_entry(self: Store, entry_id: int, verb: str) -> dict[str, Any]:
    row = self.get_pm_communication(entry_id)
    if not row:
        raise ValueError("entry not found — refused, nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"entry {row['reference']} is cancelled — restore it before {verb}; refused, nothing changed")
    return row


@archived_guard("pm_communication", "deliver_pm_communication")
def _deliver_pm_communication(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_entry(self, entry_id, "recording a delivery")
        if row["written"] != "written":
            raise ValueError(
                f"{row['reference']} is not in writing, so it is not effective"
                " however it was delivered (GCC 6.1: effective only when in"
                " writing) — delivery refused, nothing changed"
            )
        if row["delivered_date"]:
            raise ValueError(
                f"{row['reference']} was already delivered {row['delivered_date']}"
                " — withdraw that delivery with a written reason before"
                " recording another; refused, nothing changed"
            )
        delivered = field_date(fields, "delivered_date", required=True)
        delivered = present(delivered, "delivered")
        if delivered < date.fromisoformat(row["sent_date"]):
            raise ValueError(
                f"delivered {delivered.isoformat()} is before the sent date"
                f" {row['sent_date']} — refused, nothing changed"
            )
        history = f"{row['history']}; delivered {delivered.isoformat()}, effective that day (GCC 6.1)"
        update_entry(
            self.conn, "pm_communications", ("delivered_date", "history"), (delivered.isoformat(), history), entry_id
        )


@archived_guard("pm_communication", "withdraw_pm_communication_delivery")
def _withdraw_pm_communication_delivery(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_pm_communication(entry_id)
        if not row:
            raise ValueError("entry not found — refused, nothing changed")
        if not row["delivered_date"]:
            raise ValueError(
                f"entry {row['reference']} has no recorded delivery — nothing to withdraw, refused, nothing changed"
            )
        if row["kind"] == "delegation":
            dependent = next(
                (
                    r
                    for r in self.list_pm_communications(row["contract_id"])
                    if r["status"] == "standing"
                    and r["kind"] == "pm_decision"
                    and identity_key(r["delegation_reference"] or "") == identity_key(row["reference"])
                ),
                None,
            )
            if dependent:
                raise ValueError(
                    f"decision {dependent['reference']} stands on delegation"
                    f" {row['reference']} — withdraw or cancel that decision"
                    " first; delivery withdrawal refused, nothing changed"
                )
        reason = _reason(fields, "delivery withdrawal reason")
        history = f"{row['history']}; delivery {row['delivered_date']} withdrawn: {reason}"
        self.conn.execute(
            "UPDATE pm_communications SET delivered_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("pm_communication", "correct_pm_communication")
def _correct_pm_communication(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_pm_communication(entry_id)
        if not row:
            raise ValueError("entry not found — refused, nothing changed")
        party_name = _required(fields, "party_name")
        too_long = name_too_long("party name", party_name)
        if too_long:
            raise ValueError(too_long)
        subject = _required(fields, "subject")
        too_long = reason_too_long("subject", subject)
        if too_long:
            raise ValueError(too_long)
        reason = _reason(fields, "entry correction reason")
        history = (
            f"{row['history']}; party/subject corrected from"
            f" {row['party_name']!r} / {row['subject']!r} to"
            f" {party_name!r} / {subject!r}: {reason}"
        )
        update_entry(
            self.conn,
            "pm_communications",
            ("party_name", "subject", "history"),
            (party_name, subject, history),
            entry_id,
        )


@archived_guard("pm_communication", "set_pm_communication_status")
def _set_pm_communication_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_pm_communication(entry_id)
        if not row:
            raise ValueError("entry not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("a written reason is required to cancel or restore an entry — refused, nothing changed")
        too_long = reason_too_long("entry status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"entry {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"entry {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "pm_communications", ("status", "history"), (status, history), entry_id)


def _pm_communication_counts(self: Store, contract_id: int, as_of: date | None) -> dict[str, int]:
    """Standing entries; awaiting days judged only at as_of."""
    counts = {
        "standing": 0,
        "effective": 0,
        "awaiting_delivery": 0,
        "awaiting_days_max": 0,
        "not_written_not_effective": 0,
        "delegations_active": 0,
        "delegations_revoked": 0,
        "decisions_by_delegate": 0,
    }
    rows = self.list_pm_communications(contract_id)
    for row in rows:
        if row["status"] != "standing":
            continue
        counts["standing"] += 1
        if row["written"] != "written":
            counts["not_written_not_effective"] += 1
        elif row["delivered_date"]:
            counts["effective"] += 1
        else:
            counts["awaiting_delivery"] += 1
            if as_of is not None:
                waiting = (as_of - date.fromisoformat(row["sent_date"])).days
                counts["awaiting_days_max"] = max(counts["awaiting_days_max"], waiting, 0)
        if row["kind"] == "delegation" and row["delivered_date"]:
            if _revoked_on(rows, row) is not None:
                counts["delegations_revoked"] += 1
            else:
                counts["delegations_active"] += 1
        if row["kind"] == "pm_decision" and row["decided_by"] == "delegate":
            counts["decisions_by_delegate"] += 1
    return counts

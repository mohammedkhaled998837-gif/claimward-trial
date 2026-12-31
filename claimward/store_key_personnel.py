"""Key personnel and equipment register (SPD GCC 9.1-9.2).

The Contractor shall employ the Key Personnel and use the
Equipment identified in its Bid, to carry out the Works, or
other personnel and Equipment approved by the Project
Manager.  The Project Manager shall approve any proposed
replacement of Key Personnel and Equipment only if their
relevant qualifications or characteristics are substantially
equal to or better than those proposed in the Bid (GCC 9.1).

The Project Manager may require the Contractor to remove
(or cause to be removed) any person employed on the Site or
Works, including the Key Personnel, who persists in
misconduct or lack of care, carries out duties incompetently
or negligently, fails to comply with the Contract, persists
in conduct prejudicial to safety, health or the protection
of the environment, on reasonable evidence has engaged in
Fraud and Corruption, has been recruited from the
Employer's Personnel, or breaches the Code of Conduct for
Contractor's Personnel.  If appropriate, the Contractor
then promptly appoints a suitable replacement with
equivalent skills and experience (GCC 9.2).

Each entry records its kind and source chosen explicitly
(never defaulted): identified in the Bid, other personnel or
Equipment put to the Project Manager for approval, or a
proposed replacement naming who or what it replaces.  The
Project Manager's decision is a recorded fact; approving a
replacement whose qualifications are recorded as below
those proposed in the Bid is refused named, because GCC 9.1
allows approval only when they are substantially equal to
or better.  Removal is recorded with its GCC 9.2 ground
chosen explicitly and either a named replacement or an
explicit statement that a replacement is not appropriate;
equipment cannot be removed under GCC 9.2, which is about
persons.  How long a proposal has awaited a decision is
named only at a chosen as-of date.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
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

KINDS = {
    "key_personnel": "Key Personnel (GCC 9.1)",
    "equipment": "Equipment (GCC 9.1)",
    "other_personnel": "other personnel (GCC 9.1)",
}

SOURCES = {
    "bid": "identified in the Bid",
    "pm_approved_other": "other, for Project Manager approval",
    "replacement": "proposed replacement",
}

GROUNDS = {
    "misconduct": "(a) persists in misconduct or lack of care",
    "incompetent": "(b) carries out duties incompetently or negligently",
    "noncompliance": "(c) fails to comply with the Contract",
    "safety_health_environment": "(d) conduct prejudicial to safety, health or the environment",
    "fraud_corruption": "(e) Fraud and Corruption on reasonable evidence",
    "recruited_from_employer": "(f) recruited from the Employer's Personnel",
    "code_of_conduct": "(g) breaches the Code of Conduct",
}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "name",
    "role",
    "source",
    "replaces",
    "proposed_date",
)


def _list_key_personnel(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "key_personnel", contract_id, "proposed_date")


def _get_key_personnel(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "key_personnel", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_key_personnel(self, entry_id), "key personnel")


@archived_guard("contract", "create_key_personnel")
def _create_key_personnel(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        name = _required(fields, "name")
        role = _required(fields, "role")
        source = _choice(fields, "source", SOURCES)
        replaces = str(fields.get("replaces") or "").strip()
        if source == "replacement":
            replaces = _required(fields, "replaces")
        elif replaces:
            raise ValueError(
                "replaces names who a replacement replaces; it is only "
                "recorded for a proposed replacement — refused, nothing stored"
            )
        proposed = _date(fields, "proposed_date")
        refuse_duplicate_reference(_list_key_personnel(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "key_personnel",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                name,
                role,
                source,
                replaces or None,
                proposed,
                f"{kind} {name} ({role}), {source}"
                + (f" replacing {replaces}" if replaces else "")
                + f", proposed {proposed}",
            ),
        )


@archived_guard("key_personnel", "record_key_personnel_decision")
def _record_key_personnel_decision(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["decision"]:
            raise ValueError(
                f"entry {row['reference']} already has a Project Manager "
                f"decision ({row['decision']} on {row['decision_date']}); "
                "withdraw it with a reason before recording another — "
                "nothing changed"
            )
        decision = _choice(fields, "decision", {"approved": "approved", "rejected": "rejected"})
        qualifications = _choice(
            fields,
            "qualifications",
            {
                "equal_or_better": "substantially equal to or better",
                "below": "below those proposed in the Bid",
                "not_applicable": "not a replacement",
            },
        )
        if row["source"] == "replacement":
            if qualifications == "not_applicable":
                raise ValueError(
                    f"entry {row['reference']} is a proposed replacement; "
                    "record whether its qualifications or characteristics "
                    "are substantially equal to or better than those "
                    "proposed in the Bid, or below them (GCC 9.1) — "
                    "refused, nothing changed"
                )
            if decision == "approved" and qualifications == "below":
                raise ValueError(
                    f"entry {row['reference']} cannot be approved: GCC 9.1 "
                    "allows the Project Manager to approve a replacement "
                    "only if its qualifications or characteristics are "
                    "substantially equal to or better than those proposed "
                    "in the Bid, and these are recorded as below — "
                    "refused, nothing changed"
                )
        elif qualifications != "not_applicable":
            raise ValueError(
                f"entry {row['reference']} is not a replacement, so the "
                "qualifications judgement is not applicable — refused, "
                "nothing changed"
            )
        decided = _date(fields, "decision_date")
        if decided < row["proposed_date"]:
            raise ValueError(
                f"decision_date {decided} is before the proposed date "
                f"{row['proposed_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        history = (
            row["history"] + f"\nProject Manager {decision} {decided} (qualifications: {qualifications})"
        ).strip()
        update_entry(
            self.conn,
            "key_personnel",
            ("decision", "decision_date", "qualifications", "history"),
            (decision, decided, qualifications, history),
            entry_id,
        )


@archived_guard("key_personnel", "record_key_personnel_removal")
def _record_key_personnel_removal(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["kind"] == "equipment":
            raise ValueError(
                f"entry {row['reference']} is equipment; GCC 9.2 removal "
                "is of a person employed on the Site or Works — refused, "
                "nothing changed"
            )
        if row["decision"] != "approved":
            raise ValueError(
                f"entry {row['reference']} has no approved decision "
                "recorded, so the person is not employed under GCC 9.1 "
                "yet; removal is refused — nothing changed"
            )
        if row["removal_date"]:
            raise ValueError(
                f"entry {row['reference']} already removed on "
                f"{row['removal_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        ground = _choice(fields, "ground", GROUNDS)
        removed = _date(fields, "removal_date")
        if removed < row["decision_date"]:
            raise ValueError(
                f"removal_date {removed} is before the approval date "
                f"{row['decision_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        appropriate = _choice(
            fields,
            "replacement_appropriate",
            {"yes": "replacement appropriate", "no": "replacement not appropriate"},
        )
        replacement = str(fields.get("replacement") or "").strip()
        if appropriate == "yes":
            replacement = _required(fields, "replacement")
        elif replacement:
            raise ValueError(
                "a replacement is named but recorded as not appropriate; choose one — refused, nothing changed"
            )
        description = _required(fields, "description")
        history = (
            row["history"]
            + f"\nremoved {removed} under GCC 9.2 {GROUNDS[ground]}: {description}"
            + (f"; replacement {replacement}" if replacement else "; no replacement appropriate")
        ).strip()
        update_entry(
            self.conn,
            "key_personnel",
            ("removal_ground", "removal_date", "replacement", "history"),
            (ground, removed, replacement or None, history),
            entry_id,
        )


@archived_guard("key_personnel", "withdraw_key_personnel_fact")
def _withdraw_key_personnel_fact(self: Store, entry_id: int, fact: str, reason: str) -> None:
    with self.immediate():
        row = _get_key_personnel(self, entry_id)
        if not row:
            raise ValueError("key personnel entry not found — nothing changed")
        reason = _reason(reason)
        if fact == "decision":
            if not row["decision"]:
                raise ValueError(
                    f"entry {row['reference']} has no decision recorded; there is nothing to withdraw — nothing changed"
                )
            if row["removal_date"]:
                raise ValueError(
                    f"entry {row['reference']} has a removal recorded; "
                    "withdraw the removal before the decision — nothing changed"
                )
            history = (
                row["history"] + f"\ndecision withdrawn (was {row['decision']} on {row['decision_date']}): {reason}"
            ).strip()
            self.conn.execute(
                "UPDATE key_personnel SET decision=NULL, decision_date=NULL, qualifications=NULL, history=? WHERE id=?",
                (history, entry_id),
            )
        elif fact == "removal":
            if not row["removal_date"]:
                raise ValueError(
                    f"entry {row['reference']} has no removal recorded; there is nothing to withdraw — nothing changed"
                )
            history = (row["history"] + f"\nremoval withdrawn (was {row['removal_date']}): {reason}").strip()
            self.conn.execute(
                "UPDATE key_personnel SET removal_ground=NULL, removal_date=NULL,"
                " replacement=NULL, history=? WHERE id=?",
                (history, entry_id),
            )
        else:  # pragma: no cover - routes only pass known facts
            raise ValueError(f"unknown fact {fact} — nothing changed")
        self.conn.commit()


@archived_guard("key_personnel", "correct_key_personnel")
def _correct_key_personnel(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        name = _required(fields, "name")
        role = _required(fields, "role")
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected name/role (was {row['name']}: {row['role']}): {reason}").strip()
        self.conn.execute(
            "UPDATE key_personnel SET name=?, role=?, history=? WHERE id=?",
            (name, role, history, entry_id),
        )
        self.conn.commit()


@archived_guard("key_personnel", "set_key_personnel_status")
def _set_key_personnel_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "key_personnel", _get_key_personnel(self, entry_id), status, reason, "key personnel"
        )


def key_personnel_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one entry at the chosen as-of date."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["removal_date"]:
        replacement = f", replacement {row['replacement']}" if row["replacement"] else ", no replacement appropriate"
        return f"removed {row['removal_date']} under GCC 9.2 {GROUNDS[row['removal_ground']]}{replacement}"
    if row["decision"] == "approved":
        extra = ""
        if row["source"] == "replacement":
            extra = ", qualifications substantially equal to or better than the Bid (GCC 9.1)"
        return f"approved by the Project Manager {row['decision_date']}{extra}"
    if row["decision"] == "rejected":
        return f"rejected by the Project Manager {row['decision_date']} (GCC 9.1)"
    if as_of is None:
        return (
            f"awaiting Project Manager decision — proposed "
            f"{row['proposed_date']}; choose an as_of date to judge how "
            "long it has waited (GCC 9.1)"
        )
    days = (as_of - date.fromisoformat(row["proposed_date"])).days
    return f"awaiting Project Manager decision {days} days at {as_of.isoformat()} (GCC 9.1)"


def _key_personnel_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, int]:
    totals = {
        "standing": 0,
        "key_personnel": 0,
        "equipment": 0,
        "other_personnel": 0,
        "approved": 0,
        "rejected": 0,
        "awaiting_decision": 0,
        "removed": 0,
        "replacements": 0,
    }
    for row in _list_key_personnel(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        totals[row["kind"]] += 1
        if row["decision"] == "approved":
            totals["approved"] += 1
        elif row["decision"] == "rejected":
            totals["rejected"] += 1
        else:
            totals["awaiting_decision"] += 1
        if row["removal_date"]:
            totals["removed"] += 1
            if row["replacement"]:
                totals["replacements"] += 1
    return totals

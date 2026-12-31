"""Disorderly conduct prevention register (SPD GCC 9.4.5).

The Contractor shall at all times during the progress of the
Contract use its best endeavors to prevent any unlawful,
riotous or disorderly conduct or behavior by or amongst the
Contractor's Personnel (GCC 9.4.5).

Each entry is one prevention measure: the conduct type chosen
explicitly from the clause's three words (unlawful / riotous /
disorderly, never defaulted), the measure as typed, the
personnel group, the place, who is responsible, and the date
the measure took effect.  Review state is chosen explicitly:
reviewed carries a date and result, not yet reviewed carries
neither -- "at all times" states no review interval and none
is invented.  Incident state is chosen explicitly: none
recorded, or occurred with its date and description, so a
measure that failed is named rather than hidden.  Review and
incident dates cannot precede the effective date.  Correction
and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field, review_state_field
from .store_identity import identity_key, name_too_long
from .store_register import get_entry, insert_entry, list_entries, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

CONDUCT_TYPES = {
    "unlawful": "unlawful conduct",
    "riotous": "riotous conduct",
    "disorderly": "disorderly conduct",
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "conduct_type",
    "measure",
    "personnel_group",
    "place",
    "responsible",
    "effective_date",
    "review_state",
    "review_date",
    "review_result",
    "incident_state",
    "incident_date",
    "incident_description",
)


def _review(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str]:
    state = str(fields.get("review_state") or "").strip()
    return review_state_field(
        fields,
        effective_date,
        (
            f"review_state must be chosen explicitly as reviewed or "
            f"not_yet (got {state!r}); GCC 9.4.5 prevention is at all "
            "times and review is never assumed — refused, nothing stored"
        ),
    )


_date = partial(date_field, parser="iso")


def _incident(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str]:
    state = str(fields.get("incident_state") or "").strip()
    if state not in ("none", "occurred"):
        raise ValueError(
            f"incident_state must be chosen explicitly as none or occurred (got {state!r}) — refused, nothing stored"
        )
    incident_date = _date(fields, "incident_date", required=False)
    description = str(fields.get("incident_description") or "").strip()
    if state == "occurred" and (not incident_date or not description):
        raise ValueError(
            "incident occurred requires incident_date and incident_description together — refused, nothing stored"
        )
    if state == "none" and (incident_date or description):
        raise ValueError(
            "no incident recorded carries no incident_date or "
            "incident_description; name it occurred or clear both — "
            "refused, nothing stored"
        )
    if incident_date and incident_date < effective_date:
        raise ValueError(
            f"incident_date {incident_date} is before effective_date {effective_date} — refused, nothing stored"
        )
    too_long = name_too_long("incident_description", description) if description else None
    if too_long:
        raise ValueError(too_long)
    return state, incident_date, description


def disorderly_conduct_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = []
    if row["review_state"] == "reviewed":
        parts.append(f"reviewed {row['review_date']}: {row['review_result']}")
    else:
        parts.append(
            f"not yet reviewed since {row['effective_date']} — GCC 9.4.5 "
            "prevention is at all times; no review interval is stated "
            "in the clause"
        )
    if row["incident_state"] == "occurred":
        parts.append(f"incident occurred {row['incident_date']}: {row['incident_description']}")
    else:
        parts.append("no incident recorded")
    return "; ".join(parts)


def _list_disorderly_conduct(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "disorderly_conduct", contract_id, "reference")


def _get_disorderly_conduct(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "disorderly_conduct", entry_id)


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_disorderly_conduct(self, entry_id), "disorderly conduct")


@archived_guard("contract", "create_disorderly_conduct")
def _create_disorderly_conduct(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        conduct_type = str(fields.get("conduct_type") or "").strip()
        if conduct_type not in CONDUCT_TYPES:
            raise ValueError(
                f"conduct_type must be chosen explicitly as one of "
                f"{sorted(CONDUCT_TYPES)} (got {conduct_type!r}); the "
                "clause's three words are never guessed — refused, "
                "nothing stored"
            )
        measure = _required(fields, "measure")
        personnel_group = _required(fields, "personnel_group")
        place = _required(fields, "place")
        responsible = _required(fields, "responsible")
        effective_date = _date(fields, "effective_date", required=True)
        review_state, review_date, review_result = _review(fields, effective_date)
        incident_state, incident_date, incident_description = _incident(fields, effective_date)
        for row in _list_disorderly_conduct(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "disorderly_conduct",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                conduct_type,
                measure,
                personnel_group,
                place,
                responsible,
                effective_date,
                review_state,
                review_date,
                review_result,
                incident_state,
                incident_date,
                incident_description,
                f"{measure} ({conduct_type}, effective {effective_date})"
                + (f"; reviewed {review_date}: {review_result}" if review_date else "; not yet reviewed")
                + (f"; incident occurred {incident_date}" if incident_date else "; no incident recorded"),
            ),
        )


@archived_guard("disorderly_conduct", "correct_disorderly_conduct")
def _correct_disorderly_conduct(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        review_state, review_date, review_result = _review(fields, row["effective_date"])
        incident_state, incident_date, incident_description = _incident(fields, row["effective_date"])
        reason = _reason(str(fields.get("reason") or ""))
        was_review = (
            f"reviewed {row['review_date']}: {row['review_result']}" if row["review_date"] else "not yet reviewed"
        )
        was_incident = f"incident occurred {row['incident_date']}" if row["incident_date"] else "no incident recorded"
        history = (row["history"] + f"\ncorrected (was {was_review}; {was_incident}): {reason}").strip()
        self.conn.execute(
            "UPDATE disorderly_conduct SET review_state=?, review_date=?,"
            " review_result=?, incident_state=?, incident_date=?,"
            " incident_description=?, history=? WHERE id=?",
            (
                review_state,
                review_date,
                review_result,
                incident_state,
                incident_date,
                incident_description,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


@archived_guard("disorderly_conduct", "set_disorderly_conduct_status")
def _set_disorderly_conduct_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "disorderly_conduct",
            _get_disorderly_conduct(self, entry_id),
            status,
            reason,
            "disorderly conduct",
        )


def _disorderly_conduct_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_disorderly_conduct(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "unlawful": sum(1 for r in rows if r["conduct_type"] == "unlawful"),
        "riotous": sum(1 for r in rows if r["conduct_type"] == "riotous"),
        "disorderly": sum(1 for r in rows if r["conduct_type"] == "disorderly"),
        "reviewed": sum(1 for r in rows if r["review_state"] == "reviewed"),
        "not_reviewed": sum(1 for r in rows if r["review_state"] != "reviewed"),
        "no_incident": sum(1 for r in rows if r["incident_state"] == "none"),
        "incident_occurred": sum(1 for r in rows if r["incident_state"] == "occurred"),
    }

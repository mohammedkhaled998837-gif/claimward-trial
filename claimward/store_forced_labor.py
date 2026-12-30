"""Forced labor register (SPD GCC 9.4.14).

The Contractor, including its Subcontractors, shall not employ
or engage forced labor: work not voluntarily performed, exacted
under threat of force or penalty, including indentured or bonded
labor.  No persons shall be employed who have been subject to
trafficking, as the clause defines it (GCC 9.4.14).

Each entry is one engagement control: the employer chosen
explicitly (contractor / subcontractor, the clause covers both,
never defaulted), the work group, place and control measure as
typed, and its effective date.  Review state is chosen
explicitly: reviewed carries its date and outcome; not yet
reviewed carries neither and is named as such, because the
clause states no review interval and none is invented.
Incident state is chosen explicitly: none, or occurred with its
form chosen from the clause's two words (forced labor /
trafficking), date, description and action taken; an occurred
incident is named against GCC 9.4.14.  Correction of the review
state and cancel/restore need a written reason and history is
preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

EMPLOYERS = {
    "contractor": "contractor — المقاول",
    "subcontractor": "subcontractor — مقاول باطن",
}

INCIDENT_FORMS = {
    "forced_labor": "forced labor — عمالة قسرية",
    "trafficking": "trafficking in persons — اتجار بالأشخاص",
}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso", blank_is_invalid=True)


ENTRY_FIELDS = (
    "reference",
    "employer",
    "work_group",
    "place",
    "control_measure",
    "effective_date",
    "review_state",
    "review_date",
    "review_outcome",
    "incident_state",
    "incident_form",
    "incident_date",
    "incident_description",
    "incident_action",
)


def _review(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str]:
    state = str(fields.get("review_state") or "").strip()
    if state not in ("reviewed", "not_yet"):
        raise ValueError(
            f"review_state must be chosen explicitly as reviewed or "
            f"not_yet (got {state!r}); GCC 9.4.14 review is never "
            "assumed — refused, nothing stored"
        )
    review_date = str(fields.get("review_date") or "").strip()
    outcome = str(fields.get("review_outcome") or "").strip()
    if state == "not_yet" and (review_date or outcome):
        raise ValueError(
            "not yet reviewed carries no review_date or review_outcome; "
            "name it reviewed or clear both — refused, nothing stored"
        )
    if state == "reviewed":
        if not review_date or not outcome:
            raise ValueError("reviewed requires review_date and review_outcome together — refused, nothing stored")
        _date(fields, "review_date")
        if review_date < effective_date:
            raise ValueError(
                f"review_date {review_date} is before effective_date {effective_date} — refused, nothing stored"
            )
        too_long = name_too_long("review_outcome", outcome)
        if too_long:
            raise ValueError(too_long)
    return state, review_date, outcome


def _incident(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str, str, str]:
    state = str(fields.get("incident_state") or "").strip()
    if state not in ("none", "occurred"):
        raise ValueError(
            f"incident_state must be chosen explicitly as none or "
            f"occurred (got {state!r}); GCC 9.4.14 incidents are never "
            "assumed — refused, nothing stored"
        )
    form = str(fields.get("incident_form") or "").strip()
    when = str(fields.get("incident_date") or "").strip()
    description = str(fields.get("incident_description") or "").strip()
    action = str(fields.get("incident_action") or "").strip()
    if state == "none" and (form or when or description or action):
        raise ValueError(
            "no incident carries no incident_form, incident_date, "
            "incident_description or incident_action; name it occurred "
            "or clear all four — refused, nothing stored"
        )
    if state == "occurred":
        if form not in INCIDENT_FORMS:
            raise ValueError(
                f"incident_form must be chosen explicitly as one of "
                f"{sorted(INCIDENT_FORMS)} (got {form!r}); the clause's "
                "two words are never guessed — refused, nothing stored"
            )
        if not when or not description or not action:
            raise ValueError(
                "occurred requires incident_date, incident_description "
                "and incident_action together — refused, nothing stored"
            )
        _date(fields, "incident_date")
        if when < effective_date:
            raise ValueError(
                f"incident_date {when} is before effective_date {effective_date} — refused, nothing stored"
            )
        for name, value in (("incident_description", description), ("incident_action", action)):
            too_long = name_too_long(name, value)
            if too_long:
                raise ValueError(too_long)
    return state, form, when, description, action


def forced_labor_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    review = (
        f"reviewed {row['review_date']}: {row['review_outcome']}"
        if row["review_state"] == "reviewed"
        else "not yet reviewed — GCC 9.4.14 states no review interval"
    )
    if row["incident_state"] == "occurred":
        return (
            f"{review}; incident {INCIDENT_FORMS[row['incident_form']]} "
            f"{row['incident_date']} against GCC 9.4.14: "
            f"{row['incident_description']} — action: {row['incident_action']}"
        )
    return f"{review}; no incident recorded"


def _list_forced_labor(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM forced_labor WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_forced_labor(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM forced_labor WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_forced_labor(self, entry_id), "forced labor")


def _create_forced_labor(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        employer = str(fields.get("employer") or "").strip()
        if employer not in EMPLOYERS:
            raise ValueError(
                f"employer must be chosen explicitly as one of "
                f"{sorted(EMPLOYERS)} (got {employer!r}); GCC 9.4.14 "
                "covers the Contractor including its Subcontractors "
                "and is never guessed — refused, nothing stored"
            )
        work_group = _required(fields, "work_group")
        place = _required(fields, "place")
        control_measure = _required(fields, "control_measure")
        effective_date = _date(fields, "effective_date")
        review_state, review_date, review_outcome = _review(fields, effective_date)
        incident = _incident(fields, effective_date)
        for row in _list_forced_labor(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "forced_labor",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                employer,
                work_group,
                place,
                control_measure,
                effective_date,
                review_state,
                review_date,
                review_outcome,
                *incident,
                f"{work_group} ({employer}, {place})"
                + (
                    f"; reviewed {review_date}: {review_outcome}"
                    if review_state == "reviewed"
                    else "; not_yet reviewed"
                )
                + (f"; incident {incident[1]} {incident[2]}" if incident[0] == "occurred" else "; no incident"),
            ),
        )


def _correct_forced_labor(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        review_state, review_date, review_outcome = _review(fields, row["effective_date"])
        reason = _reason(str(fields.get("reason") or ""))
        was = (
            f"reviewed {row['review_date']}: {row['review_outcome']}"
            if row["review_state"] == "reviewed"
            else "not_yet reviewed"
        )
        history = (row["history"] + f"\ncorrected (was {was}): {reason}").strip()
        update_entry(
            self.conn,
            "forced_labor",
            ("review_state", "review_date", "review_outcome", "history"),
            (review_state, review_date, review_outcome, history),
            entry_id,
        )


def _set_forced_labor_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "forced_labor", _get_forced_labor(self, entry_id), status, reason, "forced labor")


def _forced_labor_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_forced_labor(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "reviewed": sum(1 for r in rows if r["review_state"] == "reviewed"),
        "not_yet": sum(1 for r in rows if r["review_state"] != "reviewed"),
        "incidents": sum(1 for r in rows if r["incident_state"] == "occurred"),
        "none": sum(1 for r in rows if r["incident_state"] != "occurred"),
        "contractor": sum(1 for r in rows if r["employer"] == "contractor"),
        "subcontractor": sum(1 for r in rows if r["employer"] == "subcontractor"),
    }

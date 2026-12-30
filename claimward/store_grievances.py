"""Contractor's Personnel grievance register (SPD GCC 9.4.19).

The Contractor shall have a grievance mechanism for
Contractor's Personnel, and where relevant the workers'
organizations stated in GCC Sub-Clause 9.4.17, to raise
workplace concerns.  The mechanism shall address concerns
promptly, using an understandable and transparent process that
provides timely feedback to those concerned in a language they
understand, without any retribution, and shall operate in an
independent and objective manner.  Personnel shall be informed
of the mechanism at the time of engagement, and of the
measures put in place to protect them against any reprisal for
its use.  The mechanism shall not impede access to other
judicial or administrative remedies, and may utilize existing
grievance mechanisms, supplemented as needed with
Contract-specific arrangements (GCC 9.4.19).

Each entry names who raised the concern (chosen explicitly,
never defaulted), the concern, the date raised, the language
feedback is given in as typed (no list invented), whether
personnel were informed at engagement (chosen explicitly; a
"no" is named against the clause, never filled), the mechanism
basis chosen explicitly, and the reprisal-protection measures.
A feedback date is optional: absent means awaiting feedback,
named as such -- "promptly" and "timely" carry no day count in
the clause and none is invented.  An outcome is required with
a feedback date and refused without one.  Correction and
cancel/restore need a written reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

RAISED_BY = {
    "contractor_personnel": "Contractor's Personnel — عمال المقاول",
    "workers_organization": "workers' organization (GCC 9.4.17) — منظمة عمال",
}

MECHANISM_BASES = {
    "contract_specific": "Contract-specific mechanism — آلية خاصة بالعقد",
    "existing": "existing grievance mechanism utilized — آلية موجودة مستخدمة",
    "existing_supplemented": (
        "existing mechanism supplemented with Contract-specific arrangements — آلية موجودة مكمّلة بترتيبات العقد"
    ),
}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "raised_by",
    "concern",
    "raised_date",
    "feedback_language",
    "informed_at_engagement",
    "mechanism_basis",
    "reprisal_protection",
    "feedback_date",
    "outcome",
)


def _feedback(fields: dict[str, Any], raised_date: str) -> tuple[str, str]:
    feedback_date = _date(fields, "feedback_date", required=False)
    outcome = str(fields.get("outcome") or "").strip()
    if outcome and not feedback_date:
        raise ValueError(
            "outcome named but no feedback_date: GCC 9.4.19 feedback is "
            "given to those concerned on a date, so an outcome without "
            "that date is refused — nothing stored"
        )
    if feedback_date and not outcome:
        raise ValueError(
            "outcome is required with a feedback_date: the feedback given "
            "under GCC 9.4.19 must say what was decided — refused, "
            "nothing stored"
        )
    if feedback_date and feedback_date < raised_date:
        raise ValueError(
            f"feedback_date {feedback_date} is before raised_date "
            f"{raised_date}; feedback cannot precede the concern — "
            "refused, nothing stored"
        )
    too_long = name_too_long("outcome", outcome) if outcome else None
    if too_long:
        raise ValueError(too_long)
    return feedback_date, outcome


def grievance_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = []
    if row["informed_at_engagement"] != "yes":
        parts.append("personnel not informed of the mechanism at engagement — GCC 9.4.19 requires it")
    if row["feedback_date"]:
        days = (date.fromisoformat(row["feedback_date"]) - date.fromisoformat(row["raised_date"])).days
        parts.append(
            f"feedback given {row['feedback_date']} ({days} days after "
            f"raising) in {row['feedback_language']}: {row['outcome']}"
        )
    else:
        parts.append(
            f"awaiting feedback in {row['feedback_language']} since "
            f"{row['raised_date']} — GCC 9.4.19 requires prompt, timely "
            "feedback; no day count is stated in the clause"
        )
    return "; ".join(parts)


def _list_grievances(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM grievances WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_grievance(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM grievances WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_grievance(self, entry_id), "grievance")


def _create_grievance(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        raised_by = str(fields.get("raised_by") or "").strip()
        if raised_by not in RAISED_BY:
            raise ValueError(
                f"raised_by must be chosen explicitly as one of "
                f"{sorted(RAISED_BY)} (got {raised_by!r}); who raised the "
                "concern is never guessed — refused, nothing stored"
            )
        concern = _required(fields, "concern")
        raised_date = _date(fields, "raised_date", required=True)
        feedback_language = _required(fields, "feedback_language")
        informed = str(fields.get("informed_at_engagement") or "").strip()
        if informed not in ("yes", "no"):
            raise ValueError(
                f"informed_at_engagement must be chosen explicitly as yes "
                f"or no (got {informed!r}); GCC 9.4.19 requires personnel "
                "be informed at engagement and it is never assumed — "
                "refused, nothing stored"
            )
        basis = str(fields.get("mechanism_basis") or "").strip()
        if basis not in MECHANISM_BASES:
            raise ValueError(
                f"mechanism_basis must be chosen explicitly as one of "
                f"{sorted(MECHANISM_BASES)} (got {basis!r}) — refused, "
                "nothing stored"
            )
        reprisal_protection = _required(fields, "reprisal_protection")
        feedback_date, outcome = _feedback(fields, raised_date)
        for row in _list_grievances(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "grievances",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                raised_by,
                concern,
                raised_date,
                feedback_language,
                informed,
                basis,
                reprisal_protection,
                feedback_date,
                outcome,
                f"{concern} ({raised_by}, raised {raised_date})"
                + (f"; feedback {feedback_date}: {outcome}" if feedback_date else "; awaiting feedback"),
            ),
        )


def _correct_grievance(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        feedback_date, outcome = _feedback(fields, row["raised_date"])
        reason = _reason(str(fields.get("reason") or ""))
        was = f"feedback {row['feedback_date']}: {row['outcome']}" if row["feedback_date"] else "awaiting feedback"
        history = (row["history"] + f"\ncorrected feedback (was {was}): {reason}").strip()
        update_entry(
            self.conn,
            "grievances",
            ("feedback_date", "outcome", "history"),
            (feedback_date, outcome, history),
            entry_id,
        )


def _set_grievance_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "grievances", _get_grievance(self, entry_id), status, reason, "grievance")


def _grievance_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_grievances(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "awaiting_feedback": sum(1 for r in rows if not r["feedback_date"]),
        "feedback_given": sum(1 for r in rows if r["feedback_date"]),
        "contractor_personnel": sum(1 for r in rows if r["raised_by"] == "contractor_personnel"),
        "workers_organization": sum(1 for r in rows if r["raised_by"] == "workers_organization"),
        "contract_specific": sum(1 for r in rows if r["mechanism_basis"] == "contract_specific"),
        "existing": sum(1 for r in rows if r["mechanism_basis"] == "existing"),
        "existing_supplemented": sum(1 for r in rows if r["mechanism_basis"] == "existing_supplemented"),
        "not_informed": sum(1 for r in rows if r["informed_at_engagement"] != "yes"),
    }

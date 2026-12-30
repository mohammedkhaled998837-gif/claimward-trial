"""Insect and pest nuisance register (SPD GCC 9.4.10).

The Contractor shall at all times take the necessary
precautions to protect the Contractor's Personnel employed on
the Site from insect and pest nuisance, and to reduce the
danger to their health.  The Contractor shall comply with all
the regulations of the local health authorities, including use
of appropriate insecticide (GCC 9.4.10).

Each entry is one precaution: the nuisance type chosen
explicitly (insect / pest, never defaulted), the precaution as
typed, the personnel group, the place, who is responsible, the
local health authority regulation as typed (no regulation is
invented), and the date the precaution took effect.  Review
state is chosen explicitly: reviewed carries a date and
result, not yet reviewed carries neither -- "at all times"
states no review interval and none is invented.  Insecticide
state is chosen explicitly: used carries the product as
labelled and its date, not used carries neither and is named
against the clause rather than hidden.  Review and
insecticide dates cannot precede the effective date.
Correction and cancel/restore need a written reason and
history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import date_field, reason_text, required_field, review_state_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

NUISANCE_TYPES = {
    "insect": "insect nuisance — إزعاج الحشرات",
    "pest": "pest nuisance — إزعاج الآفات",
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "nuisance_type",
    "precaution",
    "personnel_group",
    "place",
    "responsible",
    "health_regulation",
    "effective_date",
    "review_state",
    "review_date",
    "review_result",
    "insecticide_state",
    "insecticide_name",
    "insecticide_date",
)


def _review(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str]:
    state = str(fields.get("review_state") or "").strip()
    return review_state_field(
        fields,
        effective_date,
        (
            f"review_state must be chosen explicitly as reviewed or "
            f"not_yet (got {state!r}); GCC 9.4.10 precautions are at "
            "all times and review is never assumed — refused, nothing stored"
        ),
    )


_date = partial(date_field, parser="iso")


def _insecticide(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str]:
    state = str(fields.get("insecticide_state") or "").strip()
    if state not in ("used", "not_used"):
        raise ValueError(
            f"insecticide_state must be chosen explicitly as used or "
            f"not_used (got {state!r}); GCC 9.4.10 includes use of "
            "appropriate insecticide and use is never assumed — "
            "refused, nothing stored"
        )
    name = str(fields.get("insecticide_name") or "").strip()
    used_date = _date(fields, "insecticide_date", required=False)
    if state == "used" and (not name or not used_date):
        raise ValueError(
            "insecticide used requires insecticide_name as labelled "
            "and insecticide_date together — refused, nothing stored"
        )
    if state == "not_used" and (name or used_date):
        raise ValueError(
            "insecticide not used carries no insecticide_name or "
            "insecticide_date; name it used or clear both — refused, "
            "nothing stored"
        )
    if used_date and used_date < effective_date:
        raise ValueError(
            f"insecticide_date {used_date} is before effective_date {effective_date} — refused, nothing stored"
        )
    too_long = name_too_long("insecticide_name", name) if name else None
    if too_long:
        raise ValueError(too_long)
    return state, name, used_date


def pest_nuisance_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = []
    if row["review_state"] == "reviewed":
        parts.append(f"reviewed {row['review_date']}: {row['review_result']}")
    else:
        parts.append(
            f"not yet reviewed since {row['effective_date']} — GCC "
            "9.4.10 precautions are at all times; no review interval "
            "is stated in the clause"
        )
    if row["insecticide_state"] == "used":
        parts.append(f"insecticide used {row['insecticide_date']}: {row['insecticide_name']}")
    else:
        parts.append("insecticide not used — GCC 9.4.10 includes use of appropriate insecticide")
    return "; ".join(parts)


def _list_pest_nuisance(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM pest_nuisance WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_pest_nuisance(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM pest_nuisance WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_pest_nuisance(self, entry_id), "pest nuisance")


def _create_pest_nuisance(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        nuisance_type = str(fields.get("nuisance_type") or "").strip()
        if nuisance_type not in NUISANCE_TYPES:
            raise ValueError(
                f"nuisance_type must be chosen explicitly as one of "
                f"{sorted(NUISANCE_TYPES)} (got {nuisance_type!r}); the "
                "clause's two words are never guessed — refused, "
                "nothing stored"
            )
        precaution = _required(fields, "precaution")
        personnel_group = _required(fields, "personnel_group")
        place = _required(fields, "place")
        responsible = _required(fields, "responsible")
        health_regulation = _required(fields, "health_regulation")
        effective_date = _date(fields, "effective_date", required=True)
        review_state, review_date, review_result = _review(fields, effective_date)
        insecticide_state, insecticide_name, insecticide_date = _insecticide(fields, effective_date)
        for row in _list_pest_nuisance(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "pest_nuisance",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                nuisance_type,
                precaution,
                personnel_group,
                place,
                responsible,
                health_regulation,
                effective_date,
                review_state,
                review_date,
                review_result,
                insecticide_state,
                insecticide_name,
                insecticide_date,
                f"{precaution} ({nuisance_type}, effective {effective_date})"
                + (f"; reviewed {review_date}: {review_result}" if review_date else "; not yet reviewed")
                + (
                    f"; insecticide used {insecticide_date}: {insecticide_name}"
                    if insecticide_date
                    else "; insecticide not used"
                ),
            ),
        )


def _correct_pest_nuisance(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        review_state, review_date, review_result = _review(fields, row["effective_date"])
        insecticide_state, insecticide_name, insecticide_date = _insecticide(fields, row["effective_date"])
        reason = _reason(str(fields.get("reason") or ""))
        was_review = (
            f"reviewed {row['review_date']}: {row['review_result']}" if row["review_date"] else "not yet reviewed"
        )
        was_insecticide = (
            f"insecticide used {row['insecticide_date']}: {row['insecticide_name']}"
            if row["insecticide_date"]
            else "insecticide not used"
        )
        history = (row["history"] + f"\ncorrected (was {was_review}; {was_insecticide}): {reason}").strip()
        self.conn.execute(
            "UPDATE pest_nuisance SET review_state=?, review_date=?,"
            " review_result=?, insecticide_state=?, insecticide_name=?,"
            " insecticide_date=?, history=? WHERE id=?",
            (
                review_state,
                review_date,
                review_result,
                insecticide_state,
                insecticide_name,
                insecticide_date,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


def _set_pest_nuisance_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "pest_nuisance", _get_pest_nuisance(self, entry_id), status, reason, "pest nuisance"
        )


def _pest_nuisance_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_pest_nuisance(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "insect": sum(1 for r in rows if r["nuisance_type"] == "insect"),
        "pest": sum(1 for r in rows if r["nuisance_type"] == "pest"),
        "reviewed": sum(1 for r in rows if r["review_state"] == "reviewed"),
        "not_reviewed": sum(1 for r in rows if r["review_state"] != "reviewed"),
        "insecticide_used": sum(1 for r in rows if r["insecticide_state"] == "used"),
        "insecticide_not_used": sum(1 for r in rows if r["insecticide_state"] != "used"),
    }

"""Training of Contractor's Personnel register (SPD GCC 9.4.20).

The Contractor shall provide appropriate training to relevant
Contractor's Personnel on ES aspects of the Contract, including
appropriate sensitization on prohibition of SEA and SH, and
health and safety training referred to in GCC Sub-Clause 18.2.
As stated in the Specification or as instructed by the Project
Manager, the Contractor shall also allow appropriate
opportunities for the relevant Contractor's Personnel to be
trained on ES aspects of the Contract by the Employer's
Personnel.  The Contractor shall provide training on SEA and
SH, including its prevention, to any of its personnel who has
a role to supervise other Contractor's Personnel (GCC 9.4.20).

Each entry names its kind and audience chosen explicitly, never
defaulted.  SEA/SH supervisor training recorded for an audience
that does not supervise others is refused naming the clause.
Training by the Employer's Personnel requires its basis chosen
explicitly (stated in the Specification, or instructed by the
Project Manager) with that reference; a basis on any other kind
is refused.  A provided date is optional: absent means awaiting
provision, named as such -- the clause states no deadline and
none is invented.  An attendees count is required with a
provided date and refused without one.  Correction and
cancel/restore need a written reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

TRAINING_KINDS = {
    "es_aspects": (
        "ES aspects training incl. SEA/SH prohibition sensitization "
        "and GCC 18.2 health and safety training — تدريب الجوانب البيئية والاجتماعية"
    ),
    "sea_sh_supervisors": (
        "SEA and SH training including its prevention, for personnel who supervise others — تدريب SEA/SH للمشرفين"
    ),
    "employer_personnel": ("ES aspects training by the Employer's Personnel — تدريب بواسطة أفراد صاحب العمل"),
}

AUDIENCES = {
    "relevant_personnel": "relevant Contractor's Personnel — الأفراد المعنيون",
    "supervises_others": "personnel who supervise other Contractor's Personnel — من يشرفون على غيرهم",
}

BASES = {
    "specification": "as stated in the Specification — كما هو منصوص في المواصفات",
    "pm_instruction": "as instructed by the Project Manager — بتعليمات مدير المشروع",
}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "training_kind",
    "audience",
    "topic",
    "trainer",
    "scheduled_date",
    "basis",
    "basis_reference",
    "provided_date",
    "attendees",
)


def _provided(fields: dict[str, Any], scheduled_date: str) -> tuple[str, int]:
    provided_date = _date(fields, "provided_date", required=False)
    attendees_text = str(fields.get("attendees") or "").strip()
    if attendees_text and not provided_date:
        raise ValueError(
            "attendees named but no provided_date: GCC 9.4.20 training "
            "is provided on a date, so an attendees count without that "
            "date is refused — nothing stored"
        )
    if provided_date and not attendees_text:
        raise ValueError(
            "attendees is required with a provided_date: who was trained "
            "under GCC 9.4.20 must be counted, not assumed — refused, "
            "nothing stored"
        )
    if provided_date and provided_date < scheduled_date:
        raise ValueError(
            f"provided_date {provided_date} is before scheduled_date "
            f"{scheduled_date}; training cannot be provided before it "
            "is scheduled — refused, nothing stored"
        )
    attendees = 0
    if attendees_text:
        if not attendees_text.isdigit() or int(attendees_text) <= 0:
            raise ValueError(
                f"attendees {attendees_text!r} is not a positive whole "
                "number of personnel trained — refused, nothing stored"
            )
        attendees = int(attendees_text)
    return provided_date, attendees


def personnel_training_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    kind = TRAINING_KINDS.get(row["training_kind"], row["training_kind"])
    if row["provided_date"]:
        return f"{kind}: provided {row['provided_date']} by {row['trainer']} to {row['attendees']} personnel"
    return (
        f"{kind}: awaiting provision, scheduled {row['scheduled_date']} "
        f"with {row['trainer']} — GCC 9.4.20 requires the training; "
        "no deadline is stated in the clause"
    )


def _list_personnel_training(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM personnel_training WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_personnel_training(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM personnel_training WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_personnel_training(self, entry_id), "personnel training")


def _create_personnel_training(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = str(fields.get("training_kind") or "").strip()
        if kind not in TRAINING_KINDS:
            raise ValueError(
                f"training_kind must be chosen explicitly as one of "
                f"{sorted(TRAINING_KINDS)} (got {kind!r}); which GCC 9.4.20 "
                "training this is is never guessed — refused, nothing stored"
            )
        audience = str(fields.get("audience") or "").strip()
        if audience not in AUDIENCES:
            raise ValueError(
                f"audience must be chosen explicitly as one of "
                f"{sorted(AUDIENCES)} (got {audience!r}) — refused, nothing stored"
            )
        if kind == "sea_sh_supervisors" and audience != "supervises_others":
            raise ValueError(
                "GCC 9.4.20 SEA and SH training including its prevention "
                "is for personnel who has a role to supervise other "
                "Contractor's Personnel; recording it for an audience "
                "that does not supervise others is refused — nothing stored"
            )
        topic = _required(fields, "topic")
        trainer = _required(fields, "trainer")
        scheduled_date = _date(fields, "scheduled_date", required=True)
        basis = str(fields.get("basis") or "").strip()
        basis_reference = str(fields.get("basis_reference") or "").strip()
        if kind == "employer_personnel":
            if basis not in BASES:
                raise ValueError(
                    f"basis must be chosen explicitly as one of {sorted(BASES)} "
                    f"(got {basis!r}): GCC 9.4.20 training by the Employer's "
                    "Personnel is as stated in the Specification or as "
                    "instructed by the Project Manager — refused, nothing stored"
                )
            if not basis_reference:
                raise ValueError(
                    "basis_reference is required with the basis: name the "
                    "Specification statement or Project Manager instruction "
                    "— refused, nothing stored"
                )
            too_long = name_too_long("basis_reference", basis_reference)
            if too_long:
                raise ValueError(too_long)
        elif basis or basis_reference:
            raise ValueError(
                "basis/basis_reference named but this is not training by "
                "the Employer's Personnel; GCC 9.4.20 states that basis "
                "only for that kind — refused, nothing stored"
            )
        provided_date, attendees = _provided(fields, scheduled_date)
        for row in _list_personnel_training(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "personnel_training",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                audience,
                topic,
                trainer,
                scheduled_date,
                basis,
                basis_reference,
                provided_date,
                attendees,
                f"{topic} ({kind}, scheduled {scheduled_date})"
                + (f"; provided {provided_date} to {attendees}" if provided_date else "; awaiting provision"),
            ),
        )


def _correct_personnel_training(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        provided_date, attendees = _provided(fields, row["scheduled_date"])
        reason = _reason(str(fields.get("reason") or ""))
        was = f"provided {row['provided_date']} to {row['attendees']}" if row["provided_date"] else "awaiting provision"
        history = (row["history"] + f"\ncorrected provision (was {was}): {reason}").strip()
        update_entry(
            self.conn,
            "personnel_training",
            ("provided_date", "attendees", "history"),
            (provided_date, attendees, history),
            entry_id,
        )


def _set_personnel_training_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "personnel_training",
            _get_personnel_training(self, entry_id),
            status,
            reason,
            "personnel training",
        )


def _personnel_training_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_personnel_training(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "provided": sum(1 for r in rows if r["provided_date"]),
        "awaiting": sum(1 for r in rows if not r["provided_date"]),
        "attendees": sum(int(r["attendees"]) for r in rows if r["provided_date"]),
        "es_aspects": sum(1 for r in rows if r["training_kind"] == "es_aspects"),
        "sea_sh_supervisors": sum(1 for r in rows if r["training_kind"] == "sea_sh_supervisors"),
        "employer_personnel": sum(1 for r in rows if r["training_kind"] == "employer_personnel"),
    }

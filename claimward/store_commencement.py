"""Commencement and approved Program register (SPD GCC 16.1).

The Contractor may commence execution of the Works on the Start
Date and shall carry out the Works in accordance with the
Program submitted by the Contractor, as updated with the
approval of the Project Manager, and complete them by the
Intended Completion Date (GCC 16.1).

Each entry names a section, its Start Date and Intended
Completion Date as typed, and the Program reference with its
submitted date.  The Program state is chosen explicitly --
submitted (awaiting the Project Manager's approval), approved,
or updated and approved -- with an approval reference and date
required when approved and refused while merely submitted.
Commencement is chosen explicitly too: commenced with its date,
which may not be before the Start Date, or not commenced, with
no date.  Commencing after the Start Date is named with its day
count; GCC 16.1 sets no latest commencement day, so no breach
is invented.  Correction and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .store_fields import reason_text, required_field
from .store_identity import identity_key, name_too_long
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

PROGRAM_STATES = {
    "submitted": "Program submitted, awaiting PM approval — البرنامج اتقدم ومستني اعتماد مدير المشروع",
    "approved": "Program approved by the Project Manager — البرنامج معتمد من مدير المشروع",
    "updated_approved": "Program updated with PM approval — البرنامج محدّث باعتماد مدير المشروع",
}

COMMENCEMENTS = {
    "not_commenced": "not commenced yet — لسه مابدأش التنفيذ",
    "commenced": "commenced — بدأ التنفيذ",
}


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "section",
    "start_date",
    "intended_completion_date",
    "program_reference",
    "program_submitted_date",
    "program_state",
    "approval_reference",
    "approval_date",
    "commencement",
    "commenced_date",
)


def _day(fields: dict[str, Any], name: str) -> str:
    return parse_date(_required(fields, name), name)


def _program(fields: dict[str, Any], submitted_date: str) -> tuple[str, str, str]:
    state = str(fields.get("program_state") or "").strip()
    if state not in PROGRAM_STATES:
        raise ValueError(
            f"program_state must be chosen explicitly as one of "
            f"{sorted(PROGRAM_STATES)} (got {state!r}); whether the "
            "Program is approved is never guessed — refused, "
            "nothing stored"
        )
    reference = str(fields.get("approval_reference") or "").strip()
    raw_date = str(fields.get("approval_date") or "").strip()
    if state == "submitted" and (reference or raw_date):
        raise ValueError(
            "approval_reference/approval_date named but the Program "
            "is only submitted; GCC 16.1 approval is a recorded "
            "fact, not an expectation — refused, nothing stored"
        )
    if state != "submitted" and not reference:
        raise ValueError(
            "approval_reference is required: an approved Program "
            "must name the Project Manager's approval — refused, "
            "nothing stored"
        )
    if state != "submitted" and not raw_date:
        raise ValueError(
            "approval_date is required: an approved Program must "
            "name when the Project Manager approved it — refused, "
            "nothing stored"
        )
    approval_date = parse_date(raw_date, "approval_date") if raw_date else ""
    if approval_date and approval_date < submitted_date:
        raise ValueError(
            f"approval_date {approval_date} is before the Program "
            f"submitted date {submitted_date} — refused, nothing stored"
        )
    too_long = name_too_long("approval_reference", reference) if reference else None
    if too_long:
        raise ValueError(too_long)
    return state, reference, approval_date


def _commencement(fields: dict[str, Any], start_date: str) -> tuple[str, str]:
    commencement = str(fields.get("commencement") or "").strip()
    if commencement not in COMMENCEMENTS:
        raise ValueError(
            f"commencement must be chosen explicitly as one of "
            f"{sorted(COMMENCEMENTS)} (got {commencement!r}); whether "
            "execution commenced is never guessed — refused, "
            "nothing stored"
        )
    raw_date = str(fields.get("commenced_date") or "").strip()
    if commencement == "not_commenced" and raw_date:
        raise ValueError(
            f"commenced_date {raw_date} named but commencement is recorded as not commenced — refused, nothing stored"
        )
    if commencement == "commenced" and not raw_date:
        raise ValueError(
            "commenced_date is required: a commenced entry must "
            "name the day execution commenced — refused, nothing stored"
        )
    commenced_date = parse_date(raw_date, "commenced_date") if raw_date else ""
    if commenced_date and commenced_date < start_date:
        raise ValueError(
            f"commenced_date {commenced_date} is before the Start "
            f"Date {start_date}; GCC 16.1 permits commencement on "
            "the Start Date — refused, nothing stored"
        )
    return commencement, commenced_date


def commencement_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    label = f"{row['section']} (Start Date {row['start_date']})"
    if row["program_state"] == "submitted":
        program = (
            f"Program {row['program_reference']} submitted "
            f"{row['program_submitted_date']}, awaiting the Project "
            "Manager's approval — GCC 16.1"
        )
    else:
        program = (
            f"Program {row['program_reference']} "
            f"{'updated with' if row['program_state'] == 'updated_approved' else 'with'} "
            f"PM approval {row['approval_reference']} "
            f"{row['approval_date']} — GCC 16.1"
        )
    if row["commencement"] != "commenced":
        return f"{label}: {program}; not commenced yet"
    days = (date.fromisoformat(row["commenced_date"]) - date.fromisoformat(row["start_date"])).days
    when = "on the Start Date" if days == 0 else f"{days} days after the Start Date"
    return (
        f"{label}: {program}; commenced {row['commenced_date']}, "
        f"{when}; complete by the Intended Completion Date "
        f"{row['intended_completion_date']} — GCC 16.1"
    )


def _list_commencement(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM commencement_entries WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_commencement(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM commencement_entries WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_commencement(self, entry_id), "commencement")


def _create_commencement(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        section = _required(fields, "section")
        start_date = _day(fields, "start_date")
        intended = _day(fields, "intended_completion_date")
        if intended <= start_date:
            raise ValueError(
                f"intended_completion_date {intended} is not after "
                f"the Start Date {start_date}; GCC 16.1 completes "
                "the Works by the Intended Completion Date — "
                "refused, nothing stored"
            )
        program_reference = _required(fields, "program_reference")
        submitted_date = _day(fields, "program_submitted_date")
        state, approval_reference, approval_date = _program(fields, submitted_date)
        commencement, commenced_date = _commencement(fields, start_date)
        for row in _list_commencement(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "commencement_entries",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                section,
                start_date,
                intended,
                program_reference,
                submitted_date,
                state,
                approval_reference,
                approval_date,
                commencement,
                commenced_date,
                f"{section} start {start_date} intended {intended}, "
                f"Program {program_reference} {state}, {commencement} "
                f"{commenced_date}".strip(),
            ),
        )


def _correct_commencement(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        state, approval_reference, approval_date = _program(fields, row["program_submitted_date"])
        commencement, commenced_date = _commencement(fields, row["start_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected (was {row['program_state']} "
            f"{row['approval_reference']!r} {row['approval_date']!r}, "
            f"{row['commencement']} {row['commenced_date']!r}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "commencement_entries",
            ("program_state", "approval_reference", "approval_date", "commencement", "commenced_date", "history"),
            (state, approval_reference, approval_date, commencement, commenced_date, history),
            entry_id,
        )


def _set_commencement_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "commencement_entries", _get_commencement(self, entry_id), status, reason, "commencement"
        )


def _commencement_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_commencement(self, contract_id) if r["status"] == "standing"]
    commenced = [r for r in rows if r["commencement"] == "commenced"]
    return {
        "standing": len(rows),
        "commenced": len(commenced),
        "not_commenced": len(rows) - len(commenced),
        "program_approved": sum(1 for r in rows if r["program_state"] != "submitted"),
        "awaiting_approval": sum(1 for r in rows if r["program_state"] == "submitted"),
        "on_start_date": sum(1 for r in commenced if r["commenced_date"] == r["start_date"]),
        "after_start_date": sum(1 for r in commenced if r["commenced_date"] > r["start_date"]),
    }

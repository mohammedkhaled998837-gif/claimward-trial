"""Other contractors & site sharing register (SPD GCC 8.1-8.2).

The Contractor shall cooperate and share the Site with other
contractors, public authorities, utilities and the Employer
between the dates given in the Schedule of Other Contractors
referred to in the PCC, and provide facilities and services
for them as described in the Schedule; the Employer may modify
the Schedule and shall notify the Contractor (GCC 8.1).  The
Contractor shall also, as stated in the Specification or as
instructed by the Project Manager, cooperate with and allow
appropriate opportunities for the Employer's or any other
personnel notified to the Contractor to conduct any
environmental and social assessment (GCC 8.2).

Each entry records who shares the site, the kind and source
chosen explicitly (never defaulted), the schedule dates as
stated, and the facilities/services owed exactly as written.
Sharing started/finished and schedule modifications with
their notification date are recorded facts: a late start or a
finish past the schedule end is named by its days, not
refused; awaiting-start and upcoming judgements are made
only at a chosen as-of date.  Schedule days are inclusive.
Withdrawing a modification restores the previous schedule,
and a start cannot be withdrawn while a finish stands.
"""

from __future__ import annotations

from datetime import date
from itertools import combinations
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "other_contractor": "other contractor",
    "public_authority": "public authority",
    "utility": "utility",
    "employer": "Employer",
    "es_assessment": "environmental/social assessment",
}

SOURCES = {
    "schedule": "Schedule of Other Contractors (PCC)",
    "specification": "Specification",
    "pm_instruction": "PM instruction",
}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "party",
    "source",
    "schedule_start",
    "schedule_end",
    "original_start",
    "original_end",
    "facilities",
)


def _list_other_contractors(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "other_contractors", contract_id, "schedule_start")


def _get_other_contractor(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "other_contractors", entry_id)


@archived_guard("contract", "create_other_contractor")
def _create_other_contractor(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        party = _required(fields, "party")
        source = _choice(fields, "source", SOURCES)
        start = _date(fields, "schedule_start")
        end = _date(fields, "schedule_end")
        if end < start:
            raise ValueError(f"schedule_end {end} is before schedule_start {start} — refused, nothing stored")
        facilities = _required(fields, "facilities")
        for row in _list_other_contractors(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "other_contractors",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                party,
                source,
                start,
                end,
                start,
                end,
                facilities,
                f"{kind} {party} ({source}) schedule {start} to {end}: {facilities}",
            ),
        )


@archived_guard("other_contractor", "record_other_contractor_start")
def _record_other_contractor_start(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_other_contractor(self, entry_id), "other-contractor")
        if row["started_date"]:
            raise ValueError(
                f"entry {row['reference']} already has sharing started on "
                f"{row['started_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        started = _date(fields, "started_date")
        delta = (date.fromisoformat(started) - date.fromisoformat(row["schedule_start"])).days
        if delta > 0:
            note = f", {delta} days late"
        elif delta < 0:
            note = f", {-delta} days early"
        else:
            note = ", on the schedule start"
        history = (row["history"] + f"\nsharing started {started}{note}").strip()
        update_entry(self.conn, "other_contractors", ("started_date", "history"), (started, history), entry_id)


@archived_guard("other_contractor", "record_other_contractor_finish")
def _record_other_contractor_finish(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_other_contractor(self, entry_id), "other-contractor")
        if not row["started_date"]:
            raise ValueError(
                f"entry {row['reference']} has no sharing started date "
                "recorded; record the start before the finish — refused, "
                "nothing changed"
            )
        if row["finished_date"]:
            raise ValueError(
                f"entry {row['reference']} already has sharing finished on "
                f"{row['finished_date']}; withdraw it with a reason before "
                "recording another — nothing changed"
            )
        finished = _date(fields, "finished_date")
        if finished < row["started_date"]:
            raise ValueError(
                f"finished_date {finished} is before the started date "
                f"{row['started_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        delta = (date.fromisoformat(finished) - date.fromisoformat(row["schedule_end"])).days
        if delta > 0:
            note = f", {delta} days past the schedule end"
        elif delta < 0:
            note = f", {-delta} days before the schedule end"
        else:
            note = ", on the schedule end"
        history = (row["history"] + f"\nsharing finished {finished}{note}").strip()
        update_entry(self.conn, "other_contractors", ("finished_date", "history"), (finished, history), entry_id)


@archived_guard("other_contractor", "record_other_contractor_modification")
def _record_other_contractor_modification(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_other_contractor(self, entry_id), "other-contractor")
        if row["finished_date"]:
            raise ValueError(
                f"entry {row['reference']} has sharing finished on "
                f"{row['finished_date']}; a schedule modification after "
                "the finish is refused — nothing changed"
            )
        notified = _date(fields, "notified_date")
        new_start = _date(fields, "new_start")
        new_end = _date(fields, "new_end")
        if new_end < new_start:
            raise ValueError(f"new_end {new_end} is before new_start {new_start} — refused, nothing changed")
        description = _required(fields, "description")
        history = (
            row["history"] + f"\nschedule modified, notified {notified}: {row['schedule_start']} to "
            f"{row['schedule_end']} becomes {new_start} to {new_end} — {description}"
        ).strip()
        self.conn.execute(
            "UPDATE other_contractors SET schedule_start=?, schedule_end=?,"
            " prev_start=?, prev_end=?, modification_notified=?,"
            " modifications=modifications+1, history=? WHERE id=?",
            (
                new_start,
                new_end,
                row["schedule_start"],
                row["schedule_end"],
                notified,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


@archived_guard("other_contractor", "withdraw_other_contractor_fact")
def _withdraw_other_contractor_fact(self: Store, entry_id: int, fact: str, reason: str) -> None:
    with self.immediate():
        row = _get_other_contractor(self, entry_id)
        if not row:
            raise ValueError("other-contractor entry not found — nothing changed")
        reason = _reason(reason)
        if fact == "start":
            if not row["started_date"]:
                raise ValueError(
                    f"entry {row['reference']} has no sharing started date; "
                    "there is nothing to withdraw — nothing changed"
                )
            if row["finished_date"]:
                raise ValueError(
                    f"entry {row['reference']} has a sharing finish recorded; "
                    "withdraw the finish before the start — nothing changed"
                )
            history = (row["history"] + f"\nsharing start withdrawn (was {row['started_date']}): {reason}").strip()
            self.conn.execute(
                "UPDATE other_contractors SET started_date=NULL, history=? WHERE id=?",
                (history, entry_id),
            )
        elif fact == "finish":
            if not row["finished_date"]:
                raise ValueError(
                    f"entry {row['reference']} has no sharing finished date; "
                    "there is nothing to withdraw — nothing changed"
                )
            history = (row["history"] + f"\nsharing finish withdrawn (was {row['finished_date']}): {reason}").strip()
            self.conn.execute(
                "UPDATE other_contractors SET finished_date=NULL, history=? WHERE id=?",
                (history, entry_id),
            )
        elif fact == "modification":
            if not row["prev_start"]:
                raise ValueError(
                    f"entry {row['reference']} has no schedule modification; "
                    "there is nothing to withdraw — nothing changed"
                )
            history = (
                row["history"] + f"\nschedule modification withdrawn (was {row['schedule_start']} to "
                f"{row['schedule_end']}, notified {row['modification_notified']}): {reason}; "
                f"schedule restored to {row['prev_start']} to {row['prev_end']}"
            ).strip()
            self.conn.execute(
                "UPDATE other_contractors SET schedule_start=?, schedule_end=?,"
                " prev_start=NULL, prev_end=NULL, modification_notified=NULL,"
                " modifications=modifications-1, history=? WHERE id=?",
                (row["prev_start"], row["prev_end"], history, entry_id),
            )
        else:  # pragma: no cover - routes only pass known facts
            raise ValueError(f"unknown fact {fact} — nothing changed")
        self.conn.commit()


@archived_guard("other_contractor", "correct_other_contractor")
def _correct_other_contractor(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_other_contractor(self, entry_id), "other-contractor")
        party = _required(fields, "party")
        facilities = _required(fields, "facilities")
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected party/facilities (was {row['party']}: {row['facilities']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE other_contractors SET party=?, facilities=?, history=? WHERE id=?",
            (party, facilities, history, entry_id),
        )
        self.conn.commit()


@archived_guard("other_contractor", "set_other_contractor_status")
def _set_other_contractor_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "other_contractors", _get_other_contractor(self, entry_id), status, reason, "other-contractor"
        )


def schedule_days(row: dict[str, Any]) -> int:
    """Inclusive days of the current schedule window."""
    start = date.fromisoformat(row["schedule_start"])
    end = date.fromisoformat(row["schedule_end"])
    return (end - start).days + 1


def overlap_days(first: dict[str, Any], second: dict[str, Any]) -> int:
    """Inclusive days both schedule windows share, 0 if disjoint."""
    start = max(date.fromisoformat(first["schedule_start"]), date.fromisoformat(second["schedule_start"]))
    end = min(date.fromisoformat(first["schedule_end"]), date.fromisoformat(second["schedule_end"]))
    return max(0, (end - start).days + 1)


def other_contractor_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one entry at the chosen as-of date."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    start = date.fromisoformat(row["schedule_start"])
    end = date.fromisoformat(row["schedule_end"])
    window = f"schedule {row['schedule_start']} to {row['schedule_end']} ({schedule_days(row)} days)"
    if row["finished_date"]:
        finished = date.fromisoformat(row["finished_date"])
        delta = (finished - end).days
        note = f", {delta} days past the schedule end" if delta > 0 else ""
        return f"sharing finished {row['finished_date']}{note} — {window} (GCC 8.1)"
    if row["started_date"]:
        started = date.fromisoformat(row["started_date"])
        delta = (started - start).days
        note = f", {delta} days late" if delta > 0 else ""
        if as_of is not None and as_of > end:
            return (
                f"sharing started {row['started_date']}{note}, still on site "
                f"{(as_of - end).days} days past the schedule end at "
                f"{as_of.isoformat()} — {window} (GCC 8.1)"
            )
        return f"sharing started {row['started_date']}{note} — {window} (GCC 8.1)"
    if as_of is None:
        return f"sharing not started yet — {window}; choose an as_of date to judge awaiting start or upcoming (GCC 8.1)"
    if as_of < start:
        return f"upcoming — schedule starts in {(start - as_of).days} days at {as_of.isoformat()} — {window} (GCC 8.1)"
    if as_of > end:
        return (
            f"sharing never started — schedule ended {(as_of - end).days} "
            f"days ago at {as_of.isoformat()} — {window} (GCC 8.1)"
        )
    return (
        f"awaiting sharing start — schedule began {(as_of - start).days} "
        f"days ago at {as_of.isoformat()} — {window} (GCC 8.1)"
    )


def _other_contractor_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, int]:
    totals = {
        "standing": 0,
        "started": 0,
        "finished": 0,
        "late_start": 0,
        "overrun": 0,
        "modifications": 0,
        "awaiting_start": 0,
        "upcoming": 0,
        "overlapping_pairs": 0,
        "overlap_days": 0,
    }
    rows = [r for r in _list_other_contractors(self, contract_id) if r["status"] == "standing"]
    judged = date.fromisoformat(as_of) if as_of else None
    for row in rows:
        totals["standing"] += 1
        totals["modifications"] += int(row["modifications"])
        if row["started_date"]:
            totals["started"] += 1
            if row["started_date"] > row["schedule_start"]:
                totals["late_start"] += 1
        elif judged is not None:
            if judged < date.fromisoformat(row["schedule_start"]):
                totals["upcoming"] += 1
            elif judged <= date.fromisoformat(row["schedule_end"]):
                totals["awaiting_start"] += 1
        if row["finished_date"]:
            totals["finished"] += 1
            if row["finished_date"] > row["schedule_end"]:
                totals["overrun"] += 1
    for first, second in combinations(rows, 2):
        days = overlap_days(first, second)
        if days:
            totals["overlapping_pairs"] += 1
            totals["overlap_days"] += days
    return totals

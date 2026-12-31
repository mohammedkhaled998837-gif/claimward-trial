"""Termination register (SPD GCC 61).

The Employer or the Contractor may terminate the Contract
if the other party causes a fundamental breach (GCC 61.1);
GCC 61.2 lists fundamental breaches (a)-(h), including
(h) fraud and corruption, where the Employer may, after
fourteen (14) days written notice, terminate and expel the
Contractor.  Notwithstanding the above, the Employer may
terminate for convenience (GCC 61.3).  If the Contract is
terminated, the Contractor shall stop work immediately,
make the Site safe and secure, and leave the Site as soon
as reasonably possible (GCC 61.4).  A breach notice for a
cause other than those listed goes to the Project Manager,
who decides whether the breach is fundamental (GCC 61.5).

Each entry records one termination notice: who gives it,
on what ground -- a listed fundamental breach named by its
GCC 61.2 letter, another breach for the PM to decide, or
Employer convenience -- every choice explicit, never
defaulted.  Convenience by the Contractor is refused by
name.  The PM decision, the termination itself, and the
GCC 61.4 duties are recorded as facts when they happen,
each withdrawable with a written reason.  No notice period
is invented except the fourteen days GCC 61.2(h) states.
"""

from __future__ import annotations

from datetime import date, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_identity import identity_key
from .store_register import get_entry, insert_entry, list_entries, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

PARTIES = {
    "employer": "Employer",
    "contractor": "Contractor",
}

GROUNDS = {
    "listed_fundamental": "listed fundamental breach GCC 61.2",
    "other_breach": "other breach, PM decides GCC 61.5",
    "employer_convenience": "Employer convenience GCC 61.3",
}

BREACH_CODES = {
    "a": "(a) contractor stops work 28 days, no stoppage shown/authorised",
    "b": "(b) PM delay instruction not withdrawn within 28 days",
    "c": "(c) bankruptcy/liquidation other than reconstruction/amalgamation",
    "d": "(d) certified payment unpaid within 84 days of PM certificate",
    "e": "(e) failure to correct a Defect after PM notice, reasonable period",
    "f": "(f) contractor does not maintain a required Security",
    "g": "(g) delay by the days for maximum liquidated damages (PCC)",
    "h": "(h) fraud and corruption; 14 days written notice (GCC 61.2(h))",
}

DECISIONS = {
    "fundamental": "fundamental",
    "not_fundamental": "not fundamental",
}

DUTIES = {
    "stopped_work": "stopped work immediately",
    "site_safe": "made the Site safe and secure",
    "left_site": "left the Site",
}

_DUTY_COLUMNS = {
    "stopped_work": "stopped_work_date",
    "site_safe": "site_safe_date",
    "left_site": "left_site_date",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_choice = choice_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "party",
    "ground",
    "breach_code",
    "notice_date",
    "description",
)


def _list_terminations(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "terminations", contract_id, "notice_date")


def _get_termination(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "terminations", entry_id)


@archived_guard("contract", "create_termination")
def _create_termination(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        party = _choice(fields, "party", PARTIES)
        ground = _choice(fields, "ground", GROUNDS)
        if ground == "employer_convenience" and party != "employer":
            raise ValueError(
                "termination for convenience belongs to the Employer only "
                "(GCC 61.3); a Contractor notice needs a fundamental-breach "
                "ground — refused, nothing stored"
            )
        breach_code = _optional(fields, "breach_code")
        if ground == "listed_fundamental":
            breach_code = _choice(fields, "breach_code", BREACH_CODES)
        elif breach_code:
            raise ValueError(
                f"breach_code {breach_code!r} belongs only to a listed "
                f"fundamental breach (GCC 61.2), not {ground} — refused, nothing stored"
            )
        notice = _date(fields, "notice_date")
        description = _required(fields, "description")
        for row in _list_terminations(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "terminations",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                party,
                ground,
                breach_code or None,
                notice,
                description,
                f"{party} termination notice {notice}, ground {ground}"
                + (f" GCC 61.2({breach_code})" if breach_code else "")
                + f": {description}",
            ),
        )


@archived_guard("termination", "pm_decide_termination")
def _pm_decide_termination(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_termination(self, entry_id), "termination")
        if row["ground"] != "other_breach":
            raise ValueError(
                f"entry {row['reference']} stands on ground {row['ground']}; "
                "a PM decision belongs only to an other-breach notice "
                "(GCC 61.5) — nothing changed"
            )
        if row["pm_decision"]:
            raise ValueError(
                f"entry {row['reference']} already has PM decision "
                f"{row['pm_decision']} on {row['pm_decision_date']}; withdraw "
                "it with a reason before recording another — nothing changed"
            )
        decision = _choice(fields, "decision", DECISIONS)
        decision_date = _date(fields, "decision_date")
        if decision_date < row["notice_date"]:
            raise ValueError(
                f"decision_date {decision_date} is before the notice date "
                f"{row['notice_date']} of entry {row['reference']} — refused, nothing changed"
            )
        decision_reference = _required(fields, "decision_reference")
        history = (
            row["history"] + f"\nPM decided {decision} {decision_date} ({decision_reference}) (GCC 61.5)"
        ).strip()
        update_entry(
            self.conn,
            "terminations",
            ("pm_decision", "pm_decision_date", "pm_decision_reference", "history"),
            (decision, decision_date, decision_reference, history),
            entry_id,
        )


@archived_guard("termination", "withdraw_pm_decision")
def _withdraw_pm_decision(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = standing_entry(_get_termination(self, entry_id), "termination")
        reason = _reason(reason)
        if not row["pm_decision"]:
            raise ValueError(
                f"entry {row['reference']} has no PM decision recorded; there is nothing to withdraw — nothing changed"
            )
        if row["termination_date"]:
            raise ValueError(
                f"entry {row['reference']} terminated on {row['termination_date']}; "
                "withdraw the termination with a reason before withdrawing "
                "the PM decision it stands on — nothing changed"
            )
        history = (
            row["history"] + f"\nPM decision withdrawn (was {row['pm_decision']} {row['pm_decision_date']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE terminations SET pm_decision=NULL, pm_decision_date=NULL,"
            " pm_decision_reference=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("termination", "terminate")
def _terminate(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_termination(self, entry_id), "termination")
        if row["termination_date"]:
            raise ValueError(
                f"entry {row['reference']} already terminated on "
                f"{row['termination_date']}; withdraw it with a reason "
                "before recording another — nothing changed"
            )
        if row["ground"] == "other_breach" and row["pm_decision"] != "fundamental":
            state = "awaiting the PM decision" if not row["pm_decision"] else f"PM decided {row['pm_decision']}"
            raise ValueError(
                f"entry {row['reference']} is {state}; termination on an "
                "other breach stands only after the PM decides it is "
                "fundamental (GCC 61.5) — refused, nothing changed"
            )
        termination = _date(fields, "termination_date")
        if termination < row["notice_date"]:
            raise ValueError(
                f"termination_date {termination} is before the notice date "
                f"{row['notice_date']} of entry {row['reference']} — refused, nothing changed"
            )
        if row["breach_code"] == "h":
            earliest = date.fromisoformat(row["notice_date"]) + timedelta(days=14)
            if date.fromisoformat(termination) < earliest:
                raise ValueError(
                    f"termination_date {termination} is before "
                    f"{earliest.isoformat()}, fourteen (14) days written "
                    f"notice after {row['notice_date']} (GCC 61.2(h)) — "
                    "refused, nothing changed"
                )
        history = (row["history"] + f"\nterminated {termination} (GCC 61)").strip()
        update_entry(self.conn, "terminations", ("termination_date", "history"), (termination, history), entry_id)


@archived_guard("termination", "withdraw_termination")
def _withdraw_termination(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = standing_entry(_get_termination(self, entry_id), "termination")
        reason = _reason(reason)
        if not row["termination_date"]:
            raise ValueError(
                f"entry {row['reference']} has no termination recorded; there is nothing to withdraw — nothing changed"
            )
        done = [d for d, col in _DUTY_COLUMNS.items() if row[col]]
        if done:
            raise ValueError(
                f"entry {row['reference']} has GCC 61.4 duties recorded "
                f"({', '.join(done)}); withdraw them with a reason before "
                "withdrawing the termination — nothing changed"
            )
        history = (row["history"] + f"\ntermination withdrawn (was {row['termination_date']}): {reason}").strip()
        self.conn.execute(
            "UPDATE terminations SET termination_date=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("termination", "record_termination_duty")
def _record_termination_duty(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_termination(self, entry_id), "termination")
        duty = _choice(fields, "duty", DUTIES)
        column = _DUTY_COLUMNS[duty]
        if not row["termination_date"]:
            raise ValueError(
                f"entry {row['reference']} has not terminated; the GCC 61.4 "
                "duties stand only after termination — refused, nothing changed"
            )
        if row[column]:
            raise ValueError(
                f"entry {row['reference']} already records {duty} on "
                f"{row[column]}; withdraw it with a reason before recording "
                "another — nothing changed"
            )
        duty_date = _date(fields, "duty_date")
        if duty_date < row["termination_date"]:
            raise ValueError(
                f"duty_date {duty_date} is before the termination date "
                f"{row['termination_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        history = (row["history"] + f"\n{duty} {duty_date} (GCC 61.4)").strip()
        update_entry(self.conn, "terminations", (column, "history"), (duty_date, history), entry_id)


@archived_guard("termination", "withdraw_termination_duty")
def _withdraw_termination_duty(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_termination(self, entry_id), "termination")
        duty = _choice(fields, "duty", DUTIES)
        reason = _reason(str(fields.get("reason") or ""))
        column = _DUTY_COLUMNS[duty]
        if not row[column]:
            raise ValueError(
                f"entry {row['reference']} has no {duty} recorded; there is nothing to withdraw — nothing changed"
            )
        history = (row["history"] + f"\n{duty} withdrawn (was {row[column]}): {reason}").strip()
        self.conn.execute(
            f"UPDATE terminations SET {column}=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("termination", "correct_termination")
def _correct_termination(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_termination(self, entry_id), "termination")
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected description (was {row['description']}): {reason}").strip()
        update_entry(self.conn, "terminations", ("description", "history"), (description, history), entry_id)


@archived_guard("termination", "set_termination_status")
def _set_termination_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "terminations", _get_termination(self, entry_id), status, reason, "termination")


def termination_standing(row: dict[str, Any]) -> str:
    """Named standing of one termination notice."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["termination_date"]:
        done = [d for d, col in _DUTY_COLUMNS.items() if row[col]]
        missing = [d for d in DUTIES if d not in done]
        if missing:
            return f"terminated {row['termination_date']} (GCC 61); GCC 61.4 duties outstanding: {', '.join(missing)}"
        return f"terminated {row['termination_date']}; GCC 61.4 duties complete"
    if row["ground"] == "other_breach":
        if not row["pm_decision"]:
            return f"notice {row['notice_date']} awaiting the PM decision whether the breach is fundamental (GCC 61.5)"
        return (
            f"PM decided {row['pm_decision']} {row['pm_decision_date']} "
            f"({row['pm_decision_reference']}) (GCC 61.5); not terminated"
        )
    if row["breach_code"] == "h":
        earliest = date.fromisoformat(row["notice_date"]) + timedelta(days=14)
        return (
            f"notice {row['notice_date']} GCC 61.2(h); earliest termination "
            f"{earliest.isoformat()} after fourteen (14) days written notice"
        )
    return f"notice {row['notice_date']} ground {row['ground']} (GCC 61); not terminated"


def _termination_totals(self: Store, contract_id: int) -> dict[str, int]:
    totals = {
        "standing": 0,
        "employer": 0,
        "contractor": 0,
        "convenience": 0,
        "listed": 0,
        "awaiting_pm": 0,
        "pm_fundamental": 0,
        "pm_not_fundamental": 0,
        "terminated": 0,
        "duties_complete": 0,
    }
    rows = [r for r in _list_terminations(self, contract_id) if r["status"] == "standing"]
    for row in rows:
        totals["standing"] += 1
        totals[row["party"]] += 1
        if row["ground"] == "employer_convenience":
            totals["convenience"] += 1
        if row["ground"] == "listed_fundamental":
            totals["listed"] += 1
        if row["ground"] == "other_breach" and not row["pm_decision"]:
            totals["awaiting_pm"] += 1
        if row["pm_decision"] == "fundamental":
            totals["pm_fundamental"] += 1
        if row["pm_decision"] == "not_fundamental":
            totals["pm_not_fundamental"] += 1
        if row["termination_date"]:
            totals["terminated"] += 1
            if all(row[col] for col in _DUTY_COLUMNS.values()):
                totals["duties_complete"] += 1
    return totals

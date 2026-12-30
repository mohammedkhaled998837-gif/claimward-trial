"""Child labor engagement-check register (SPD GCC 9.4.15).

The Contractor, including its Subcontractors, shall not employ
or engage a child under the age of 14 unless the national law
specifies a higher age (the minimum age).  A child between the
minimum age and 18 shall not be engaged in work likely to be
hazardous, to interfere with education, or to be harmful to
health or development, and shall only be engaged after an
appropriate risk assessment with the Project Manager's
approval, subject to regular Project Manager monitoring of
health, working conditions and hours of work.  Hazardous work
categories (a)-(f) are the clause's own list (GCC 9.4.15).

Each entry is one engagement check: employer chosen explicitly
(contractor / subcontractor -- the clause covers both), person
name, age in whole years as typed, minimum age as typed from
the national law with the law reference as typed (a minimum
below 14 is refused naming the clause floor; no law is
invented), work and place as typed, and the check date.
Outcome is chosen explicitly, never defaulted: engaged below
the minimum age is refused naming GCC 9.4.15 (record
not_engaged instead); engaged between the minimum age and 18
is refused with a hazardous category, and refused without a
conducted risk assessment carrying its date and the Project
Manager approval reference together.  Monitoring is chosen
explicitly: monitored carries a date not before the check and
a health/conditions/hours note, not yet monitored carries
neither and is named for engaged minors rather than hidden.
Correction of monitoring and cancel/restore need a written
reason and history is preserved.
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
    "subcontractor": "subcontractor — مقاول من الباطن",
}

HAZARDOUS_CATEGORIES = {
    "none": "not hazardous work — شغل مش خطر",
    "a": "(a) exposure to physical, psychological or sexual abuse — تعرض لإساءة",
    "b": "(b) underground, underwater, heights or confined spaces — تحت الأرض/المية أو ارتفاعات أو أماكن محصورة",
    "c": "(c) dangerous machinery, equipment or tools — ماكينات أو معدات أو أدوات خطرة",
    "d": "(d) handling or transport of heavy loads — مناولة أو نقل أحمال تقيلة",
    "e": "(e) unhealthy environments, hazardous substances or damaging temperatures/noise/vibration — بيئة غير صحية",
    "f": "(f) long hours, night work or confinement on employer premises — ساعات طويلة أو شغل ليل أو حجز",
}


_required = required_field


_reason = reason_text


_date = partial(date_field, parser="iso")


ENTRY_FIELDS = (
    "reference",
    "employer",
    "person_name",
    "age_years",
    "minimum_age",
    "national_law",
    "work",
    "place",
    "check_date",
    "outcome",
    "hazardous_category",
    "risk_assessment_state",
    "risk_assessment_date",
    "pm_approval_reference",
    "monitoring_state",
    "monitoring_date",
    "monitoring_note",
)


def _whole_years(fields: dict[str, Any], name: str) -> int:
    value = str(fields.get(name) or "").strip()
    if not value.isdigit():
        raise ValueError(f"{name} {value!r} must be whole years as typed — refused, nothing stored")
    return int(value)


def _monitoring(fields: dict[str, Any], check_date: str) -> tuple[str, str, str]:
    state = str(fields.get("monitoring_state") or "").strip()
    if state not in ("monitored", "not_yet"):
        raise ValueError(
            f"monitoring_state must be chosen explicitly as monitored "
            f"or not_yet (got {state!r}); GCC 9.4.15 monitoring is "
            "never assumed — refused, nothing stored"
        )
    monitoring_date = _date(fields, "monitoring_date", required=False)
    note = str(fields.get("monitoring_note") or "").strip()
    if state == "monitored" and (not monitoring_date or not note):
        raise ValueError(
            "monitored requires monitoring_date and monitoring_note "
            "(health, working conditions and hours) together — "
            "refused, nothing stored"
        )
    if state == "not_yet" and (monitoring_date or note):
        raise ValueError(
            "not yet monitored carries no monitoring_date or "
            "monitoring_note; name it monitored or clear both — "
            "refused, nothing stored"
        )
    if monitoring_date and monitoring_date < check_date:
        raise ValueError(
            f"monitoring_date {monitoring_date} is before check_date {check_date} — refused, nothing stored"
        )
    too_long = name_too_long("monitoring_note", note) if note else None
    if too_long:
        raise ValueError(too_long)
    return state, monitoring_date, note


def child_labor_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["outcome"] == "not_engaged":
        return f"not engaged at age {row['age_years']} (minimum age {row['minimum_age']}) — GCC 9.4.15 refusal recorded"
    parts = [f"engaged at age {row['age_years']} (minimum age {row['minimum_age']})"]
    if row["age_years"] < 18:
        parts.append(f"risk assessment {row['risk_assessment_date']}, PM approval {row['pm_approval_reference']}")
        if row["monitoring_state"] == "monitored":
            parts.append(f"monitored {row['monitoring_date']}: {row['monitoring_note']}")
        else:
            parts.append(
                "not yet monitored — GCC 9.4.15 requires regular PM monitoring of health, working conditions and hours"
            )
    return "; ".join(parts)


def _list_child_labor(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM child_labor WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_child_labor(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM child_labor WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_child_labor(self, entry_id), "child labor")


def _create_child_labor(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        employer = str(fields.get("employer") or "").strip()
        if employer not in EMPLOYERS:
            raise ValueError(
                f"employer must be chosen explicitly as one of "
                f"{sorted(EMPLOYERS)} (got {employer!r}); GCC 9.4.15 "
                "covers the Contractor including its Subcontractors "
                "and the employer is never guessed — refused, nothing stored"
            )
        person_name = _required(fields, "person_name")
        age_years = _whole_years(fields, "age_years")
        if age_years > 120:
            raise ValueError(f"age_years {age_years} is not a plausible age — refused, nothing stored")
        minimum_age = _whole_years(fields, "minimum_age")
        if minimum_age < 14:
            raise ValueError(
                f"minimum_age {minimum_age} is below 14; GCC 9.4.15 "
                "sets 14 unless national law specifies a higher age "
                "— refused, nothing stored"
            )
        national_law = _required(fields, "national_law")
        work = _required(fields, "work")
        place = _required(fields, "place")
        check_date = _date(fields, "check_date", required=True)
        outcome = str(fields.get("outcome") or "").strip()
        if outcome not in ("engaged", "not_engaged"):
            raise ValueError(
                f"outcome must be chosen explicitly as engaged or "
                f"not_engaged (got {outcome!r}); engagement is never "
                "assumed — refused, nothing stored"
            )
        hazardous_category = str(fields.get("hazardous_category") or "").strip()
        if hazardous_category not in HAZARDOUS_CATEGORIES:
            raise ValueError(
                f"hazardous_category must be chosen explicitly as one "
                f"of {sorted(HAZARDOUS_CATEGORIES)} (got "
                f"{hazardous_category!r}); the clause's (a)-(f) list "
                "is never guessed — refused, nothing stored"
            )
        risk_state = str(fields.get("risk_assessment_state") or "").strip()
        if risk_state not in ("conducted", "not_conducted"):
            raise ValueError(
                f"risk_assessment_state must be chosen explicitly as "
                f"conducted or not_conducted (got {risk_state!r}) — "
                "refused, nothing stored"
            )
        risk_date = _date(fields, "risk_assessment_date", required=False)
        pm_reference = str(fields.get("pm_approval_reference") or "").strip()
        if risk_state == "conducted" and (not risk_date or not pm_reference):
            raise ValueError(
                "risk assessment conducted requires "
                "risk_assessment_date and pm_approval_reference "
                "together (GCC 9.4.15: with the Project Manager's "
                "approval) — refused, nothing stored"
            )
        if risk_state == "not_conducted" and (risk_date or pm_reference):
            raise ValueError(
                "risk assessment not conducted carries no "
                "risk_assessment_date or pm_approval_reference; name "
                "it conducted or clear both — refused, nothing stored"
            )
        too_long = name_too_long("pm_approval_reference", pm_reference) if pm_reference else None
        if too_long:
            raise ValueError(too_long)
        if outcome == "engaged" and age_years < minimum_age:
            raise ValueError(
                f"age {age_years} is under the minimum age "
                f"{minimum_age}; GCC 9.4.15 prohibits engaging this "
                "child — record the check as not_engaged; refused, "
                "nothing stored"
            )
        if outcome == "engaged" and minimum_age <= age_years < 18:
            if hazardous_category != "none":
                raise ValueError(
                    f"hazardous category ({hazardous_category}) at age "
                    f"{age_years}; GCC 9.4.15 prohibits engaging a "
                    "child between the minimum age and 18 in "
                    "hazardous work — record not_engaged; refused, "
                    "nothing stored"
                )
            if risk_state != "conducted":
                raise ValueError(
                    f"engaging age {age_years} requires a conducted "
                    "risk assessment with PM approval first (GCC "
                    "9.4.15) — refused, nothing stored"
                )
        monitoring_state, monitoring_date, monitoring_note = _monitoring(fields, check_date)
        for row in _list_child_labor(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "child_labor",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                employer,
                person_name,
                age_years,
                minimum_age,
                national_law,
                work,
                place,
                check_date,
                outcome,
                hazardous_category,
                risk_state,
                risk_date,
                pm_reference,
                monitoring_state,
                monitoring_date,
                monitoring_note,
                f"{person_name} age {age_years} (minimum {minimum_age}), "
                f"{outcome}, checked {check_date}"
                + (f"; monitored {monitoring_date}: {monitoring_note}" if monitoring_date else "; not yet monitored"),
            ),
        )


def _correct_child_labor(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        monitoring_state, monitoring_date, monitoring_note = _monitoring(fields, row["check_date"])
        reason = _reason(str(fields.get("reason") or ""))
        was = (
            f"monitored {row['monitoring_date']}: {row['monitoring_note']}"
            if row["monitoring_date"]
            else "not yet monitored"
        )
        history = (row["history"] + f"\ncorrected (was {was}): {reason}").strip()
        update_entry(
            self.conn,
            "child_labor",
            ("monitoring_state", "monitoring_date", "monitoring_note", "history"),
            (monitoring_state, monitoring_date, monitoring_note, history),
            entry_id,
        )


def _set_child_labor_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "child_labor", _get_child_labor(self, entry_id), status, reason, "child labor")


def _child_labor_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_child_labor(self, contract_id) if r["status"] == "standing"]
    engaged = [r for r in rows if r["outcome"] == "engaged"]
    return {
        "standing": len(rows),
        "engaged": len(engaged),
        "not_engaged": len(rows) - len(engaged),
        "engaged_minors": sum(1 for r in engaged if r["age_years"] < 18),
        "engaged_adults": sum(1 for r in engaged if r["age_years"] >= 18),
        "monitored": sum(1 for r in rows if r["monitoring_state"] == "monitored"),
        "minor_not_monitored": sum(1 for r in engaged if r["age_years"] < 18 and r["monitoring_state"] != "monitored"),
        "hazardous": sum(1 for r in rows if r["hazardous_category"] != "none"),
    }

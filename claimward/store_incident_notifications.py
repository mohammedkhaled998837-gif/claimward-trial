"""Incident & allegation notification register (SPD GCC 30.5).

In addition to the progress reports, the Contractor shall inform
the Project Manager immediately of any allegation, incident or
accident in the Site which has or is likely to have a significant
adverse effect on the environment, the affected communities, the
public, Employer's Personnel, Project Manager's personnel or
Contractor's Personnel, including fatality or serious injury,
significant damage to private property, cyber security incidents
as specified in the PCC, or any allegation of SEA and/or SH.  The
same duty covers incidents on Subcontractors' or suppliers'
premises; full details follow within the timeframe agreed with
the Project Manager (GCC 30.5).

The register records the facts: kind, category and place chosen
explicitly, occurred and awareness dates, the date the Project
Manager was informed (absent = not yet notified, named; the delay
in days is shown as a fact and no day count for "immediately" is
invented), and the agreed full-details due/supplied dates
(awaiting or overdue judged only at a chosen as-of date).  SEA/SH
entries carry the allegation type, gender and age the clause asks
to include, maintaining confidentiality; those fields are refused
on every other category.  Correction and cancel/restore need a
written reason and history is preserved.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "allegation": "Allegation — ادعاء",
    "incident": "Incident — حادثة",
    "accident": "Accident — حادث",
}

CATEGORIES = {
    "environment": "Environment — البيئة",
    "affected_communities": "Affected communities — المجتمعات المتأثرة",
    "public": "Public — الجمهور",
    "employer_personnel": "Employer's Personnel — أفراد صاحب العمل",
    "pm_personnel": "Project Manager's personnel — أفراد مدير المشروع",
    "contractor_personnel": "Contractor's Personnel — أفراد المقاول",
    "fatality_serious_injury": "Fatality or serious injury — وفاة أو إصابة خطيرة",
    "private_property": "Damage to private property — ضرر بممتلكات خاصة",
    "cyber_security": "Cyber security incident — حادثة أمن سيبراني",
    "sea_sh": "SEA/SH allegation — ادعاء SEA/SH",
    "other": "Other significant adverse effect — أثر سلبي كبير تاني",
}

PLACES = {
    "site": "Site — الموقع",
    "subcontractor_premises": "Subcontractor's premises — مقر مقاول باطن",
    "supplier_premises": "Supplier's premises — مقر مورّد",
}

SEA_TYPES = {
    "sexual_exploitation": "Sexual exploitation — استغلال جنسي",
    "sexual_abuse": "Sexual abuse — اعتداء جنسي",
    "sexual_harassment": "Sexual harassment — تحرش جنسي",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "kind",
    "category",
    "other_category",
    "place",
    "premises_party",
    "description",
    "occurred_date",
    "aware_date",
    "notified_date",
    "full_details_due",
    "full_details_date",
    "sea_type",
    "sea_gender",
    "sea_age",
)


def _notification_dates(fields: dict[str, Any], aware: str) -> tuple[str, str, str]:
    notified = _date(fields, "notified_date", required=False)
    due = _date(fields, "full_details_due", required=False)
    supplied = _date(fields, "full_details_date", required=False)
    aware_day = date.fromisoformat(aware)
    if notified and date.fromisoformat(notified) < aware_day:
        raise ValueError(
            f"notified_date {notified} is before the Contractor became "
            f"aware on {aware}; the Project Manager cannot be informed "
            "before awareness (GCC 30.5) — refused, nothing stored"
        )
    if supplied and date.fromisoformat(supplied) < aware_day:
        raise ValueError(f"full_details_date {supplied} is before awareness on {aware} — refused, nothing stored")
    if due and date.fromisoformat(due) < aware_day:
        raise ValueError(
            f"full_details_due {due} is before awareness on {aware}; "
            "the agreed timeframe cannot already have passed — "
            "refused, nothing stored"
        )
    return notified, due, supplied


def notification_standing(row: dict[str, Any], as_of: str = "") -> str:
    """Named standing of one entry; overdue only at a chosen as-of."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    label = f"{row['reference']} ({KINDS[row['kind']]}, {CATEGORIES[row['category']]})"
    if row["notified_date"]:
        delay = (date.fromisoformat(row["notified_date"]) - date.fromisoformat(row["aware_date"])).days
        notice = (
            f"Project Manager informed {row['notified_date']} "
            f"(delay {delay} day(s) after awareness; GCC 30.5 says "
            "immediately and no day count is invented)"
        )
    else:
        notice = "not yet notified — GCC 30.5 requires informing the Project Manager immediately"
    if row["full_details_date"]:
        details = f"full details supplied {row['full_details_date']}"
    elif row["full_details_due"]:
        details = f"full details awaiting, agreed due {row['full_details_due']}"
        if as_of and date.fromisoformat(as_of) > date.fromisoformat(row["full_details_due"]):
            details += f" — overdue at {as_of}"
    else:
        details = "full details awaiting, no agreed timeframe recorded"
    return f"{label}: {notice}; {details}"


def _list_incident_notifications(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM incident_notifications WHERE contract_id=? ORDER BY occurred_date, reference, id",
            (contract_id,),
        )
    ]


def _get_incident_notification(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM incident_notifications WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_incident_notification(self, entry_id), "incident notification")


def _create_incident_notification(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", KINDS)
        category = _choice(fields, "category", CATEGORIES)
        other_category = _optional(fields, "other_category")
        if category == "other" and not other_category:
            raise ValueError(
                "other_category is required: an 'other' significant "
                "adverse effect must be named — refused, nothing stored"
            )
        if category != "other" and other_category:
            raise ValueError(
                f"other_category {other_category!r} named but category is {category} — refused, nothing stored"
            )
        place = _choice(fields, "place", PLACES)
        premises_party = _optional(fields, "premises_party")
        if place == "site" and premises_party:
            raise ValueError(f"premises_party {premises_party!r} named but place is the Site — refused, nothing stored")
        if place != "site" and not premises_party:
            raise ValueError(
                "premises_party is required: name whose premises "
                "(GCC 30.5 covers Subcontractors' and suppliers' "
                "premises) — refused, nothing stored"
            )
        description = _required(fields, "description")
        occurred = _date(fields, "occurred_date")
        aware = _date(fields, "aware_date")
        if date.fromisoformat(aware) < date.fromisoformat(occurred):
            raise ValueError(f"aware_date {aware} is before occurred_date {occurred} — refused, nothing stored")
        notified, due, supplied = _notification_dates(fields, aware)
        sea_type = str(fields.get("sea_type") or "").strip()
        sea_gender = _optional(fields, "sea_gender")
        sea_age_raw = str(fields.get("sea_age") or "").strip()
        sea_age = ""
        if category == "sea_sh":
            if sea_type not in SEA_TYPES:
                raise ValueError(
                    "sea_type must be chosen explicitly as one of "
                    f"{sorted(SEA_TYPES)} for an SEA/SH allegation "
                    "(GCC 30.5) — refused, nothing stored"
                )
            if not sea_gender or not sea_age_raw:
                raise ValueError(
                    "sea_gender and sea_age are required for an SEA/SH "
                    "allegation, maintaining confidentiality "
                    "(GCC 30.5) — refused, nothing stored"
                )
            if not sea_age_raw.isdigit():
                raise ValueError(f"sea_age {sea_age_raw!r} is not a whole number of years — refused, nothing stored")
            sea_age = str(int(sea_age_raw))
        elif sea_type or sea_gender or sea_age_raw:
            raise ValueError(
                "SEA/SH fields named but category is not sea_sh; "
                "they belong only to an SEA/SH allegation "
                "(GCC 30.5) — refused, nothing stored"
            )
        refuse_duplicate_reference(_list_incident_notifications(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "incident_notifications",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                category,
                other_category,
                place,
                premises_party,
                description,
                occurred,
                aware,
                notified,
                due,
                supplied,
                sea_type,
                sea_gender,
                sea_age,
                f"{kind} {category} at {place} occurred {occurred} "
                f"aware {aware} " + (f"notified {notified}" if notified else "not notified"),
            ),
        )


def _correct_incident_notification(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        notified, due, supplied = _notification_dates(fields, row["aware_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected notification dates (was notified "
            f"{row['notified_date'] or 'not notified'}, due "
            f"{row['full_details_due'] or '-'}, supplied "
            f"{row['full_details_date'] or '-'}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "incident_notifications",
            ("notified_date", "full_details_due", "full_details_date", "history"),
            (notified, due, supplied, history),
            entry_id,
        )


def _set_incident_notification_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "incident_notifications",
            _get_incident_notification(self, entry_id),
            status,
            reason,
            "incident notification",
        )


def _incident_notification_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_incident_notifications(self, contract_id) if r["status"] == "standing"]
    totals: dict[str, Any] = {
        "standing": len(rows),
        "notified": sum(1 for r in rows if r["notified_date"]),
        "not_notified": sum(1 for r in rows if not r["notified_date"]),
        "full_details_supplied": sum(1 for r in rows if r["full_details_date"]),
        "full_details_awaiting": sum(1 for r in rows if not r["full_details_date"]),
        "sea_sh": sum(1 for r in rows if r["category"] == "sea_sh"),
    }
    for kind in KINDS:
        totals[kind] = sum(1 for r in rows if r["kind"] == kind)
    return totals

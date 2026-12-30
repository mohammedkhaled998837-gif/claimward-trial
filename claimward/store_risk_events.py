"""Risk events register (SPD GCC 11-12).

The Employer carries the risks which the Contract states are
Employer's risks, and the Contractor carries the risks which
the Contract states are Contractor's risks (GCC 10.1).
GCC 11.1 lists Employer's risks from the Start Date until
the Defects Liability Certificate has been issued: (a)
personal injury, death, or loss of or damage to property
(excluding the Works, Plant, Materials, and Equipment) due
to unavoidable use or occupation of the Site by the Works,
or to negligence, breach of statutory duty, or interference
with any legal right by the Employer or his people except
the Contractor; (b) damage to the Works, Plant, Materials,
and Equipment due to a fault of the Employer or in the
Employer's design, or due to war or radioactive
contamination directly affecting the country.  GCC 11.2:
from the Completion Date until the Defects Liability
Certificate, loss of or damage to the Works, Plant, and
Materials is an Employer's risk except loss or damage due
to a Defect which existed on the Completion Date, an event
occurring before the Completion Date which was not itself
an Employer's risk, or the Contractor's activities on the
Site after the Completion Date.  GCC 12.1: from the Starting
Date until the Defects Liability Certificate, risks which
are not Employer's risks are Contractor's risks.

Each entry records the subject and cause chosen explicitly
(never defaulted), the event date, the Start Date, the
Completion Date and Defects Liability Certificate date when
known, and the estimated cost as Decimal in a named
currency.  Allocation is derived and named with its clause;
an event before the Start Date or after the Defects
Liability Certificate is outside the GCC 11.1/12.1 periods
and no allocation is invented for it.  Rectification is a
recorded fact, once, withdrawable with a reason.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_fields import choice_field, date_field, optional_date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

SUBJECTS = {
    "personal_injury_death": "personal injury or death — إصابة أو وفاة",
    "property_other": "property (not Works/Plant/Materials/Equipment) — ممتلكات أخرى",
    "works": "Works — الأعمال",
    "plant": "Plant — المعدات الثابتة",
    "materials": "Materials — الخامات",
    "equipment": "Equipment — المعدات",
}

CAUSES = {
    "unavoidable_site_use": "unavoidable use/occupation of Site by Works — استخدام لا مفر منه للموقع",
    "employer_negligence_breach": "Employer negligence/breach/interference — إهمال أو مخالفة صاحب العمل",
    "employer_fault_design": "fault of Employer or Employer's design — خطأ صاحب العمل أو تصميمه",
    "war_radioactive": "war or radioactive contamination — حرب أو تلوث إشعاعي",
    "defect_existed_at_completion": "Defect existed on Completion Date — عيب كان موجودًا عند الإتمام",
    "pre_completion_event": "event before Completion, not Employer's risk — حدث قبل الإتمام",
    "contractor_post_completion_activity": "Contractor activities after Completion — أنشطة المقاول بعد الإتمام",
    "other": "other cause — سبب آخر",
}

_WORKS_PLANT_MATERIALS = {"works", "plant", "materials"}
_WORKS_PLANT_MATERIALS_EQUIPMENT = {"works", "plant", "materials", "equipment"}
_PERSON_PROPERTY = {"personal_injury_death", "property_other"}
_EXCEPTIONS_11_2 = {
    "defect_existed_at_completion",
    "pre_completion_event",
    "contractor_post_completion_activity",
}


_required = required_field


_choice = choice_field


_reason = reason_text


_date = date_field


_optional_date = optional_date_field


ENTRY_FIELDS = (
    "reference",
    "subject",
    "cause",
    "event_date",
    "start_date",
    "completion_date",
    "defects_liability_certificate_date",
    "estimated_cost",
    "currency",
    "description",
)


def _cost(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — refused, nothing stored")
    amount = parse_decimal(raw, name)
    if amount < 0:
        raise ValueError(f"{name} is negative; a cost cannot be below zero — refused, nothing stored")
    return amount


def allocation(row: dict[str, Any]) -> tuple[str, str]:
    """(allocation, named clause reason) for one entry."""
    event = row["event_date"]
    if event < row["start_date"]:
        return (
            "outside_period",
            f"event {event} is before the Start Date {row['start_date']}; "
            "GCC 11.1 and 12.1 run from the Start Date — outside the "
            "stated periods, no allocation invented",
        )
    dlc = row["defects_liability_certificate_date"]
    if dlc and event > dlc:
        return (
            "outside_period",
            f"event {event} is after the Defects Liability Certificate "
            f"{dlc}; GCC 11.1 and 12.1 run until it has been issued — "
            "outside the stated periods, no allocation invented",
        )
    completion = row["completion_date"]
    if completion and event >= completion and row["subject"] in _WORKS_PLANT_MATERIALS:
        if row["cause"] in _EXCEPTIONS_11_2:
            return (
                "contractor",
                "loss/damage to Works/Plant/Materials after the Completion "
                f"Date {completion} due to a GCC 11.2 exception "
                f"({row['cause']}) — Contractor's risk",
            )
        return (
            "employer",
            "loss/damage to Works/Plant/Materials from the Completion "
            f"Date {completion} until the Defects Liability Certificate "
            "is an Employer's risk under GCC 11.2",
        )
    if row["subject"] in _PERSON_PROPERTY and row["cause"] in {
        "unavoidable_site_use",
        "employer_negligence_breach",
    }:
        return (
            "employer",
            "personal injury/death or property loss/damage (excluding "
            "Works/Plant/Materials/Equipment) due to unavoidable Site "
            "use or Employer negligence/breach/interference is an "
            "Employer's risk under GCC 11.1(a)",
        )
    if row["subject"] in _WORKS_PLANT_MATERIALS_EQUIPMENT and row["cause"] in {
        "employer_fault_design",
        "war_radioactive",
    }:
        return (
            "employer",
            "damage to Works/Plant/Materials/Equipment due to Employer "
            "fault/design or war/radioactive contamination is an "
            "Employer's risk under GCC 11.1(b)",
        )
    return (
        "contractor",
        "not an Employer's risk under GCC 11.1 or 11.2, so it is a Contractor's risk under GCC 12.1",
    )


def risk_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    alloc, why = allocation(row)
    label = {
        "employer": "Employer's risk",
        "contractor": "Contractor's risk",
        "outside_period": "outside the stated periods",
    }[alloc]
    text = f"{label}: {why}"
    if row["rectified_date"]:
        text += f"; rectified {row['rectified_date']} at actual cost {row['actual_cost']} {row['currency']}"
    elif alloc != "outside_period":
        text += "; awaiting rectification"
    return text


def _list_risk_events(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM risk_events WHERE contract_id=? ORDER BY event_date, id",
            (contract_id,),
        )
    ]


def _get_risk_event(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM risk_events WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_risk_event(self, entry_id), "risk event")


def _create_risk_event(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        subject = _choice(fields, "subject", SUBJECTS)
        cause = _choice(fields, "cause", CAUSES)
        event_date = _date(fields, "event_date")
        start_date = _date(fields, "start_date")
        completion_date = _optional_date(fields, "completion_date")
        dlc_date = _optional_date(fields, "defects_liability_certificate_date")
        if completion_date and completion_date < start_date:
            raise ValueError(
                f"completion_date {completion_date} is before start_date {start_date} — refused, nothing stored"
            )
        if dlc_date and completion_date and dlc_date < completion_date:
            raise ValueError(
                f"defects_liability_certificate_date {dlc_date} is before "
                f"completion_date {completion_date} — refused, nothing stored"
            )
        if dlc_date and dlc_date < start_date:
            raise ValueError(
                f"defects_liability_certificate_date {dlc_date} is before "
                f"start_date {start_date} — refused, nothing stored"
            )
        estimated = _cost(fields, "estimated_cost")
        currency = _required(fields, "currency")
        description = _required(fields, "description")
        for row in _list_risk_events(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "risk_events",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                subject,
                cause,
                event_date,
                start_date,
                completion_date,
                dlc_date,
                str(estimated),
                currency,
                description,
                f"{subject} / {cause} on {event_date}, estimated {estimated} {currency}: {description}",
            ),
        )


def _record_risk_rectification(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["rectified_date"]:
            raise ValueError(
                f"entry {row['reference']} already rectified on "
                f"{row['rectified_date']}; withdraw it with a reason "
                "before recording another — nothing changed"
            )
        rectified = _date(fields, "rectified_date")
        if rectified < row["event_date"]:
            raise ValueError(
                f"rectified_date {rectified} is before the event date "
                f"{row['event_date']} of entry {row['reference']} "
                "— refused, nothing changed"
            )
        actual = _cost(fields, "actual_cost")
        history = (row["history"] + f"\nrectified {rectified} at actual cost {actual} {row['currency']}").strip()
        update_entry(
            self.conn,
            "risk_events",
            ("rectified_date", "actual_cost", "history"),
            (rectified, str(actual), history),
            entry_id,
        )


def _withdraw_risk_rectification(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_risk_event(self, entry_id)
        if not row:
            raise ValueError("risk event entry not found — nothing changed")
        reason = _reason(reason)
        if not row["rectified_date"]:
            raise ValueError(
                f"entry {row['reference']} has no rectification recorded; "
                "there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\nrectification withdrawn (was {row['rectified_date']}"
            f" at {row['actual_cost']} {row['currency']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE risk_events SET rectified_date=NULL, actual_cost=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


def _correct_risk_event(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["rectified_date"]:
            raise ValueError(
                f"entry {row['reference']} is rectified on "
                f"{row['rectified_date']}; withdraw the rectification "
                "before correcting the estimate — nothing changed"
            )
        estimated = _cost(fields, "estimated_cost")
        currency = _required(fields, "currency")
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected estimate/description (was {row['estimated_cost']}"
            f" {row['currency']}: {row['description']}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "risk_events",
            ("estimated_cost", "currency", "description", "history"),
            (str(estimated), currency, description, history),
            entry_id,
        )


def _set_risk_event_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "risk_events", _get_risk_event(self, entry_id), status, reason, "risk event")


def _risk_event_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "employer": 0,
        "contractor": 0,
        "outside_period": 0,
        "rectified": 0,
        "awaiting_rectification": 0,
        "currencies": {},
    }
    for row in _list_risk_events(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        alloc, _why = allocation(row)
        totals[alloc] += 1
        if row["rectified_date"]:
            totals["rectified"] += 1
        elif alloc != "outside_period":
            totals["awaiting_rectification"] += 1
        if alloc in ("employer", "contractor"):
            bucket = totals["currencies"].setdefault(
                row["currency"], {"employer": Decimal("0"), "contractor": Decimal("0")}
            )
            bucket[alloc] += Decimal(row["estimated_cost"])
    for bucket in totals["currencies"].values():
        bucket["employer"] = str(bucket["employer"])
        bucket["contractor"] = str(bucket["contractor"])
    return totals

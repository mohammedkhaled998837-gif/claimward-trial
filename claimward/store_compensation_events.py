"""Compensation events register (SPD GCC 46.1-46.4).

GCC 46.1 lists the Compensation Events (a)-(k): no site access by
the possession date; Employer modifies the Schedule of Other
Contractors affecting the Contractor; Project Manager orders a
delay or issues Drawings, Specification or instructions late;
uncovering or additional tests finding no Defects; Project Manager
unreasonably does not approve a subcontract; ground conditions
substantially more adverse than reasonably assumed; Project Manager
instruction for an unforeseen condition caused by the Employer or
additional work required for safety or other reasons; other
contractors, public authorities, utilities or the Employer not
working within the contract dates and constraints, causing delay
or extra cost; advance payment delayed; effects of the Employer's
Risks; Project Manager unreasonably delays the Completion
Certificate.

If a Compensation Event would cause additional cost or would
prevent completion before the Intended Completion Date, the
Contract Price shall be increased and/or the date extended; the
Project Manager decides whether and by how much (GCC 46.2).  The
event is assessed as soon as the Contractor provides information
demonstrating its effect on forecast cost; an unreasonable
forecast is replaced by the Project Manager's own forecast
(GCC 46.3).  The Contractor is not entitled to compensation to
the extent the Employer's interests are adversely affected by
the Contractor not having given early warning or not having
cooperated (GCC 46.4).

Each entry chooses its kind, effect, early-warning state,
forecast basis and decision state explicitly -- none is guessed
or defaulted.  A decided entry names the decision reference and
date, the price increase as Decimal money in a named currency
(zero is a decision, recorded as such) and the extension days.
A pending entry carries no decision figures.  An event with
neither effect cannot carry an increase or extension (GCC 46.2),
and no decision is recorded before forecast information exists
(GCC 46.3).  Correction and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_fields import choice_field, reason_text, required_field
from .store_identity import field_date, identity_key, name_too_long
from .store_register import set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

EVENT_KINDS = {
    "no_site_access": "Employer does not give access to part of Site by possession date (GCC 46.1(a)) — مفيش دخول لجزء من الموقع في ميعاده",
    "other_contractors_schedule": "Employer modifies Schedule of Other Contractors affecting Contractor (GCC 46.1(b)) — تعديل جدول المقاولين الآخرين",
    "pm_delay_or_late_instruction": "PM orders delay or issues Drawings/Specification/instructions late (GCC 46.1(c)) — تأخير بأمر مدير المشروع أو تعليمات متأخرة",
    "test_no_defect": "Uncover/additional tests found no Defects (GCC 46.1(d)) — كشف أو اختبارات إضافية من غير عيوب",
    "subcontract_not_approved": "PM unreasonably does not approve a subcontract (GCC 46.1(e)) — عدم اعتماد مقاول باطن من غير سبب معقول",
    "adverse_ground_conditions": "Ground conditions substantially more adverse than reasonably assumed (GCC 46.1(f)) — ظروف أرض أصعب بكتير من المتوقع",
    "pm_unforeseen_instruction": "PM instruction for unforeseen condition caused by Employer, or additional work for safety/other reasons (GCC 46.1(g)) — تعليمات لحالة غير متوقعة أو شغل إضافي للسلامة",
    "others_outside_dates": "Other contractors/authorities/utilities/Employer outside contract dates or constraints, causing delay or extra cost (GCC 46.1(h)) — غيرنا بره مواعيد وقيود العقد",
    "advance_payment_delayed": "Advance payment delayed (GCC 46.1(i)) — الدفعة المقدمة اتأخرت",
    "employer_risks": "Effects of the Employer's Risks (GCC 46.1(j)) — آثار مخاطر صاحب العمل",
    "completion_certificate_delayed": "PM unreasonably delays Completion Certificate (GCC 46.1(k)) — تأخير شهادة الإتمام من غير سبب معقول",
}

EFFECTS = {
    "cost_and_time": "additional cost and prevents completion by Intended Completion Date — تكلفة إضافية وتأخير إتمام",
    "cost_only": "additional cost only — تكلفة إضافية بس",
    "time_only": "prevents completion by Intended Completion Date only — تأخير إتمام بس",
    "neither": "neither additional cost nor delay to completion — لا تكلفة ولا تأخير",
}

EARLY_WARNING = {
    "given": "early warning given — الإنذار المبكر اتبعت",
    "not_given": "early warning not given — الإنذار المبكر ما اتبعتش",
}

FORECAST_BASES = {
    "contractor_forecast": "Contractor forecast-cost information provided (GCC 46.3) — معلومات تكلفة متوقعة من المقاول",
    "pm_forecast": "Contractor forecast unreasonable; PM own forecast (GCC 46.3) — توقع المقاول غير معقول وتوقع مدير المشروع هو الأساس",
    "not_provided": "forecast-cost information not yet provided — معلومات التكلفة المتوقعة لسه ما اتقدمتش",
}

DECISIONS = {
    "pending": "PM decision pending — قرار مدير المشروع لسه",
    "decided": "PM decided whether and by how much (GCC 46.2) — مدير المشروع قرر",
}


_required = required_field


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


def _validated(fields: dict[str, Any]) -> dict[str, Any]:
    """Validate the mutable part of an entry; return stored values."""
    effect = _choice(fields, "effect", EFFECTS)
    warning = _choice(fields, "early_warning", EARLY_WARNING)
    warning_reference = str(fields.get("warning_reference") or "").strip()
    warning_date = field_date(fields, "warning_date")
    if warning == "given":
        if not warning_reference or warning_date is None:
            raise ValueError(
                "warning_reference and warning_date are required when early warning was given — refused, nothing stored"
            )
        too_long = name_too_long("warning_reference", warning_reference)
        if too_long:
            raise ValueError(too_long)
    elif warning_reference or warning_date is not None:
        raise ValueError(
            "warning_reference/warning_date named but early warning was not "
            "given; GCC 46.4 turns on whether warning was given — refused, "
            "nothing stored"
        )
    forecast_basis = _choice(fields, "forecast_basis", FORECAST_BASES)
    forecast_reference = str(fields.get("forecast_reference") or "").strip()
    if forecast_basis == "not_provided":
        if forecast_reference:
            raise ValueError(
                "forecast_reference named but forecast-cost information was "
                "not provided (GCC 46.3) — refused, nothing stored"
            )
    elif not forecast_reference:
        raise ValueError(
            "forecast_reference is required: the forecast the assessment "
            "rests on must be named (GCC 46.3) — refused, nothing stored"
        )
    decision = _choice(fields, "decision", DECISIONS)
    decision_reference = str(fields.get("decision_reference") or "").strip()
    decision_date = field_date(fields, "decision_date")
    increase_text = str(fields.get("price_increase") or "").strip()
    currency = str(fields.get("currency") or "").strip()
    extension_text = str(fields.get("extension_days") or "").strip()
    increase = Decimal("0")
    extension_days = 0
    if decision == "pending":
        if decision_reference or decision_date is not None or increase_text or currency or extension_text:
            raise ValueError(
                "decision figures named while the PM decision is pending; "
                "whether and by how much is the PM's to decide (GCC 46.2) "
                "— refused, nothing stored"
            )
    else:
        if forecast_basis == "not_provided":
            raise ValueError(
                "decision recorded before forecast-cost information was "
                "provided; assessment follows that information (GCC 46.3) "
                "— refused, nothing stored"
            )
        if not decision_reference or decision_date is None:
            raise ValueError(
                "decision_reference and decision_date are required for a decided event — refused, nothing stored"
            )
        too_long = name_too_long("decision_reference", decision_reference)
        if too_long:
            raise ValueError(too_long)
        if not increase_text or not currency or not extension_text:
            raise ValueError(
                "price_increase, currency and extension_days are required "
                "for a decided event; zero is recorded explicitly, never "
                "left blank (GCC 46.2) — refused, nothing stored"
            )
        too_long = name_too_long("currency", currency)
        if too_long:
            raise ValueError(too_long)
        increase = parse_decimal(increase_text, "price_increase")
        if increase < 0:
            raise ValueError(
                f"price_increase {increase_text!r} is negative; a GCC 46.2 "
                "increase cannot be below zero — refused, nothing stored"
            )
        if not extension_text.isdigit():
            raise ValueError(
                f"extension_days {extension_text!r} is not a whole number of days — refused, nothing stored"
            )
        extension_days = int(extension_text)
        if effect == "neither" and (increase > 0 or extension_days > 0):
            raise ValueError(
                "effect is neither additional cost nor delay, but an "
                "increase or extension is recorded; GCC 46.2 increases "
                "price or extends time only where the event would cause "
                "additional cost or prevent timely completion — refused, "
                "nothing stored"
            )
    return {
        "effect": effect,
        "early_warning": warning,
        "warning_reference": warning_reference,
        "warning_date": warning_date.isoformat() if warning_date else "",
        "forecast_basis": forecast_basis,
        "forecast_reference": forecast_reference,
        "decision": decision,
        "decision_reference": decision_reference,
        "decision_date": decision_date.isoformat() if decision_date else "",
        "price_increase": format(increase, "f") if decision == "decided" else "",
        "currency": currency,
        "extension_days": extension_days,
    }


def compensation_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = [EVENT_KINDS[row["kind"]], EFFECTS[row["effect"]]]
    if row["early_warning"] == "not_given":
        parts.append(
            "no early warning — no compensation to the extent the "
            "Employer's interests are adversely affected (GCC 46.4)"
        )
    if row["decision"] == "pending":
        parts.append("PM decision pending (GCC 46.2)")
    else:
        parts.append(
            f"PM decided {row['decision_reference']} on {row['decision_date']}: "
            f"price increase {row['price_increase']} {row['currency']}, "
            f"extension {row['extension_days']} days (GCC 46.2)"
        )
    return "; ".join(parts)


def _list_compensation_events(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM compensation_events WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_compensation_event(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM compensation_events WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_compensation_event(self, entry_id), "compensation event")


_COLUMNS = (
    "effect",
    "early_warning",
    "warning_reference",
    "warning_date",
    "forecast_basis",
    "forecast_reference",
    "decision",
    "decision_reference",
    "decision_date",
    "price_increase",
    "currency",
    "extension_days",
)


def _create_compensation_event(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        kind = _choice(fields, "kind", EVENT_KINDS)
        event_date = field_date(fields, "event_date", required=True)
        description = _required(fields, "description")
        values = _validated(fields)
        for row in _list_compensation_events(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO compensation_events"
            " (contract_id, reference, kind, event_date, description, "
            + ", ".join(_COLUMNS)
            + ", history) VALUES (?,?,?,?,?,"
            + ",".join("?" * len(_COLUMNS))
            + ",?)",
            (
                contract_id,
                reference,
                kind,
                event_date.isoformat() if event_date else "",
                description,
                *(values[column] for column in _COLUMNS),
                f"{description} ({kind}) on {event_date}",
            ),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_compensation_event(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        values = _validated(fields)
        reason = _reason(str(fields.get("reason") or ""))
        was = ", ".join(f"{column}={row[column]!r}" for column in _COLUMNS)
        history = (row["history"] + f"\ncorrected (was {was}): {reason}").strip()
        self.conn.execute(
            "UPDATE compensation_events SET "
            + ", ".join(f"{column}=?" for column in _COLUMNS)
            + ", history=? WHERE id=?",
            (*(values[column] for column in _COLUMNS), history, entry_id),
        )
        self.conn.commit()


def _set_compensation_event_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "compensation_events",
            _get_compensation_event(self, entry_id),
            status,
            reason,
            "compensation event",
        )


def _compensation_event_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_compensation_events(self, contract_id) if r["status"] == "standing"]
    increase_by_currency: dict[str, Decimal] = {}
    for row in rows:
        if row["decision"] == "decided":
            key = row["currency"]
            increase_by_currency[key] = increase_by_currency.get(key, Decimal("0")) + Decimal(row["price_increase"])
    return {
        "standing": len(rows),
        "decided": sum(1 for r in rows if r["decision"] == "decided"),
        "pending": sum(1 for r in rows if r["decision"] == "pending"),
        "warning_not_given": sum(1 for r in rows if r["early_warning"] == "not_given"),
        "cost_and_time": sum(1 for r in rows if r["effect"] == "cost_and_time"),
        "cost_only": sum(1 for r in rows if r["effect"] == "cost_only"),
        "time_only": sum(1 for r in rows if r["effect"] == "time_only"),
        "neither": sum(1 for r in rows if r["effect"] == "neither"),
        "increase_by_currency": increase_by_currency,
        "extension_days": sum(int(r["extension_days"]) for r in rows if r["decision"] == "decided"),
    }

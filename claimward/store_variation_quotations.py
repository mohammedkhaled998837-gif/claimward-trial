"""Variation quotation register (SPD GCC 42.2).

The Contractor shall provide the Project Manager with a
quotation for carrying out the Variation when requested to do
so, plus information of any ES risks and impacts of the
Variation and any additional documents specified in the PCC.
The Project Manager shall assess the quotation, which shall
be given within seven (7) days of the request or within any
longer period stated by the Project Manager and before the
Variation is ordered (GCC 42.2).

Each entry is one Project Manager request for a quotation
for one Variation.  The period basis is chosen explicitly
with no default: seven days (the clause period; a typed
period is refused under it), or a longer period stated by
the Project Manager in days as typed, which must be more
than seven.  The deadline is the request date plus the
period.  Quotation state is explicit: provided needs the
provided date (not before the request), a positive Decimal
amount in a named currency, the ES risks and impacts
information as typed, and the PCC documents state explicit
(specified in the PCC with the documents as typed, or none
specified in the PCC carrying none); not yet provided
carries none of those and is named awaiting the quotation
by its deadline against GCC 42.2.  Provided on or before
the deadline is on time; after it is late by exact days.
Assessment state is explicit only with a provided
quotation: assessed needs the assessment date (not before
the provided date) and reference as typed; not yet
assessed carries neither and is named awaiting the Project
Manager's assessment.  Correction of the quotation and
assessment states and cancel/restore need a written reason
and history is preserved.  Money is Decimal end to end,
stored as TEXT, and totals are per currency, never mixed.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

PERIOD_BASES = {
    "seven_days": "Seven days (GCC 42.2) — سبع أيام",
    "longer_pm_stated": "Longer period stated by the Project Manager — مدة أطول حددها مدير المشروع",
}

QUOTATION_STATES = {
    "provided": "Provided — اتقدمت",
    "not_yet": "Not yet provided — لسه ما اتقدمتش",
}

PCC_DOCUMENTS_STATES = {
    "specified_in_pcc": "Additional documents specified in the PCC — مستندات إضافية في PCC",
    "none_specified_in_pcc": "None specified in the PCC — مفيش في PCC",
}

ASSESSMENT_STATES = {
    "assessed": "Assessed by the Project Manager — قيّمها مدير المشروع",
    "not_yet_assessed": "Not yet assessed — لسه ما اتقيّمتش",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "variation",
    "request_date",
    "period_basis",
    "period_days",
    "deadline_date",
    "quotation_state",
    "provided_date",
    "amount",
    "currency",
    "es_risks",
    "pcc_documents_state",
    "pcc_documents",
    "assessment_state",
    "assessment_date",
    "assessment_reference",
)


def _period(fields: dict[str, Any], request_date: str) -> tuple[str, int, str]:
    basis = _choice(fields, "period_basis", PERIOD_BASES)
    raw = str(fields.get("period_days") or "").strip()
    if basis == "seven_days":
        if raw:
            raise ValueError(
                "seven_days period carries no typed period_days; the clause "
                "period is seven days (GCC 42.2) — refused, nothing stored"
            )
        days = 7
    else:
        if not raw:
            raise ValueError(
                "longer_pm_stated needs period_days as stated by the Project Manager — refused, nothing stored"
            )
        try:
            days = int(raw)
        except ValueError:
            raise ValueError(f"period_days {raw!r} is not a whole number of days — refused, nothing stored") from None
        if days <= 7:
            raise ValueError(
                f"period_days {days} is not longer than the seven days in "
                "GCC 42.2; a longer period stated by the Project Manager "
                "must be more than seven days — refused, nothing stored"
            )
    deadline = (date.fromisoformat(request_date) + timedelta(days=days)).isoformat()
    return basis, days, deadline


QUOTATION_DETAIL_FIELDS = (
    "provided_date",
    "amount",
    "currency",
    "es_risks",
    "pcc_documents_state",
    "pcc_documents",
    "assessment_state",
    "assessment_date",
    "assessment_reference",
)


def _quotation(fields: dict[str, Any], request_date: str) -> dict[str, Any]:
    state = _choice(fields, "quotation_state", QUOTATION_STATES)
    if state == "not_yet":
        carried = [name for name in QUOTATION_DETAIL_FIELDS if str(fields.get(name) or "").strip()]
        if carried:
            raise ValueError(f"not_yet provided quotation carries no {', '.join(carried)} — refused, nothing stored")
        return {
            "quotation_state": state,
            "provided_date": "",
            "amount": "",
            "currency": "",
            "es_risks": "",
            "pcc_documents_state": "",
            "pcc_documents": "",
            "assessment_state": "",
            "assessment_date": "",
            "assessment_reference": "",
        }
    provided_date = _date(fields, "provided_date")
    if provided_date < request_date:
        raise ValueError(
            f"provided_date {provided_date} is before request_date {request_date} — refused, nothing stored"
        )
    raw_amount = str(fields.get("amount") or "").strip()
    if not raw_amount:
        raise ValueError("amount is required — refused, nothing stored")
    amount = parse_decimal(raw_amount, "amount")
    if amount <= 0:
        raise ValueError(f"amount {amount} is not positive — refused, nothing stored")
    currency = _required(fields, "currency")
    es_risks = _required(fields, "es_risks")
    pcc_state = _choice(fields, "pcc_documents_state", PCC_DOCUMENTS_STATES)
    pcc_documents = _optional(fields, "pcc_documents")
    if pcc_state == "specified_in_pcc" and not pcc_documents:
        raise ValueError("specified_in_pcc needs pcc_documents as typed (GCC 42.2) — refused, nothing stored")
    if pcc_state == "none_specified_in_pcc" and pcc_documents:
        raise ValueError("none_specified_in_pcc carries no pcc_documents — refused, nothing stored")
    assessment_state = _choice(fields, "assessment_state", ASSESSMENT_STATES)
    assessment_date = _optional(fields, "assessment_date")
    assessment_reference = _optional(fields, "assessment_reference")
    if assessment_state == "assessed":
        if not assessment_date or not assessment_reference:
            raise ValueError(
                "assessed quotation needs assessment_date and assessment_reference as typed — refused, nothing stored"
            )
        assessment_date = parse_date(assessment_date, "assessment_date")
        if assessment_date < provided_date:
            raise ValueError(
                f"assessment_date {assessment_date} is before provided_date {provided_date} — refused, nothing stored"
            )
    elif assessment_date or assessment_reference:
        raise ValueError(
            "not_yet_assessed quotation carries no assessment_date or assessment_reference — refused, nothing stored"
        )
    return {
        "quotation_state": state,
        "provided_date": provided_date,
        "amount": str(amount),
        "currency": currency,
        "es_risks": es_risks,
        "pcc_documents_state": pcc_state,
        "pcc_documents": pcc_documents,
        "assessment_state": assessment_state,
        "assessment_date": assessment_date,
        "assessment_reference": assessment_reference,
    }


def _timing(row: dict[str, Any]) -> str:
    if row["quotation_state"] != "provided":
        return f"awaiting the quotation by {row['deadline_date']} — against GCC 42.2"
    late = (date.fromisoformat(row["provided_date"]) - date.fromisoformat(row["deadline_date"])).days
    if late > 0:
        return f"provided {row['provided_date']}, late by {late} day(s) after {row['deadline_date']}"
    return f"provided {row['provided_date']}, on time by {row['deadline_date']}"


def variation_quotation_standing(row: dict[str, Any]) -> str:
    """Named standing of one request; awaiting named against the clause."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    assessment = ""
    if row["quotation_state"] == "provided":
        assessment = (
            f", assessed {row['assessment_date']} ({row['assessment_reference']})"
            if row["assessment_state"] == "assessed"
            else ", awaiting the Project Manager's assessment (GCC 42.2)"
        )
    return f"{row['reference']} {row['variation']}: {_timing(row)}{assessment} (GCC 42.2)"


def _list_variation_quotations(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM variation_quotations WHERE contract_id=? ORDER BY request_date, reference, id",
            (contract_id,),
        )
    ]


def _get_variation_quotation(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM variation_quotations WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_variation_quotation(self, entry_id), "variation quotation")


def _history_quotation(quotation: dict[str, Any]) -> str:
    if quotation["quotation_state"] != "provided":
        return "quotation not_yet"
    text = (
        f"quotation provided {quotation['provided_date']} "
        f"{quotation['amount']} {quotation['currency']}; "
        f"ES risks: {quotation['es_risks']}; "
        f"PCC documents {quotation['pcc_documents_state']}"
    )
    if quotation["pcc_documents"]:
        text += f": {quotation['pcc_documents']}"
    if quotation["assessment_state"] == "assessed":
        text += f"; assessed {quotation['assessment_date']} ({quotation['assessment_reference']})"
    else:
        text += "; not_yet_assessed"
    return text


def _create_variation_quotation(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        variation = _required(fields, "variation")
        request_date = _date(fields, "request_date")
        basis, days, deadline = _period(fields, request_date)
        quotation = _quotation(fields, request_date)
        refuse_duplicate_reference(_list_variation_quotations(self, contract_id), reference)
        history = (
            f"variation {variation}; requested {request_date}; "
            f"period {basis} {days} day(s), deadline {deadline}; " + _history_quotation(quotation)
        )
        return insert_entry(
            self.conn,
            "variation_quotations",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                variation,
                request_date,
                basis,
                days,
                deadline,
                quotation["quotation_state"],
                quotation["provided_date"],
                quotation["amount"],
                quotation["currency"],
                quotation["es_risks"],
                quotation["pcc_documents_state"],
                quotation["pcc_documents"],
                quotation["assessment_state"],
                quotation["assessment_date"],
                quotation["assessment_reference"],
                history,
            ),
        )


def _correct_variation_quotation(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        quotation = _quotation(fields, row["request_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected quotation state (was {row['quotation_state']}, "
            + _history_quotation(quotation)
            + f"): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE variation_quotations SET quotation_state=?, "
            "provided_date=?, amount=?, currency=?, es_risks=?, "
            "pcc_documents_state=?, pcc_documents=?, assessment_state=?, "
            "assessment_date=?, assessment_reference=?, history=? WHERE id=?",
            (
                quotation["quotation_state"],
                quotation["provided_date"],
                quotation["amount"],
                quotation["currency"],
                quotation["es_risks"],
                quotation["pcc_documents_state"],
                quotation["pcc_documents"],
                quotation["assessment_state"],
                quotation["assessment_date"],
                quotation["assessment_reference"],
                history,
                entry_id,
            ),
        )
        self.conn.commit()


def _set_variation_quotation_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "variation_quotations",
            _get_variation_quotation(self, entry_id),
            status,
            reason,
            "variation quotation",
        )


def _variation_quotation_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_variation_quotations(self, contract_id) if r["status"] == "standing"]
    provided = [r for r in rows if r["quotation_state"] == "provided"]
    by_currency: dict[str, Decimal] = {}
    for row in provided:
        by_currency[row["currency"]] = by_currency.get(row["currency"], Decimal("0")) + Decimal(row["amount"])
    return {
        "standing": len(rows),
        "provided": len(provided),
        "not_yet": len(rows) - len(provided),
        "seven_days": sum(1 for r in rows if r["period_basis"] == "seven_days"),
        "longer_pm_stated": sum(1 for r in rows if r["period_basis"] == "longer_pm_stated"),
        "on_time": sum(1 for r in provided if r["provided_date"] <= r["deadline_date"]),
        "late": sum(1 for r in provided if r["provided_date"] > r["deadline_date"]),
        "assessed": sum(1 for r in provided if r["assessment_state"] == "assessed"),
        "awaiting_assessment": sum(1 for r in provided if r["assessment_state"] == "not_yet_assessed"),
        "by_currency": by_currency,
    }

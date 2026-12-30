"""Variation decision register (SPD GCC 42.3-42.4).

If the Contractor's quotation is unreasonable, the Project
Manager may order the Variation and make a change to the
Contract Price, which shall be based on the Project Manager's
own forecast of the effects of the Variation on the
Contractor's costs (GCC 42.3).  If the Project Manager decides
that the urgency of varying the work would prevent a quotation
being given and considered without delaying the work, no
quotation shall be given and the Variation shall be treated as
a Compensation Event (GCC 42.4).

Each entry is one Variation decision.  The path is chosen
explicitly with no default.  An unreasonable quotation carries
the quotation reference, a positive Decimal quotation amount
in a named currency, and the order state explicit: ordered
needs the order reference and date (not before the decision
date), a nonzero Decimal forecast change to the Contract
Price in the same currency, and the forecast basis as typed;
not ordered carries none of those and is named against
GCC 42.3.  An urgent variation carries the urgency reason as
typed and no quotation, order, or forecast fields, is named
treated as a Compensation Event against GCC 42.4, and carries
the compensation-event record state explicit: recorded needs
its reference as typed; not yet recorded carries none and is
named awaiting its Compensation Event record.  Cross-path
fields are refused.  Correction of the path and cancel/restore
need a written reason and history is preserved.  Money is
Decimal end to end, stored as TEXT, and quotation and forecast
totals are per currency, separate, never mixed.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_register import refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

PATHS = {
    "unreasonable_quotation": "Unreasonable quotation (GCC 42.3) — تسعيرة غير معقولة",
    "urgent_no_quotation": "Urgent, no quotation (GCC 42.4) — مستعجل من غير تسعيرة",
}

ORDER_STATES = {
    "ordered": "Ordered on the PM forecast — اتطلب بتوقّع مدير المشروع",
    "not_ordered": "Not ordered — لسه ما اتطلبش",
}

COMPENSATION_STATES = {
    "recorded": "Compensation Event recorded — حدث التعويض اتسجل",
    "not_yet_recorded": "Compensation Event not yet recorded — لسه ما اتسجلش",
}

_UNREASONABLE_FIELDS = (
    "quotation_reference",
    "quotation_amount",
    "currency",
    "order_state",
    "order_reference",
    "order_date",
    "forecast_amount",
    "forecast_basis",
)
_URGENT_FIELDS = ("urgency_reason", "compensation_state", "compensation_reference")


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


def _blank() -> dict[str, Any]:
    return {name: "" for name in _UNREASONABLE_FIELDS + _URGENT_FIELDS}


def _decision(fields: dict[str, Any], decision_date: str) -> dict[str, Any]:
    path = _choice(fields, "path", PATHS)
    out = _blank()
    out["path"] = path
    if path == "unreasonable_quotation":
        carried = [name for name in _URGENT_FIELDS if str(fields.get(name) or "").strip()]
        if carried:
            raise ValueError(
                f"unreasonable_quotation carries no {', '.join(carried)} (GCC 42.3) — refused, nothing stored"
            )
        out["quotation_reference"] = _required(fields, "quotation_reference")
        raw_amount = str(fields.get("quotation_amount") or "").strip()
        if not raw_amount:
            raise ValueError("quotation_amount is required — refused, nothing stored")
        amount = parse_decimal(raw_amount, "quotation_amount")
        if amount <= 0:
            raise ValueError(f"quotation_amount {amount} is not positive — refused, nothing stored")
        out["quotation_amount"] = str(amount)
        out["currency"] = _required(fields, "currency")
        order_state = _choice(fields, "order_state", ORDER_STATES)
        out["order_state"] = order_state
        if order_state == "not_ordered":
            carried = [
                name
                for name in ("order_reference", "order_date", "forecast_amount", "forecast_basis")
                if str(fields.get(name) or "").strip()
            ]
            if carried:
                raise ValueError(f"not_ordered carries no {', '.join(carried)} — refused, nothing stored")
            return out
        out["order_reference"] = _required(fields, "order_reference")
        order_date = _date(fields, "order_date")
        if order_date < decision_date:
            raise ValueError(
                f"order_date {order_date} is before decision_date {decision_date} — refused, nothing stored"
            )
        out["order_date"] = order_date
        raw_forecast = str(fields.get("forecast_amount") or "").strip()
        if not raw_forecast:
            raise ValueError(
                "forecast_amount is required: the change to the Contract Price is based on the "
                "Project Manager's own forecast (GCC 42.3) — refused, nothing stored"
            )
        forecast = parse_decimal(raw_forecast, "forecast_amount")
        if forecast == 0:
            raise ValueError("forecast_amount 0 is no change to the Contract Price — refused, nothing stored")
        out["forecast_amount"] = str(forecast)
        out["forecast_basis"] = _required(fields, "forecast_basis")
        return out
    carried = [name for name in _UNREASONABLE_FIELDS if str(fields.get(name) or "").strip()]
    if carried:
        raise ValueError(
            f"urgent_no_quotation carries no {', '.join(carried)}; no quotation shall be given "
            "(GCC 42.4) — refused, nothing stored"
        )
    out["urgency_reason"] = _required(fields, "urgency_reason")
    state = _choice(fields, "compensation_state", COMPENSATION_STATES)
    out["compensation_state"] = state
    reference = _optional(fields, "compensation_reference")
    if state == "recorded" and not reference:
        raise ValueError("recorded Compensation Event needs compensation_reference as typed — refused, nothing stored")
    if state == "not_yet_recorded" and reference:
        raise ValueError("not_yet_recorded carries no compensation_reference — refused, nothing stored")
    out["compensation_reference"] = reference
    return out


def variation_decision_standing(row: dict[str, Any]) -> str:
    """Named standing of one decision; awaiting named against its clause."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["path"] == "unreasonable_quotation":
        if row["order_state"] == "ordered":
            return (
                f"{row['reference']} {row['variation']}: quotation {row['quotation_amount']} "
                f"{row['currency']} unreasonable, ordered {row['order_date']} "
                f"({row['order_reference']}), Contract Price change {row['forecast_amount']} "
                f"{row['currency']} on the Project Manager's own forecast (GCC 42.3)"
            )
        return (
            f"{row['reference']} {row['variation']}: quotation {row['quotation_amount']} "
            f"{row['currency']} unreasonable, not_ordered — the Project Manager may order it "
            "on his own forecast (GCC 42.3)"
        )
    recorded = (
        f"Compensation Event recorded ({row['compensation_reference']})"
        if row["compensation_state"] == "recorded"
        else "awaiting its Compensation Event record"
    )
    return (
        f"{row['reference']} {row['variation']}: urgent, no quotation given, treated as a "
        f"Compensation Event, {recorded} (GCC 42.4)"
    )


def _list_variation_decisions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM variation_decisions WHERE contract_id=? ORDER BY decision_date, reference, id",
            (contract_id,),
        )
    ]


def _get_variation_decision(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM variation_decisions WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_variation_decision(self, entry_id), "variation decision")


def _history_decision(decision: dict[str, Any]) -> str:
    if decision["path"] == "unreasonable_quotation":
        text = (
            f"unreasonable_quotation {decision['quotation_reference']} "
            f"{decision['quotation_amount']} {decision['currency']}; "
            f"order {decision['order_state']}"
        )
        if decision["order_state"] == "ordered":
            text += (
                f" {decision['order_date']} ({decision['order_reference']}), "
                f"forecast change {decision['forecast_amount']} {decision['currency']}; "
                f"basis: {decision['forecast_basis']}"
            )
        return text
    text = f"urgent_no_quotation; urgency: {decision['urgency_reason']}; compensation {decision['compensation_state']}"
    if decision["compensation_reference"]:
        text += f" ({decision['compensation_reference']})"
    return text


_COLUMNS = (
    "path",
    "quotation_reference",
    "quotation_amount",
    "currency",
    "order_state",
    "order_reference",
    "order_date",
    "forecast_amount",
    "forecast_basis",
    "urgency_reason",
    "compensation_state",
    "compensation_reference",
)


def _create_variation_decision(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        variation = _required(fields, "variation")
        decision_date = _date(fields, "decision_date")
        decision = _decision(fields, decision_date)
        refuse_duplicate_reference(_list_variation_decisions(self, contract_id), reference)
        history = f"variation {variation}; decided {decision_date}; " + _history_decision(decision)
        cur = self.conn.execute(
            "INSERT INTO variation_decisions (contract_id, reference, "
            "variation, decision_date, " + ", ".join(_COLUMNS) + ", history) "
            "VALUES (?, ?, ?, ?, " + ", ".join("?" for _ in _COLUMNS) + ", ?)",
            (
                contract_id,
                reference,
                variation,
                decision_date,
                *(decision[name] for name in _COLUMNS),
                history,
            ),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_variation_decision(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        decision = _decision(fields, row["decision_date"])
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected decision path (was {row['path']}, "
            + _history_decision(decision)
            + f"): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE variation_decisions SET " + ", ".join(f"{name}=?" for name in _COLUMNS) + ", history=? WHERE id=?",
            (*(decision[name] for name in _COLUMNS), history, entry_id),
        )
        self.conn.commit()


def _set_variation_decision_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "variation_decisions",
            _get_variation_decision(self, entry_id),
            status,
            reason,
            "variation decision",
        )


def _variation_decision_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_variation_decisions(self, contract_id) if r["status"] == "standing"]
    unreasonable = [r for r in rows if r["path"] == "unreasonable_quotation"]
    urgent = [r for r in rows if r["path"] == "urgent_no_quotation"]
    quotation_by_currency: dict[str, Decimal] = {}
    forecast_by_currency: dict[str, Decimal] = {}
    for row in unreasonable:
        quotation_by_currency[row["currency"]] = quotation_by_currency.get(row["currency"], Decimal("0")) + Decimal(
            row["quotation_amount"]
        )
        if row["order_state"] == "ordered":
            forecast_by_currency[row["currency"]] = forecast_by_currency.get(row["currency"], Decimal("0")) + Decimal(
                row["forecast_amount"]
            )
    return {
        "standing": len(rows),
        "unreasonable_quotation": len(unreasonable),
        "urgent_no_quotation": len(urgent),
        "ordered": sum(1 for r in unreasonable if r["order_state"] == "ordered"),
        "not_ordered": sum(1 for r in unreasonable if r["order_state"] == "not_ordered"),
        "compensation_recorded": sum(1 for r in urgent if r["compensation_state"] == "recorded"),
        "compensation_not_yet": sum(1 for r in urgent if r["compensation_state"] == "not_yet_recorded"),
        "quotation_by_currency": quotation_by_currency,
        "forecast_by_currency": forecast_by_currency,
    }

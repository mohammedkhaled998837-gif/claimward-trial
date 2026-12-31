"""Conditions of labor register (SPD GCC 9.4.2).

The Contractor shall inform the Contractor's Personnel about
(a) any deduction to their payment and the conditions of such
deductions in accordance with the applicable laws or as stated
in the Specification, and (b) their liability to pay personal
income taxes.  Where required by applicable laws or as stated
in the Specification, the Contractor shall provide written
notice of termination of employment and details of severance
payments in a timely manner, and shall have paid all due wages
and entitlements on or before the end of their engagement
(GCC 9.4.2).

Each entry is one personnel group.  Every state is chosen
explicitly, never defaulted, and fields belonging to another
state are refused: deductions apply (basis law/specification
plus written conditions) or none; tax informed (with date) or
not yet; engagement ongoing or ended (with end date);
termination notice not required, given (date plus Decimal
severance), or required not given.  Due wages and paid amount
are Decimal money in a named currency; the paid date is
required exactly when something was paid.  Unpaid, settled,
unpaid-at-engagement-end, paid-late, tax-not-yet and
notice-missing are derived, never typed.  Totals are per
currency and never mixed.  Correction and cancel/restore need
a written reason and history is preserved.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, update_entry

if TYPE_CHECKING:
    from .store import Store

DEDUCTION_STATES = ("deductions_apply", "no_deductions")
DEDUCTION_BASES = ("law", "specification")
TAX_STATES = ("informed", "not_yet")
ENGAGEMENT_STATES = ("ongoing", "ended")
NOTICE_STATES = ("not_required", "given", "required_not_given")


_required = required_field


_optional = partial(text_field, required=False, length="name")


ENTRY_FIELDS = (
    "reference",
    "group_name",
    "informed_date",
    "deduction_state",
    "deduction_basis",
    "deduction_conditions",
    "tax_state",
    "tax_informed_date",
    "engagement_state",
    "engagement_end_date",
    "notice_state",
    "notice_date",
    "severance_amount",
    "currency",
    "due_wages",
    "paid_amount",
    "paid_date",
)


def _choice(fields: dict[str, Any], name: str, allowed: tuple[str, ...]) -> str:
    value = _required(fields, name)
    if value not in allowed:
        raise ValueError(
            f"{name} {value!r} must be one of {', '.join(allowed)}, "
            "chosen explicitly with no default (GCC 9.4.2) — "
            "refused, nothing stored"
        )
    return value


_reason = reason_text


def _money(fields: dict[str, Any], name: str) -> Decimal:
    raw = _required(fields, name)
    value = parse_decimal(raw, name)
    if value < 0:
        raise ValueError(f"{name} {format(value, 'f')} must not be negative — refused, nothing stored")
    return value


def _figures(fields: dict[str, Any]) -> tuple[Decimal, Decimal, str]:
    due = _money(fields, "due_wages")
    paid = _money(fields, "paid_amount")
    paid_date = _optional(fields, "paid_date")
    if paid > 0 and not paid_date:
        raise ValueError(
            "paid_date is required when paid_amount is above zero; "
            "GCC 9.4.2 payment is on or before the end of the "
            "engagement — refused, nothing stored"
        )
    if paid == 0 and paid_date:
        raise ValueError(
            "paid_date is written but paid_amount is 0; a payment date with nothing paid is refused, nothing stored"
        )
    if paid_date:
        paid_date = parse_date(paid_date, "paid_date")
    return due, paid, paid_date


def labor_unpaid(row: dict[str, Any]) -> Decimal:
    """Due wages not yet paid, derived exactly."""
    unpaid = Decimal(row["due_wages"]) - Decimal(row["paid_amount"])
    return unpaid if unpaid > 0 else Decimal("0")


def labor_conditions_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    parts = [f"{row['reference']} ({row['group_name']})"]
    if row["deduction_state"] == "deductions_apply":
        parts.append(f"deductions informed, basis {row['deduction_basis']} (GCC 9.4.2(a))")
    else:
        parts.append("no deductions, personnel informed (GCC 9.4.2(a))")
    if row["tax_state"] == "informed":
        parts.append(f"tax liability informed {row['tax_informed_date']} (GCC 9.4.2(b))")
    else:
        parts.append("tax liability not yet informed (GCC 9.4.2(b))")
    if row["notice_state"] == "given":
        parts.append(
            f"termination notice given {row['notice_date']}, "
            f"severance {row['severance_amount']} {row['currency']} (GCC 9.4.2)"
        )
    elif row["notice_state"] == "required_not_given":
        parts.append("termination notice required but not given (GCC 9.4.2)")
    else:
        parts.append("termination notice not required")
    unpaid = labor_unpaid(row)
    if unpaid > 0:
        label = (
            f"unpaid {format(unpaid.normalize(), 'f')} {row['currency']} "
            f"of due wages {row['due_wages']} {row['currency']}"
        )
        if row["engagement_state"] == "ended":
            label += (
                f"; engagement ended {row['engagement_end_date']} — "
                "all due wages were payable on or before the end "
                "of the engagement (GCC 9.4.2)"
            )
        parts.append(label)
    else:
        label = f"due wages {row['due_wages']} {row['currency']} settled"
        if row["engagement_state"] == "ended" and row["paid_date"] and row["paid_date"] > row["engagement_end_date"]:
            label += (
                f", but paid {row['paid_date']} after the engagement "
                f"end {row['engagement_end_date']} — late (GCC 9.4.2)"
            )
        parts.append(label)
    return "; ".join(parts)


def _list_labor_conditions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM labor_conditions WHERE contract_id=? ORDER BY informed_date, reference, id",
            (contract_id,),
        )
    ]


def _get_labor_condition(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM labor_conditions WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_labor_condition")
def _create_labor_condition(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        group_name = _required(fields, "group_name")
        informed_date = parse_date(_required(fields, "informed_date"), "informed_date")
        deduction_state = _choice(fields, "deduction_state", DEDUCTION_STATES)
        deduction_basis = _optional(fields, "deduction_basis")
        deduction_conditions = _optional(fields, "deduction_conditions")
        if deduction_state == "deductions_apply":
            if deduction_basis not in DEDUCTION_BASES:
                raise ValueError(
                    "deduction_basis must be law or specification; "
                    "GCC 9.4.2(a) deductions are in accordance with "
                    "the applicable laws or as stated in the "
                    "Specification — refused, nothing stored"
                )
            if not deduction_conditions:
                raise ValueError(
                    "deduction_conditions is required; GCC 9.4.2(a) "
                    "personnel are informed of any deduction and "
                    "the conditions of such deductions — refused, "
                    "nothing stored"
                )
        elif deduction_basis or deduction_conditions:
            raise ValueError(
                "deduction basis/conditions are written but deduction_state is no_deductions — refused, nothing stored"
            )
        tax_state = _choice(fields, "tax_state", TAX_STATES)
        tax_informed_date = _optional(fields, "tax_informed_date")
        if tax_state == "informed":
            if not tax_informed_date:
                raise ValueError(
                    "tax_informed_date is required when tax_state is informed (GCC 9.4.2(b)) — refused, nothing stored"
                )
            tax_informed_date = parse_date(tax_informed_date, "tax_informed_date")
        elif tax_informed_date:
            raise ValueError("tax_informed_date is written but tax_state is not_yet — refused, nothing stored")
        engagement_state = _choice(fields, "engagement_state", ENGAGEMENT_STATES)
        engagement_end_date = _optional(fields, "engagement_end_date")
        if engagement_state == "ended":
            if not engagement_end_date:
                raise ValueError(
                    "engagement_end_date is required when the "
                    "engagement has ended; due wages are payable "
                    "on or before that end (GCC 9.4.2) — refused, "
                    "nothing stored"
                )
            engagement_end_date = parse_date(engagement_end_date, "engagement_end_date")
        elif engagement_end_date:
            raise ValueError("engagement_end_date is written but the engagement is ongoing — refused, nothing stored")
        notice_state = _choice(fields, "notice_state", NOTICE_STATES)
        notice_date = _optional(fields, "notice_date")
        severance_raw = _optional(fields, "severance_amount")
        severance = ""
        if notice_state == "given":
            if not notice_date:
                raise ValueError(
                    "notice_date is required when the termination "
                    "notice was given (GCC 9.4.2) — refused, "
                    "nothing stored"
                )
            notice_date = parse_date(notice_date, "notice_date")
            if not severance_raw:
                raise ValueError(
                    "severance_amount is required when the notice "
                    "was given; GCC 9.4.2 notice carries details "
                    "of severance payments, write 0 when none — "
                    "refused, nothing stored"
                )
            severance = format(_money(fields, "severance_amount"), "f")
        elif notice_date or severance_raw:
            raise ValueError(
                f"notice date/severance are written but notice_state is {notice_state} — refused, nothing stored"
            )
        currency = _required(fields, "currency")
        due, paid, paid_date = _figures(fields)
        refuse_duplicate_reference(_list_labor_conditions(self, contract_id), reference)
        return insert_entry(
            self.conn,
            "labor_conditions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                group_name,
                informed_date,
                deduction_state,
                deduction_basis,
                deduction_conditions,
                tax_state,
                tax_informed_date,
                engagement_state,
                engagement_end_date,
                notice_state,
                notice_date,
                severance,
                currency,
                format(due, "f"),
                format(paid, "f"),
                paid_date,
                (
                    f"informed {informed_date}: {deduction_state}, "
                    f"tax {tax_state}, engagement {engagement_state}"
                    f"{' ' + engagement_end_date if engagement_end_date else ''}, "
                    f"notice {notice_state}, due "
                    f"{format(due, 'f')} paid {format(paid, 'f')} "
                    f"{currency}"
                ),
            ),
        )


@archived_guard("labor_conditions", "correct_labor_condition")
def _correct_labor_condition(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_labor_condition(self, entry_id)
        if not row:
            raise ValueError("labor conditions entry not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"entry {row['reference']} is {row['status']} — nothing changed")
        due, paid, paid_date = _figures(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected figures (was due {row['due_wages']} "
            f"paid {row['paid_amount']} {row['currency']}"
            f"{' on ' + row['paid_date'] if row['paid_date'] else ''}): {reason}"
        ).strip()
        update_entry(
            self.conn,
            "labor_conditions",
            ("due_wages", "paid_amount", "paid_date", "history"),
            (format(due, "f"), format(paid, "f"), paid_date, history),
            entry_id,
        )


@archived_guard("labor_conditions", "set_labor_condition_status")
def _set_labor_condition_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "labor_conditions", _get_labor_condition(self, entry_id), status, reason, "labor conditions"
        )


def _labor_conditions_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_labor_conditions(self, contract_id) if r["status"] == "standing"]
    by_currency: dict[str, dict[str, Decimal]] = {}
    for row in rows:
        bucket = by_currency.setdefault(
            row["currency"],
            {
                "due": Decimal("0"),
                "paid": Decimal("0"),
                "unpaid": Decimal("0"),
                "severance": Decimal("0"),
            },
        )
        bucket["due"] += Decimal(row["due_wages"])
        bucket["paid"] += Decimal(row["paid_amount"])
        bucket["unpaid"] += labor_unpaid(row)
        if row["severance_amount"]:
            bucket["severance"] += Decimal(row["severance_amount"])
    return {
        "standing": len(rows),
        "settled": sum(1 for r in rows if labor_unpaid(r) == 0),
        "unpaid_entries": sum(1 for r in rows if labor_unpaid(r) > 0),
        "tax_not_yet": sum(1 for r in rows if r["tax_state"] == "not_yet"),
        "notice_missing": sum(1 for r in rows if r["notice_state"] == "required_not_given"),
        "by_currency": by_currency,
    }

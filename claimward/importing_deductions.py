"""Consultant-deduction file parsing.

Each deduction names its item (for a quantity deduction), its
quantity and/or amount -- which must reconcile at the item rate --
and a written reason; a deduction without a reason is not recorded.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import Any

from .importing_table import (
    _canonical_codes,
    _cell,
    _code_key,
    _code_text,
    _is_blank_row,
    open_table,
    parse_file_number,
)
from .money import ZERO


def parse_deductions(
    filename: str | None,
    data: bytes,
    known_codes: Iterable[object],
    encoding: str = "utf-8",
    expected_claim_no: int | None = None,
    rates: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Consultant deductions: item, qty and/or amount, written reason."""
    table, mapping, info, open_errors = open_table(filename, data, encoding)
    if open_errors is not None:
        return [], open_errors, info
    has_reason = any(f in mapping for f in ("reason", "reason_ar", "reason_en"))
    if not has_reason:
        return [], [{"row": 1, "message": "missing column: reason (reason_ar/reason_en)"}], info
    known = _canonical_codes(known_codes)
    rates = {known.get(_code_key(c)) or str(c).strip(): v for c, v in (rates or {}).items()} or None
    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for offset, raw in enumerate(table[1:], start=2):
        if _is_blank_row(raw):
            continue
        code: str | None = _code_text(_cell(raw, mapping, "code"))
        row_errors = []
        if code and _code_key(code) not in known:
            row_errors.append(f"unknown item_code {code!r} for this contract")
        elif code and known[_code_key(code)] is None:
            row_errors.append(
                f"ambiguous item_code {code!r}: this contract already "
                "holds items differing only in letter case, spaces or "
                "zero-width characters; fix the "
                "item codes before importing deductions"
            )
        elif code:
            code = known[_code_key(code)]
        claim_no = _cell(raw, mapping, "claim_no")
        if "claim_no" in mapping and claim_no is None:
            row_errors.append("missing claim_no — empty cell, never inferred as the next claim number")
        if claim_no is not None and expected_claim_no is not None:
            try:
                if int(parse_file_number(claim_no, "claim_no")) != expected_claim_no:
                    row_errors.append(f"claim_no {claim_no} does not match claim {expected_claim_no}")
            except ValueError as exc:
                row_errors.append(str(exc))
        qty = amount = ZERO
        for field, label in (("qty_deducted", "quantity_deducted"), ("amount_deducted", "amount_deducted")):
            if _cell(raw, mapping, field) is not None:
                try:
                    value = parse_file_number(_cell(raw, mapping, field), label)
                    if value < 0:
                        row_errors.append(f"negative {label}: {value}")
                    elif field == "qty_deducted":
                        qty = value
                    else:
                        amount = value
                except ValueError as exc:
                    row_errors.append(str(exc))
        # Cross-checks when the file states them (fixture deduction file).
        claimed_cum = _cell(raw, mapping, "cum_qty")
        certified_cum = _cell(raw, mapping, "certified_cum_qty")
        if claimed_cum is not None and certified_cum is not None:
            try:
                claimed_v = parse_file_number(claimed_cum, "claimed cumulative")
                certified_v = parse_file_number(certified_cum, "certified cumulative")
                if claimed_v - qty != certified_v:
                    row_errors.append(
                        f"claimed cumulative {claimed_v} − deducted {qty} ≠ certified cumulative {certified_v}"
                    )
            except ValueError as exc:
                row_errors.append(str(exc))
        if qty and not code:
            row_errors.append(
                "quantity_deducted without item_code — a quantity "
                "deduction must name its item, otherwise it would "
                "vanish at certification"
            )
        rate_value = _cell(raw, mapping, "rate")
        if qty and amount:
            # Quantity and amount state one deduction: they must
            # reconcile at the item's rate, never show one figure
            # and deduct another.
            try:
                if rate_value is not None:
                    rate_v = parse_file_number(rate_value, "rate")
                elif rates and code in rates:
                    rate_v = Decimal(rates[code])
                else:
                    rate_v = None
                if rate_v is not None and abs(qty * rate_v - amount) > Decimal("0.01"):
                    row_errors.append(f"amount_deducted {amount} ≠ quantity_deducted {qty} × rate {rate_v}")
            except ValueError as exc:
                row_errors.append(str(exc))
        reason_parts = [
            str(_cell(raw, mapping, f)).strip() for f in ("reason_ar", "reason", "reason_en") if _cell(raw, mapping, f)
        ]
        reason = " — ".join(reason_parts)
        if not reason:
            row_errors.append(
                "missing reason (سبب الخصم) — empty cell; a deduction without a written reason is not recorded"
            )
        if qty == 0 and amount == 0 and not row_errors:
            row_errors.append("deduction has neither quantity nor amount")
        if row_errors:
            errors.extend({"row": offset, "message": m} for m in row_errors)
            continue
        rows.append(
            {"code": code or None, "qty_deducted": qty, "amount_deducted": amount, "reason": reason, "row": offset}
        )
    if not rows and not errors:
        errors.append({"row": 0, "message": "no deduction rows found — 0 imported"})
    return rows, errors, info

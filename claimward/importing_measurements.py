"""Measurement-file parsing and measurement-sheet sanity.

One row per item per claim; the cumulative quantity must reconcile
with the previous certified position, a negative current quantity is
a correction that must reconcile and carry a written reason, and the
sheet behind the quantity (location, dimensions, count) is checked
for caps and internal agreement.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from decimal import Decimal
from typing import Any, cast

from .importing_table import (
    _canonical_codes,
    _cell,
    _code_key,
    _code_text,
    _is_blank_row,
    open_table,
    parse_date,
    parse_file_number,
)
from .store_identity import MAX_TITLE_CHARS

MAX_SHEET_SHORT_CHARS = 300
MAX_SHEET_COUNT = 1_000_000


def _sheet_decimal(text: object) -> Decimal | None:
    try:
        value = Decimal(str(text).strip())
    except Exception:
        return None
    return value if value.is_finite() else None


def sheet_field_errors(location: object, dimensions: object, count: object, measured_by: object) -> list[str]:
    """Short-field caps and count sanity for one measurement sheet.

    The sheet is the evidence behind the claimed quantity (breaker
    369): a 100,369-character location and a count of -3 were stored
    silently.  Every error names the field and the actual value.
    """
    errors = []
    for label, value in (("location", location), ("dimensions", dimensions), ("measured_by", measured_by)):
        text = str(value or "")
        if len(text) > MAX_SHEET_SHORT_CHARS:
            errors.append(
                f"رفض — ملف الحصر: {label} في ورقة الحصر {len(text)} حرف، فوق حد {MAX_SHEET_SHORT_CHARS} حرف؛ قصّره ومفيش حاجة اتحفظت. measurement sheet {label} is {len(text)} characters, "
                f"over the {MAX_SHEET_SHORT_CHARS}-character limit; "
                "shorten it, nothing was saved"
            )
    count_text = str(count or "").strip()
    if count_text:
        count_value = _sheet_decimal(count_text)
        if count_value is None:
            errors.append(
                f"رفض — ملف الحصر: العدد {count_text!r} مش رقم؛ اكتب العدد رقم صريح أو سيبه فاضي ومفيش حاجة اتحفظت. measurement sheet count {count_text!r} is not a "
                "number; write the count as a plain number or leave "
                "it empty, nothing was saved"
            )
        elif count_value <= 0:
            errors.append(
                f"رفض — ملف الحصر: العدد {count_text} مش موجب؛ عدد القطع ما يكونش صفر ولا سالب ومفيش حاجة اتحفظت. measurement sheet count {count_text} is not "
                "positive; a count of pieces cannot be zero or "
                "negative, nothing was saved"
            )
        elif count_value != count_value.to_integral_value():
            errors.append(
                f"رفض — ملف الحصر: العدد {count_text} مش رقم صحيح؛ عدد القطع ما يكونش كسر ومفيش حاجة اتحفظت. measurement sheet count {count_text} is not a "
                "whole number; a count of pieces cannot be a "
                "fraction, nothing was saved"
            )
        elif count_value > MAX_SHEET_COUNT:
            shown = count_text if len(count_text) <= 30 else (f"{len(count_text)} characters")
            errors.append(
                f"رفض — ملف الحصر: العدد {shown} فوق حد {MAX_SHEET_COUNT} لعدد القطع؛ صحح العدد ومفيش حاجة اتحفظت. measurement sheet count {shown} is over the "
                f"{MAX_SHEET_COUNT} limit for a count of pieces; "
                "correct the count, nothing was saved"
            )
    return errors


def sheet_dimensions_mismatch(dimensions: object, count: object, quantity: object) -> str | None:
    """Message when numeric dimensions x count != quantity, else None.

    Only dimensions that parse cleanly as numbers joined by x (2x3x4)
    are checked, and only when a count is written — free-text
    dimensions (rebar notes) and a blank count are never guessed at.
    Rounding to the sheet's decimals is allowed; anything beyond is
    named with both numbers so the engineer fixes the sheet or
    confirms a real reason such as unit conversion.
    """
    dims_text = str(dimensions or "").strip()
    count_text = str(count or "").strip()
    if not dims_text or not count_text:
        return None
    count_value = _sheet_decimal(count_text)
    quantity_value = _sheet_decimal(quantity)
    if count_value is None or count_value <= 0 or quantity_value is None or quantity_value <= 0:
        return None
    parts = re.split(r"[xX×*]", dims_text)
    if not 1 <= len(parts) <= 4:
        return None
    product = Decimal(1)
    for part in parts:
        value = _sheet_decimal(part)
        if value is None or value <= 0:
            return None
        product *= value
    # Sheets are written both ways: dimensions already totalling the
    # quantity with the count beside them (8x5, count 2, quantity 40),
    # and dimensions per piece multiplied by the count.  Either
    # reading agreeing with the quantity is a consistent sheet;
    # neither agreeing (2x3x4, count 1, quantity 999) is the mistake.
    for computed in (product, product * count_value):
        tolerance = max(Decimal("0.01"), computed * Decimal("0.001"))
        if abs(computed - quantity_value) <= tolerance:
            return None
    return (
        f"measurement sheet dimensions {dims_text} = "
        f"{format(product.normalize(), 'f')} (x count {count_value} = "
        f"{format((product * count_value).normalize(), 'f')}), but "
        f"the quantity written is {quantity_value}; correct the "
        "dimensions, count or quantity — or confirm explicitly if a "
        "unit conversion explains the difference; nothing was saved"
    )


def parse_measurements(
    filename: str | None,
    data: bytes,
    known_codes: Iterable[object],
    encoding: str = "utf-8",
    expected_claim_no: int | None = None,
    previous_quantities: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Parse one claim's measurement file.  Returns (rows, errors, info).

    One row per item: a duplicate item in the same claim file is an
    error.  ``quantity_current`` is required; the cumulative measured
    quantity, when present, must not be less than the current quantity
    and must agree with previous certified + current.
    """
    table, mapping, info, open_errors = open_table(filename, data, encoding)
    if open_errors is not None:
        return [], open_errors, info
    errors = []
    if "code" not in mapping:
        errors.append(
            {
                "row": 1,
                "message": "رفض — ملف الحصر: عمود item_code (كود البند) ناقص. missing column: item_code (كود البند)",
            }
        )
    if "current_qty" not in mapping:
        errors.append(
            {
                "row": 1,
                "message": "رفض — ملف الحصر: عمود quantity_current (كمية حالية) ناقص. missing column: quantity_current (كمية حالية)",
            }
        )
    if errors:
        return [], errors, info
    known = _canonical_codes(known_codes)
    previous_quantities = {known.get(_code_key(c)) or str(c).strip(): v for c, v in (previous_quantities or {}).items()}
    rows: list[dict[str, Any]] = []
    seen: dict[str, int] = {}
    file_claim_no = None
    for offset, raw in enumerate(table[1:], start=2):
        if _is_blank_row(raw):
            continue
        code = _code_text(_cell(raw, mapping, "code"))
        row_errors = []
        if not code:
            row_errors.append("رفض — ملف الحصر: item_code ناقص — الخانة فاضية. missing item_code — empty cell")
        elif _code_key(code) not in known:
            row_errors.append(
                f"رفض — ملف الحصر: item_code {code!r} مش معروف (مش في المقايسة ولا أي أمر تغيير معتمد). unknown item_code {code!r} (not in the BOQ or any approved variation order)"
            )
        elif known[_code_key(code)] is None:
            row_errors.append(
                f"رفض — ملف الحصر: item_code {code!r} ملتبس: العقد فيه بنود بتختلف بس في حالة الحروف أو المسافات أو حروف العرض الصفري؛ صلّح أكواد البنود قبل استيراد الحصر. ambiguous item_code {code!r}: this contract already "
                "holds items differing only in letter case, spaces or "
                "zero-width characters; fix the "
                "item codes before importing measurements"
            )
        else:
            # Land on the item's own spelling, whatever case the
            # file used.  The elif above refused the ambiguous
            # (None) spelling, so this is the item's own code.
            code = cast(str, known[_code_key(code)])
            if code in seen:
                # Reported even when the row has other errors too: all
                # errors at once.
                row_errors.append(
                    f"رفض — ملف الحصر: البند {code!r} متكرر في ملف الحصر في المستخلص ده، وأول مرة في سطر {seen[code]}. duplicate measurement for item {code!r} in this claim (first occurrence row {seen[code]})"
                )
            else:
                seen[code] = offset
        claim_no = _cell(raw, mapping, "claim_no")
        if "claim_no" in mapping and claim_no is None:
            row_errors.append(
                "رفض — ملف الحصر: claim_no ناقص — الخانة فاضية ومش هيتستنتج رقم المستخلص الجاي. missing claim_no — empty cell, never inferred as the next claim number"
            )
        if claim_no is not None:
            try:
                claim_no_value = int(parse_file_number(claim_no, "claim_no"))
            except ValueError as exc:
                row_errors.append(str(exc))
                claim_no_value = None
            if claim_no_value is not None:
                if expected_claim_no is not None and claim_no_value != expected_claim_no:
                    row_errors.append(
                        f"رفض — ملف الحصر: claim_no {claim_no} مش مطابق للمستخلص {expected_claim_no} اللي الملف بيستورد فيه. claim_no {claim_no} does not match claim {expected_claim_no} this file is being imported into"
                    )
                elif expected_claim_no is None:
                    # Checking a file before any claim exists: the file
                    # must still name one claim consistently.
                    if file_claim_no is None:
                        file_claim_no = claim_no_value
                    elif claim_no_value != file_claim_no:
                        row_errors.append(
                            f"رفض — ملف الحصر: claim_no {claim_no} مختلف عن claim_no {file_claim_no} اللي قبله في الملف؛ ملف الحصر الواحد لمستخلص واحد. claim_no {claim_no} differs from claim_no "
                            f"{file_claim_no} earlier in this file; one "
                            "measurement file carries one claim"
                        )
        current = cum = None
        try:
            current = parse_file_number(_cell(raw, mapping, "current_qty"), "quantity_current (كمية حالية)")
        except ValueError as exc:
            row_errors.append(str(exc))
        if "cum_qty" in mapping and _cell(raw, mapping, "cum_qty") is None:
            row_errors.append(
                "رفض — ملف الحصر: cumulative_measured_quantity ناقص — الخانة فاضية ومش هيتنسخ من الحالي. missing cumulative_measured_quantity — empty cell, never copied from current"
            )
        if _cell(raw, mapping, "cum_qty") is not None:
            try:
                cum = parse_file_number(_cell(raw, mapping, "cum_qty"), "cumulative_measured_quantity")
                if cum < 0:
                    row_errors.append(
                        f"رفض — ملف الحصر: الكمية التراكمية {cum} تحت الصفر — التراجع ما يعدّيش اللي اتعتمد قبل كده. cumulative quantity {cum} is below zero — a "
                        "reversal cannot exceed what was previously "
                        "certified"
                    )
            except ValueError as exc:
                row_errors.append(str(exc))
        if current is not None and cum is not None and cum < current:
            row_errors.append(
                f"رفض — ملف الحصر: cumulative_measured_quantity ({cum}) أقل من quantity_current ({current}). cumulative_measured_quantity ({cum}) less than quantity_current ({current})"
            )
        if current is not None and cum is not None and code in previous_quantities:
            expected_cum = Decimal(previous_quantities[code]) + current
            if cum != expected_cum:
                row_errors.append(
                    f"رفض — ملف الحصر: التراكمي cumulative_measured_quantity ({cum}) لا يساوي السابق المعتمد ({previous_quantities[code]}) + الحالي quantity_current ({current}) = {expected_cum}. cumulative_measured_quantity ({cum}) does not equal "
                    f"previous certified ({previous_quantities[code]}) + "
                    f"quantity_current ({current}) = {expected_cum}"
                )
        measured_on = ""
        if "measured_on" in mapping and _cell(raw, mapping, "measured_on") is None:
            row_errors.append(
                "رفض — ملف الحصر: measured_date ناقص — الخانة فاضية ومش هتتملي بتاريخ النهارده. missing measured_date — empty cell, never filled with today's date"
            )
        if _cell(raw, mapping, "measured_on") is not None:
            try:
                measured_on = parse_date(_cell(raw, mapping, "measured_on"), "measured_date")
            except ValueError as exc:
                row_errors.append(str(exc))
        notes_value = _cell(raw, mapping, "reason")
        notes_length = len(str(notes_value or ""))
        if notes_length > MAX_TITLE_CHARS:
            # Same cap the screen form enforces: a paste accident in
            # the file is refused by name, not stored silently.
            row_errors.append(
                f"رفض — ملف الحصر: ملاحظات ورقة الحصر {notes_length} حرف، فوق حد {MAX_TITLE_CHARS} حرف؛ قصّرها ومفيش حاجة اتحفظت. measurement sheet notes are {notes_length} characters, "
                f"over the {MAX_TITLE_CHARS}-character limit; "
                "shorten them, nothing was saved"
            )
        # Sheet sanity: short-field caps, a positive
        # count, and numeric dimensions x count agreeing with the
        # quantity.  A negative current quantity is a correction
        # governed below, so the dimensions check skips it.
        row_errors.extend(
            sheet_field_errors(
                _cell(raw, mapping, "location"),
                _cell(raw, mapping, "dimensions"),
                _cell(raw, mapping, "count"),
                _cell(raw, mapping, "measured_by"),
            )
        )
        mismatch = sheet_dimensions_mismatch(_cell(raw, mapping, "dimensions"), _cell(raw, mapping, "count"), current)
        if mismatch:
            row_errors.append(mismatch)
        needs_confirmation = False
        if current is not None and current < 0:
            # A negative current quantity is a correction of previously
            # certified work (GCC 44.6) only when it reconciles with
            # the certified previous quantity and carries a written
            # reason; then the user confirms it.  Anything else is an
            # error with its row number, even when a note is present.
            previous_qty = previous_quantities.get(code)
            reconciles = (
                previous_qty is not None and cum is not None and Decimal(previous_qty) + current == cum and cum >= 0
            )
            if reconciles and notes_value:
                needs_confirmation = True
            elif reconciles:
                row_errors.append(
                    "رفض — ملف الحصر: quantity_current السالب محتاج سبب مكتوب: اكتب سبب السالب في الملاحظات (notes) — تصحيح شغل معتمد قبل كده (GCC 44.6) لازم يقول ليه. negative quantity_current requires a written reason "
                    "(notes) — correction of previously certified work "
                    "(GCC 44.6) must say why"
                )
            elif cum is None or cum >= 0:
                row_errors.append(
                    f"رفض — ملف الحصر: quantity_current السالب ({current}) للبند {code!r} مش متطابق مع الكمية المعتمدة قبل كده؛ تراجع شغل معتمد لازم يبيّن السابق + الحالي = التراكمي مع سبب مكتوب (GCC 44.6). negative quantity_current ({current}) for item "
                    f"{code!r} does not reconcile with the previous "
                    "certified quantity; a reversal of previously "
                    "certified work must state previous + current = "
                    "cumulative with a written reason (GCC 44.6)"
                )
        if row_errors:
            errors.extend({"row": offset, "message": m} for m in row_errors)
            continue
        notes = notes_value
        rows.append(
            {
                "code": code,
                "current_qty": current,
                "cum_qty": cum,
                "location": str(_cell(raw, mapping, "location") or ""),
                "dimensions": str(_cell(raw, mapping, "dimensions") or ""),
                "count": str(_cell(raw, mapping, "count") or ""),
                "measured_on": measured_on,
                "measured_by": str(_cell(raw, mapping, "measured_by") or ""),
                "notes": str(notes or ""),
                "needs_confirmation": needs_confirmation,
                "row": offset,
            }
        )
    if not rows and not errors:
        errors.append(
            {
                "row": 0,
                "message": "رفض — ملف الحصر: مفيش سطور حصر في الملف — 0 اتستورد. no measurement rows found — 0 imported",
            }
        )
    return rows, errors, info

"""Shared field readers for the register store modules.

Every register reads typed fields the same way: a required field
that is blank is refused by name, an over-long value is refused by
name, a choice must be made explicitly, and nothing is guessed or
defaulted.  The wording of each refusal is part of the screen the
engineer reads, so the variants that exist in the registers are
kept as named options here instead of copied function bodies.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_identity import name_too_long, reason_too_long

_WHOLE = re.compile(r"^[0-9]+$")


def _value(fields: dict[str, Any], name: str) -> str:
    return str(fields.get(name) or "").strip()


def _check_length(kind: str, name: str, value: str) -> None:
    too_long = name_too_long(name, value) if kind == "name" else reason_too_long(name, value)
    if too_long:
        raise ValueError(too_long)


def required_field(
    fields: dict[str, Any],
    name: str,
    label: str | None = None,
    *,
    check_length: bool = True,
    recorded: bool = False,
    label_in_message: bool = False,
) -> str:
    """A required typed field, refused by name when blank."""
    value = _value(fields, name)
    shown = label if (label_in_message and label is not None) else name
    if not value:
        if recorded:
            raise ValueError(
                f"رفض — {shown} مطلوب — اكتبه كما هو مسجل ومفيش حاجة اتحفظت. "
                f"{shown} is required — write it as recorded; refused, nothing stored"
            )
        raise ValueError(f"رفض — {shown} مطلوب ومفيش حاجة اتحفظت. {shown} is required — refused, nothing stored")
    if check_length:
        _check_length("name", label or name, value)
    return value


def reason_text(reason: Any, *, ascii_comma: bool = False) -> str:
    """A written reason, refused when blank."""
    text = str(reason or "").strip()
    if not text:
        comma = "," if ascii_comma else "،"
        raise ValueError(f"رفض — السبب مطلوب ومفيش حاجة اتغيرت — reason is required{comma} nothing changed")
    _check_length("reason", "reason", text)
    return text


def reason_field(fields: dict[str, Any], label: str = "reason", *, arabic_required: bool = False) -> str:
    """The reason field of a form, refused when blank."""
    if arabic_required:
        return reason_text(_value(fields, "reason"))
    reason = required_field(fields, "reason", check_length=False)
    _check_length("reason", label, reason)
    return reason


def text_field(
    fields: dict[str, Any],
    name: str,
    *,
    required: bool = True,
    recorded: bool = False,
    length: str = "reason",
) -> str:
    """A typed text field with a length limit, refused when blank if required."""
    value = _value(fields, name)
    if not value:
        if required and recorded:
            raise ValueError(
                f"{name}: الحقل مطلوب — اكتبه كما هو مسجل؛ مفيش حاجة اتحفظت — {name} is required — write it as recorded; refused, nothing stored"
            )
        if required:
            raise ValueError(f"{name}: الحقل مطلوب؛ مفيش حاجة اتحفظت — {name} is required — refused, nothing stored")
        return value
    _check_length(length, name, value)
    return value


def whole_field(fields: dict[str, Any], name: str, *, style: str = "number") -> int:
    """A whole number as typed; negative or non-whole refused by name."""
    value = _value(fields, name)
    if style == "count":
        if not value or not value.isdigit():
            raise ValueError(
                f"رفض — {name} {value!r} مش عدد صحيح ومفيش حاجة اتحفظت. "
                f"{name} {value!r} is not a whole count — refused, nothing stored"
            )
        return int(value)
    if not value:
        raise ValueError(f"{name}: الحقل مطلوب؛ مفيش حاجة اتحفظت — {name} is required — refused, nothing stored")
    if not _WHOLE.match(value):
        raise ValueError(
            f"رفض — {name} {value!r} مش رقم صحيح ومفيش حاجة اتحفظت. "
            f"{name} {value!r} is not a whole number — refused, nothing stored"
        )
    return int(value)


def iso_or_compact_date(raw: str) -> date:
    """Parse YYYY-MM-DD or compact YYYYMMDD, the same on every Python.

    ``date.fromisoformat`` accepts the compact form only from 3.11, so
    screens that promise it parse the eight digits explicitly; any
    other shape, and impossible dates, raise ValueError.
    """
    text = str(raw or "").strip()
    if re.fullmatch(r"[0-9]{8}", text):
        return date(int(text[0:4]), int(text[4:6]), int(text[6:8]))
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        return date.fromisoformat(text)
    raise ValueError(f"التاريخ {raw!r} مش تاريخ صالح بصيغة YYYY-MM-DD — {raw!r} is not a YYYY-MM-DD date")


def date_field(
    fields: dict[str, Any],
    name: str,
    required: bool = True,
    *,
    parser: str = "parse",
    recorded: bool = False,
    changed: bool = False,
    blank_is_invalid: bool = False,
) -> str:
    """A typed date; blank refused by name when required, else blank."""
    raw = _value(fields, name)
    if not raw and not blank_is_invalid:
        if not required:
            return ""
        if recorded:
            raise ValueError(
                f"{name}: التاريخ مطلوب — اكتبه كما هو مسجل؛ مفيش حاجة اتحفظت — {name} is required — write it as recorded; refused, nothing stored"
            )
        if changed:
            raise ValueError(f"{name}: التاريخ مطلوب؛ مفيش حاجة اتغيرت — {name} is required — refused, nothing changed")
        raise ValueError(f"{name}: التاريخ مطلوب؛ مفيش حاجة اتحفظت — {name} is required — refused, nothing stored")
    if parser == "parse":
        return parse_date(raw, name)
    try:
        date.fromisoformat(raw)
    except ValueError:
        raise ValueError(
            f"{name}: التاريخ {raw!r} مش تاريخ صالح بصيغة YYYY-MM-DD؛ مفيش حاجة اتحفظت — {name} {raw!r} is not a YYYY-MM-DD date — refused, nothing stored"
        ) from None
    return raw


def recorded_date_field(fields: dict[str, Any], name: str, *, required: bool) -> date | None:
    """A typed date as recorded; blank is None unless required."""
    raw = _value(fields, name)
    if not raw:
        if required:
            raise ValueError(
                f"{name}: التاريخ مطلوب — اكتبه كما هو مسجل؛ مفيش حاجة اتحفظت — {name} is required — write it as recorded; refused, nothing stored"
            )
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValueError(
            f"{name}: التاريخ {raw!r} لازم يكون تاريخًا صالحًا بصيغة YYYY-MM-DD؛ مفيش حاجة اتحفظت — {name} {raw!r} must be a date YYYY-MM-DD — refused, nothing stored"
        ) from None


def optional_date_field(fields: dict[str, Any], name: str) -> str | None:
    """A typed date that may stay blank; blank is None, never guessed."""
    raw = _value(fields, name)
    if not raw:
        return None
    return parse_date(raw, name)


def choice_field(
    fields: dict[str, Any],
    name: str,
    choices: Any,
    *,
    style: str = "dict",
    note: str = "",
) -> str:
    """An explicit choice; anything else refused by name, never guessed."""
    if style == "tuple_slash_required":
        value = required_field(fields, name, check_length=False)
        if value not in choices:
            raise ValueError(
                f"{name} {value!r} is not one of {' / '.join(choices)} — choose explicitly, refused, nothing stored"
            )
        return value
    value = _value(fields, name)
    if value in choices:
        return value
    if style == "dict":
        message = (
            f"{name} must be chosen explicitly as one of {sorted(choices)} (got {value!r}) — refused, nothing stored"
        )
    elif style == "dict_never_guessed":
        message = (
            f"{name} must be chosen explicitly as one of {sorted(choices)} "
            f"(got {value!r}); it is never guessed — refused, nothing stored"
        )
    elif style == "tuple_or_assumed":
        message = (
            f"{name} must be chosen explicitly as {' or '.join(choices)} "
            f"(got {value!r}); it is never assumed — refused, nothing stored"
        )
    elif style == "tuple_or_note":
        message = (
            f"{name} must be chosen explicitly as {' or '.join(choices)} "
            f"(got {value!r}) ({note}) — refused, nothing stored"
        )
    elif style == "tuple_slash_note":
        message = (
            f"{name} must be chosen explicitly as {' / '.join(choices)} "
            f"(got {value!r}) ({note}) — refused, nothing stored"
        )
    else:  # pragma: no cover - styles are fixed at each call site
        raise AssertionError(style)
    raise ValueError(message)


def blank_field(fields: dict[str, Any], name: str, note: str) -> str:
    """A field that must stay blank for this choice; filled is refused."""
    value = _value(fields, name)
    if value:
        raise ValueError(f"{name} must stay blank {note} — refused, nothing stored")
    return value


def money_field(fields: dict[str, Any], name: str, *, positive: str = "") -> Decimal:
    """A typed decimal amount; blank or non-finite refused by name."""
    value = _value(fields, name)
    if not value:
        raise ValueError(f"{name}: الحقل مطلوب؛ مفيش حاجة اتحفظت — {name} is required — refused, nothing stored")
    try:
        amount = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"{name} {value!r} is not a decimal amount — refused, nothing stored") from None
    if positive == "finite_positive":
        if not amount.is_finite() or amount <= 0:
            raise ValueError(f"{name} {value!r} must be a positive amount — refused, nothing stored")
        return amount
    if not amount.is_finite():
        raise ValueError(f"{name} {value!r} is not a finite amount — refused, nothing stored")
    if positive == "positive_after" and amount <= 0:
        raise ValueError(f"{name} {format(amount, 'f')} is not positive — refused, nothing stored")
    return amount


def supervision_counts(fields: dict[str, Any]) -> tuple[int, int, int]:
    """Days worked and full/partial inspection counts as typed."""
    return (
        whole_field(fields, "days_worked"),
        whole_field(fields, "full_inspections"),
        whole_field(fields, "partial_inspections"),
    )


def supervision_reports(fields: dict[str, Any], required_message: str) -> tuple[str, str]:
    """Reports state chosen explicitly; not_reported carries no text."""
    state = _value(fields, "reports_state")
    if state not in ("reported", "not_reported"):
        raise ValueError(
            f"reports_state must be chosen explicitly as reported "
            f"or not_reported (got {state!r}); the reports "
            "standing is never assumed — refused, nothing stored"
        )
    text = _value(fields, "reports")
    if state == "not_reported":
        if text:
            raise ValueError(
                "not_reported carries no reports text; name it reported or clear the text — refused, nothing stored"
            )
        return state, ""
    if not text:
        raise ValueError(required_message)
    _check_length("reason", "reports", text)
    return state, text


def incident_state_field(fields: dict[str, Any], effective_date: str) -> tuple[str, str, str, str]:
    """Incident state chosen explicitly; occurred carries its details."""
    state = _value(fields, "incident_state")
    if state not in ("none", "occurred"):
        raise ValueError(
            f"incident_state must be chosen explicitly as none or occurred (got {state!r}) — refused, nothing stored"
        )
    incident_date = date_field(fields, "incident_date", required=False, parser="iso")
    description = _value(fields, "incident_description")
    action = _value(fields, "incident_action")
    if state == "occurred" and (not incident_date or not description or not action):
        raise ValueError(
            "incident occurred requires incident_date, "
            "incident_description and incident_action together — "
            "refused, nothing stored"
        )
    if state == "none" and (incident_date or description or action):
        raise ValueError(
            "no incident recorded carries no incident_date, "
            "incident_description or incident_action; name it "
            "occurred or clear all three — refused, nothing stored"
        )
    if incident_date and incident_date < effective_date:
        raise ValueError(
            f"incident_date {incident_date} is before effective_date {effective_date} — refused, nothing stored"
        )
    for name, value in (("incident_description", description), ("incident_action", action)):
        if value:
            _check_length("name", name, value)
    return state, incident_date, description, action


def follow_up_field(fields: dict[str, Any], clause: str) -> tuple[str, str]:
    """Follow-up state chosen explicitly; not_yet carries no text."""
    state = _value(fields, "follow_up_state")
    if state not in ("done", "not_yet"):
        raise ValueError(
            f"follow_up_state must be chosen explicitly as done "
            f"or not_yet (got {state!r}); the follow-up "
            "standing is never assumed — refused, nothing stored"
        )
    follow_up = _value(fields, "follow_up")
    if state == "not_yet":
        if follow_up:
            raise ValueError(
                "not_yet carries no follow-up text; name it done or clear the text — refused, nothing stored"
            )
        return state, ""
    if not follow_up:
        raise ValueError(f"done requires the follow-up ({clause}) — refused, nothing stored")
    _check_length("reason", "follow_up", follow_up)
    return state, follow_up


def compliance_entry(fields: dict[str, Any], clause: str) -> tuple[str, str, str, str, str]:
    """Compliance requirement and status; statement or issues/actions."""
    requirement = required_field(fields, "requirement")
    status = _value(fields, "compliance_status")
    if status not in ("compliant", "issues"):
        raise ValueError(
            f"compliance_status must be chosen explicitly as compliant "
            f"or issues (got {status!r}); statement of compliance or "
            "listing of issues and actions taken (or to be taken) "
            f"({clause}) — refused, nothing stored"
        )
    note = f"for this compliance status ({clause})"
    if status == "compliant":
        statement = text_field(fields, "compliance_statement")
        issues = blank_field(fields, "issues", note)
        actions = blank_field(fields, "actions", note)
    else:
        statement = blank_field(fields, "compliance_statement", note)
        issues = text_field(fields, "issues")
        actions = text_field(fields, "actions")
    return requirement, status, statement, issues, actions


def review_state_field(fields: dict[str, Any], effective_date: str, state_message: str) -> tuple[str, str, str]:
    """Review state chosen explicitly; reviewed carries date and result."""
    state = _value(fields, "review_state")
    if state not in ("reviewed", "not_yet"):
        raise ValueError(state_message)
    review_date = date_field(fields, "review_date", required=False, parser="iso")
    result = _value(fields, "review_result")
    if state == "reviewed" and (not review_date or not result):
        raise ValueError("reviewed requires review_date and review_result together — refused, nothing stored")
    if state == "not_yet" and (review_date or result):
        raise ValueError(
            "not yet reviewed carries no review_date or review_result; "
            "name it reviewed or clear both — refused, nothing stored"
        )
    if review_date and review_date < effective_date:
        raise ValueError(
            f"review_date {review_date} is before effective_date "
            f"{effective_date}; a measure cannot be reviewed before it "
            "took effect — refused, nothing stored"
        )
    if result:
        _check_length("name", "review_result", result)
    return state, review_date, result


def expected_date_field(fields: dict[str, Any]) -> str:
    """The expected date as written by the user, ISO form."""
    text = required_field(fields, "expected_date")
    try:
        parsed = date.fromisoformat(text)
    except ValueError:
        raise ValueError(
            f"expected_date {text!r} is not a date YYYY-MM-DD written by the user — refused, nothing stored"
        ) from None
    return parsed.isoformat()


def withholding_field(fields: dict[str, Any]) -> tuple[Decimal, str]:
    """Withholding amount as written in the PCC (0 if none) and currency."""
    raw_amount = _value(fields, "withholding_amount")
    if not raw_amount:
        raise ValueError(
            "withholding_amount is required: write the PCC amount, or 0 "
            "if the PCC states none — refused, nothing stored"
        )
    amount = parse_decimal(raw_amount, "withholding_amount")
    if amount < 0:
        raise ValueError(f"withholding_amount {amount} is negative — refused, nothing stored")
    currency = required_field(fields, "currency", "currency", label_in_message=True)
    return amount, currency


def positive_decimal_field(fields: dict[str, Any], name: str) -> Decimal:
    """A typed positive number; anything else refused by name."""
    raw = _value(fields, name)
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"{name} {raw!r} is not a number — refused, nothing stored") from None
    if not value.is_finite() or value <= 0:
        raise ValueError(f"{name} must be positive (got {raw!r}) — refused, nothing stored")
    return value


def inspected_date_highlights(last_date: str, highlights: str, *, the: bool = False) -> None:
    """Inspected requires the last inspection date and its highlights."""
    if not last_date:
        raise ValueError("inspected requires the date of last inspection (Appendix B(f)(ii)) — refused, nothing stored")
    try:
        date.fromisoformat(last_date)
    except ValueError:
        raise ValueError(f"last_inspection_date {last_date!r} is not a valid date — refused, nothing stored") from None
    if not highlights:
        raise ValueError(
            "inspected requires highlights of inspection including "
            + ("the compliance status" if the else "compliance status")
            + " (Appendix B(f)(ii)) — refused, nothing stored"
        )


COMPLIANCE_FIELDS = (
    "reference",
    "reporting_period",
    "requirement",
    "compliance_status",
    "compliance_statement",
    "issues",
    "actions",
)


def supervision_correction_history(row: dict[str, Any], reason: str) -> str:
    """History line for a corrected supervision counts/reports entry."""
    history: str = (
        row["history"] + f"\ncorrected counts/reports (was days {row['days_worked']} "
        f"full {row['full_inspections']} partial "
        f"{row['partial_inspections']} reports {row['reports_state']}): {reason}"
    ).strip()
    return history

"""Names, reasons, identity keys and field dates shared by contracts,
claims, variations and imports: one spelling rule, one length rule
and one date rule."""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping
from datetime import date
from typing import Any, TypeVar

T = TypeVar("T")


def today() -> date:
    """The one day every "this already happened" rule asks about.

    The program always answers with the real calendar day; there is
    no environment variable or setting that moves it. Tests pin this
    one function from inside the tests (tests/__init__.py) so their
    recorded 2027 submissions, certificates and payments stay in the
    past of the pinned day.
    """
    return date.today()


def future_date_error(value: str, label: str) -> str | None:
    """Refusal for an actual-event date after today, or None.

    One rule for every date that says something already happened
    (submitted, certified, paid, delivered): tomorrow has not happened, so it
    cannot close money. Planned dates never come through here.
    """
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    current = today()
    if parsed <= current:
        return None
    return (
        f"{label} {value} is after today {current.isoformat()}; "
        "a date that has not happened cannot be recorded as done; "
        "nothing saved"
    )


def checked_reverse_date(reversed_on: str, payment_date: str) -> str:
    """The reversal date both payment returns are checked by.

    The reversal takes the date it happened, entered on screen:
    mandatory, never today by default, never in the future and
    never before the payment itself, so receipts land in the month
    the money went back. Returns the normalized YYYY-MM-DD date;
    every refusal names itself and changes nothing.
    """
    reversed_on = str(reversed_on or "").strip()
    if not reversed_on:
        raise ValueError("reverse date is required; nothing changed")
    try:
        # Normalize: fromisoformat also accepts 20261210 and
        # 2026-W01-1, which would slip past the string compare
        # below and slice into a bogus receipts month.
        reversed_on = date.fromisoformat(reversed_on).isoformat()
    except ValueError:
        raise ValueError(f"reverse date {reversed_on!r} is not YYYY-MM-DD; nothing changed") from None
    future = future_date_error(reversed_on, "reverse date")
    if future:
        raise ValueError(f"{future}; nothing changed")
    if reversed_on < payment_date:
        raise ValueError(f"reverse date {reversed_on} is before payment date {payment_date}; nothing changed")
    return reversed_on


def present(value: T | None, name: str) -> T:
    """Narrow a checked value without assert (asserts vanish under
    python -O): a missing value is refused by name in every run
    mode, never stored or computed with."""
    if value is None:
        raise ValueError(f"{name} is missing — refused, nothing stored")
    return value


# A name/title past these lengths is a paste accident, not a contract
# term; refuse it by name with the actual length instead of storing
# it silently.
MAX_NAME_CHARS = 300
MAX_TITLE_CHARS = 50000


def name_too_long(label: str, value: object) -> str | None:
    """Named refusal for a name/reference past the name limit
    , or None when it fits."""
    length = len(str(value or ""))
    if length <= MAX_NAME_CHARS:
        return None
    return f"Refused — {label} is {length} characters, over the {MAX_NAME_CHARS}-character limit; shorten it — nothing was saved"


# Short identity fields on a contract: a person, organisation or
# reference past the name limit is a paste accident, not a contract
# term (owner stored at 100418 characters).
CONTRACT_NAME_FIELDS = (
    ("name", "contract name"),
    ("project", "project"),
    ("owner", "owner"),
    ("consultant", "consultant"),
    ("engineer", "engineer"),
    ("contract_number", "contract_number"),
    ("contractor", "contractor"),
    ("contractor_address", "contractor_address"),
    ("payee", "payee"),
    ("contact", "contact"),
)


# Money terms every claim figure is computed from: contract creation
# stores them and the settings guard treats changing one after history
# exists as relabeling that history.  One list, both readers.
CONTRACT_TERMS_SETTINGS = (
    "retention_pct",
    "retention_release_mode",
    "advance_kind",
    "advance_value",
    "advance_recovery_method",
    "advance_recovery_value",
    "ld_rate_kind",
    "ld_rate_value",
    "ld_cap_kind",
    "ld_cap_value",
    "ld_cap_basis",
    "bonus_rate_kind",
    "bonus_rate_value",
    "bonus_cap_kind",
    "bonus_cap_value",
    "bonus_cap_basis",
)


# Every contract column the contract form validates: create_contract
# writes exactly these, in this order, and a contract settings update
# may touch exactly these and no others.  Real columns the settings
# screen never edits (id, next_claim_number, created_at) are outside
# it, so no caller can reach them -- or an injected fragment --
# through a field name.  One list, both readers.
CONTRACT_COLUMNS = (
    "name",
    "owner",
    "consultant",
    "project",
    "currency",
    "country",
    "rule_set",
    "contract_amount",
    *CONTRACT_TERMS_SETTINGS,
    "completion_date",
    "rounding_rule",
    "contract_number",
    "contractor",
    "contractor_address",
    "payee",
    "contact",
    "defects_liability_months",
    "defects_liability_days",
    "payment_due_days",
    "rerate_mode",
    "rerate_qty_threshold_pct",
    "rerate_value_threshold_pct",
    "engineer",
    "fiscal_year_start_month",
    "price_adjustment_basis",
    "price_fixed_a",
    "price_inputs_json",
    "price_retention_base",
    "interest_enabled",
    "interest_rate_pct",
    "interest_day_count",
)


def contract_name_errors(fields: Mapping[str, Any]) -> list[str]:
    """Every over-limit contract identity field, named at once."""
    errors = []
    for field, label in CONTRACT_NAME_FIELDS:
        too_long = name_too_long(label, fields.get(field))
        if too_long:
            errors.append(too_long)
    return errors


def reason_too_long(label: str, value: object) -> str | None:
    """Named refusal for a written reason past the text limit
    , or None when it fits."""
    length = len(str(value or ""))
    if length <= MAX_TITLE_CHARS:
        return None
    return f"Refused — {label} is {length} characters, over the {MAX_TITLE_CHARS}-character limit; shorten it — nothing was saved"


def identity_key(value: object) -> str:
    """Identity of a VO number / item code ignores letter case,
    space spelling, invisible format characters and composed vs
    decomposed accents: 'VO314', 'vo314' and
    'VO<ZWSP>314' are one variation order, never three.  Every
    Unicode format character (category Cf: zero-width space, word
    joiner, soft hyphen, direction marks, ...) is invisible on
    screen, so none of them makes a second document; and a
    non-breaking, double or tab space is the same space."""
    text = unicodedata.normalize("NFC", str(value or ""))
    visible = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    return " ".join(visible.split()).casefold()


def field_date(fields: dict[str, Any], name: str, required: bool = False) -> date | None:
    """Server-side date guard: a date the register cannot read is
    refused by field name and value, never stored — one bad row must
    not brick the whole register screen."""
    value = str(fields.get(name) or "").strip()
    if not value:
        if required:
            raise ValueError(f"Refused — {name} is required (YYYY-MM-DD) — nothing stored")
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(
            f"Refused — {name} {value!r} is not a valid date (YYYY-MM-DD) — refused by name, nothing stored"
        ) from None

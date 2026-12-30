"""Money and quantity arithmetic.

Every monetary value and every quantity in Claimward is a
:class:`decimal.Decimal` from the moment it is parsed until the moment it
is printed.  Binary floating point is never used for money: values that
arrive from a spreadsheet cell as ``float`` are converted through ``str``
so that ``0.1`` in a cell means exactly one tenth, and values typed by the
user are parsed from their text form.

The rounding rule is a contract setting the user chooses by name.  There
is no default rule anywhere in this module: callers must pass the rule the
user selected for the contract.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation

ZERO = Decimal("0")

# Named rounding rules.  The key is stored on the contract; the label is
# what the user sees and what is printed on every claim.
ROUNDING_RULES = {
    "line_half_up_2": (
        "تقريب كل بند على حدة لأقرب قرش/سنت (نصف لأعلى)، "
        "والإجمالي مجموع البنود المقرّبة — "
        "Each line rounded half-up to 2 decimals; totals are the sum of rounded lines"
    ),
    "total_half_up_2": (
        "تقريب الإجمالي فقط لأقرب قرش/سنت (نصف لأعلى) — Only totals rounded half-up to 2 decimals; lines kept unrounded"
    ),
    "line_half_even_2": (
        "تقريب كل بند على حدة لأقرب قرش/سنت (نصف للزوجي)، "
        "والإجمالي مجموع البنود المقرّبة — "
        "Each line rounded half-even to 2 decimals; totals are the sum of rounded lines"
    ),
    "total_half_even_2": (
        "تقريب الإجمالي فقط لأقرب قرش/سنت (نصف للزوجي) — "
        "Only totals rounded half-even to 2 decimals; lines kept unrounded"
    ),
    "total_half_up_0": (
        "تقريب الإجمالي لأقرب وحدة عملة كاملة (نصف لأعلى) — Totals rounded half-up to whole currency units"
    ),
}

_RULE_PARAMS = {
    "line_half_up_2": (Decimal("0.01"), ROUND_HALF_UP, True),
    "total_half_up_2": (Decimal("0.01"), ROUND_HALF_UP, False),
    "line_half_even_2": (Decimal("0.01"), ROUND_HALF_EVEN, True),
    "total_half_even_2": (Decimal("0.01"), ROUND_HALF_EVEN, False),
    "total_half_up_0": (Decimal("1"), ROUND_HALF_UP, False),
}

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def _checked_decimal(result: Decimal, value: object, field: str) -> Decimal:
    if not result.is_finite():
        raise ValueError(f"{field}: not a finite number: {value!r}")
    if abs(result) > Decimal("999999999999999"):
        raise ValueError(f"{field}: magnitude too large ({value!r}); check for extra zeros — nothing was recorded")
    return result


def _valid_thousands_groups(groups: list[str]) -> bool:
    """``1,250,000`` grouping: first group 1-3 digits, rest exactly 3."""
    head = groups[0].lstrip("+-")
    return head.isdigit() and 1 <= len(head) <= 3 and all(len(g) == 3 and g.isdigit() for g in groups[1:])


def parse_decimal(value: object, field: str = "value") -> Decimal:
    """Parse user/spreadsheet input into Decimal, or raise ValueError.

    Accepts Arabic-Indic digits, thousands separators (``,`` or ``٬``)
    in proper grouping (``1,250`` / ``1,250,000.75``), a decimal comma
    when no decimal point is present (``1,25``), surrounding
    whitespace and a trailing ``%`` is *not* accepted here (percentages
    are entered as plain numbers, e.g. ``5`` means 5%).  Malformed
    grouping (``1,2,3``), exponent form (``3e5``) and underscores
    (``3_000``) are refused by name: the typed text must mean the
    stored value, never a silently reinterpreted one.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ValueError(f"{field}: not a number")
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        # Spreadsheet cells: go through repr() so 0.1 means 0.1 exactly.
        # A cell value is already a number, so its repr (which may use
        # exponent form for very large/small cells) is not typed text.
        return _checked_decimal(Decimal(repr(value)), value, field)
    if value is None:
        raise ValueError(f"{field}: missing")
    text = str(value).strip().translate(_ARABIC_DIGITS)
    text = text.replace("٬", ",").replace("٫", ".").replace("\u00a0", "")
    if not text:
        raise ValueError(f"{field}: missing")
    if "_" in text or "e" in text or "E" in text:
        raise ValueError(
            f"{field}: not a plain number: {value!r} — exponent and "
            "underscore forms are not accepted; write the number out "
            "in full (e.g. 300000), nothing was recorded"
        )
    if "," in text:
        if "." in text:
            integer, _, fraction = text.partition(".")
            if not _valid_thousands_groups(integer.split(",")) or not fraction.isdigit():
                raise ValueError(
                    f"{field}: malformed thousands grouping: {value!r} — "
                    "groups after the first must be exactly three digits "
                    "(e.g. 1,250,000.75); nothing was recorded"
                )
            text = text.replace(",", "")
        else:
            parts = text.split(",")
            if len(parts) == 2 and len(parts[1]) != 3:
                # Decimal comma: 1,25 / 12,5.
                text = text.replace(",", ".")
            elif _valid_thousands_groups(parts):
                text = text.replace(",", "")
            else:
                raise ValueError(
                    f"{field}: malformed thousands grouping: {value!r} — "
                    "use proper grouping (1,250), a decimal comma "
                    "(1,25) or a decimal point; nothing was recorded"
                )
    try:
        result = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{field}: not a number: {value!r}") from None
    return _checked_decimal(result, value, field)


def parse_optional_decimal(value: object, field: str = "value") -> Decimal | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return parse_decimal(value, field)


class Rounding:
    """The contract's chosen rounding rule, applied consistently."""

    def __init__(self, rule: str) -> None:
        if rule not in _RULE_PARAMS:
            raise ValueError(f"rounding rule must be chosen by the user; unknown rule: {rule!r}")
        self.rule = rule
        self.quantum, self.mode, self.per_line = _RULE_PARAMS[rule]

    @property
    def label(self) -> str:
        return ROUNDING_RULES[self.rule]

    def money(self, amount: Decimal | int | str) -> Decimal:
        """Round a monetary total/component by the rule."""
        return Decimal(amount).quantize(self.quantum, rounding=self.mode)

    def line_amount(self, quantity: Decimal | int | str, rate: Decimal | int | str) -> Decimal:
        """Amount for one item line, rounded if the rule is per-line."""
        raw = Decimal(quantity) * Decimal(rate)
        return self.money(raw) if self.per_line else raw

    def total(self, amounts: Iterable[Decimal]) -> Decimal:
        """Sum line amounts; round the total if the rule is per-total."""
        summed = sum(amounts, ZERO)
        return summed if self.per_line else self.money(summed)


def fmt(amount: Decimal | int | str | None, places: int = 2) -> str:
    """Format a Decimal for display with thousands separators."""
    if amount is None:
        return "—"
    value = Decimal(amount)
    quantum = Decimal(1).scaleb(-places)
    text = f"{value.quantize(quantum, rounding=ROUND_HALF_UP):,.{places}f}"
    return text


def fmt_exact(amount: Decimal | int | str | None) -> str:
    """Format a Decimal exactly as stored, never rounding it.

    At least 2 decimals are shown (``0.10`` stays ``0.10``, ``1``
    becomes ``1.00``); any further decimals the value carries are kept
    (``1.005`` stays ``1.005``).  Used for rates and line amounts on
    the claim screen so the page states the same figures as the CSV
    export, whatever rounding rule the user chose.
    """
    if amount is None:
        return "—"
    value = Decimal(amount)
    places = max(2, -int(value.as_tuple().exponent))
    return f"{value:,.{places}f}"


def fmt_qty(quantity: Decimal | int | str | None) -> str:
    """Format a quantity in one shape: three decimals at least.

    5085.000 prints 5,085.000, 60.0 prints 60.000 and 0 prints
    0.000, so quantities in one table never sit side by side as
    5,085.000 / 60.0 / 0.000.  Decimals beyond the third that the
    value actually carries are kept (71.1360 prints 71.136,
    1.2345 prints 1.2345); nothing is rounded.
    """
    if quantity is None:
        return "—"
    value = Decimal(quantity)
    places = max(3, -int(value.as_tuple().exponent))
    text = f"{value:,.{places}f}"
    if places > 3:
        text = text.rstrip("0")
        if len(text.rsplit(".", 1)[1]) < 3:
            text += "0" * (3 - len(text.rsplit(".", 1)[1]))
    return text


def fmt_plain(value: Decimal | int | str | None) -> str:
    """Format a non-quantity number with no extra zeros.

    Days, percents and months are not quantities: 15 days prints
    ``15``, never ``15.000``; 5% prints ``5`` and 2.5% prints
    ``2.5``.  Only quantities (see :func:`fmt_qty`) carry the
    three-decimal shape.  Nothing is rounded; decimals the value
    actually carries are kept, trailing zeros are not.
    """
    if value is None:
        return "—"
    number = Decimal(value)
    if number == 0:
        return "0"
    text = f"{number:,f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def pct_of(percent: Decimal | int | str, base: Decimal | int | str) -> Decimal:
    """percent (e.g. Decimal('5') for 5%) of a base amount, unrounded."""
    return Decimal(base) * Decimal(percent) / Decimal("100")

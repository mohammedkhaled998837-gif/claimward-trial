"""Canonical spelling guard for numbered form fields.

Numbered fields (``current_1``, ``alloc_1``, ``qty_1``, ``sheet_1``,
``line_qty_1``, ``line_rate_1``)
are read back by their canonical ASCII name only.  A typed value
under any other spelling of the same number -- Arabic-Indic digits
(``current_١``), superscript digits, a leading zero (``qty_01``), a
sign or separator (``alloc_+1``), or a numeric character that is not
a digit at all, such as a Chinese or Roman numeral (``current_一``,
``cum_Ⅻ``) or a vulgar fraction (``alloc_½``) -- would otherwise be dropped
unnamed while the canonical value saves, so it is refused naming the
field and the value.  A blank noncanonical field entered nothing and
stays harmless.  Ids are compared as text, never converted with
``int()``, so an absurd digit count is refused by name instead of
raising a raw conversion error.
"""

from __future__ import annotations

import unicodedata


def numbered_field(field: str, prefixes: tuple[str, ...]) -> tuple[str, str | None] | None:
    """Return (prefix, canonical_digits) for a numbered field name.

    ``canonical_digits`` is the ASCII digit spelling of the id part
    without leading zeros, or None when the id part is not purely
    digits in some script (``+1``, ``1a``, ``一``, ``Ⅻ``, ``½``).
    Returns None when the field is not a numbered field for these
    prefixes at all: a suffix without any numeric character
    (``current_index_im``, ``qty_deducted``) is a different field,
    not a spelling of a numbered one.  An empty suffix
    (``current_``) is a numbered field with no id at all, so a typed
    value there is refused by name instead of vanishing.  The gate
    is ``isnumeric``,
    not ``isdigit``: a Chinese or Roman numeral is numeric without
    being a digit, and gating on digits alone let a typed value
    under such a spelling vanish unnamed.
    """
    for prefix in prefixes:
        head = prefix + "_"
        if not field.startswith(head):
            continue
        suffix = field[len(head) :]
        if not suffix:
            return prefix, None
        if not any(char.isnumeric() for char in suffix):
            return None
        if all(char.isdigit() for char in suffix):
            digits = "".join(str(unicodedata.digit(char)) for char in suffix)
            return prefix, digits.lstrip("0") or "0"
        return prefix, None
    return None


def noncanonical_numbered_field_error(
    field: str, entered: str, prefixes: tuple[str, ...], noun: str, nothing_saved: str = "Nothing was saved"
) -> str | None:
    """Named refusal for a typed value under a noncanonical spelling.

    Returns None when the field is canonical, is not a numbered
    field, or was left blank.
    """
    parsed = numbered_field(field, prefixes)
    if parsed is None or not entered:
        return None
    prefix, canonical_digits = parsed
    if canonical_digits is not None and field == f"{prefix}_{canonical_digits}":
        return None
    canonical = f"{prefix}_{canonical_digits}" if canonical_digits is not None else f"{prefix}_<id>"
    return (
        f"خانة {field} فيها قيمة {entered}، والصيغة دي مش اللي "
        f"البرنامج بيقراها ({canonical}) فالقيمة كانت هتختفي من "
        f"غير اسم — {noun} field {field}={entered} is not the "
        f"canonical spelling {canonical}; only the canonical field "
        f"is read, so the value would vanish unnamed. "
        f"{nothing_saved}."
    )

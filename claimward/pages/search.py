"""One Arabic-tolerant search for the agreed-five registers.

The contractor types on a phone keyboard: ة as ه, ى as ي, إ/أ/آ as
ا, with or without diacritics or tatweel, and Arabic-Indic digits
for Latin ones. Both the query and the record text pass through
the same normalisation, so any of those spellings finds the record
as written; the record itself is never rewritten.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable, Iterable, Sequence
from typing import TypeVar
from urllib.parse import quote

from .common import Form, _first, esc

_FOLD = {
    "ة": "ه",
    "ى": "ي",
    "إ": "ا",
    "أ": "ا",
    "آ": "ا",
    "ٱ": "ا",
    "ؤ": "و",
    "ئ": "ي",
    "ـ": "",
}
_DIGITS = {chr(0x660 + i): str(i) for i in range(10)} | {chr(0x6F0 + i): str(i) for i in range(10)}

T = TypeVar("T")


def normalize_search(text: object) -> str:
    folded = []
    for char in unicodedata.normalize("NFKD", "" if text is None else str(text)):
        if unicodedata.category(char) == "Mn":
            continue
        folded.append(_DIGITS.get(char, _FOLD.get(char, char)))
    return " ".join("".join(folded).casefold().split())


def search_matches(query: str, fields: Iterable[object]) -> bool:
    tokens = normalize_search(query).split()
    if not tokens:
        return True
    haystack = normalize_search(" ".join("" if f is None else str(f) for f in fields))
    return all(token in haystack for token in tokens)


def filter_rows(rows: Sequence[T], query: str, fields: Callable[[T], Iterable[object]]) -> list[T]:
    if not query.strip():
        return list(rows)
    if not normalize_search(query):
        # Typed, but only diacritics/tatweel: no letters to match,
        # so nothing matches — never the whole register silently.
        return []
    return [row for row in rows if search_matches(query, fields(row))]


def hidden_search(query: str) -> str:
    """Hidden field carrying the entered search through a POST form."""
    return f"<input type='hidden' name='q' value='{esc(query)}'>"


def kept_search(form: Form) -> str:
    """Query suffix keeping the entered search, else empty.

    Actions taken from a searched screen carry the search the
    engineer entered, so the redirect back stays on the filtered
    register instead of silently returning to the whole register.
    A blank search is not carried; "Show all" clears on purpose.
    """
    query = _first(form, "q")
    return f"?q={quote(query)}" if query.strip() else ""


def search_box(
    path: str,
    query: str,
    shown: int,
    total: int,
    extra: str = "",
    cancelled: int = 0,
    clear_path: str = "",
) -> str:
    """GET search form; totals count standing records of the register.

    No CSRF token here: a GET form puts its fields in the page
    address, so a hidden token would land in the URL and the
    browser history.  The token belongs to POST forms only.

    The register total includes cancelled records (they stay listed
    and named), so the count line names how many of the total are
    cancelled — otherwise "showing 3 of 3" next to a totals record
    count of 2 standing does not reconcile. Clearing the search
    ("Show all") goes to clear_path when the screen carries context
    the engineer entered (the RFI as-of date), so clearing never
    silently resets that context; it defaults to the bare path.
    """
    note = ""
    if query.strip():
        note = (
            f"<p>عرض <span class='num'>{shown}</span> من <span class='num'>{total}</span> "
            f"مطابق لـ«{esc(query)}» — منها <span class='num'>{cancelled}</span> ملغي "
            "مايتحسبش في الإجماليات، والإجماليات للسجلات الواقفة بس في السجل كله. "
            f"Showing {shown} of {total} matching “{esc(query)}” — "
            f"{cancelled} of the {total} are cancelled and count nowhere in the "
            "totals; totals count standing records only, for the whole register. "
            f"<a href='{esc(clear_path or path)}'>اعرض الكل — Show all</a></p>"
        )
        if not normalize_search(query):
            note += (
                "<p>البحث ده مافيهوش حروف تتطابق (تشكيل أو تطويل بس) — "
                "this search has no letters to match (diacritics or tatweel only).</p>"
            )
        elif shown == 0:
            note += "<p>مفيش سجل مطابق للبحث ده — no record matches this search.</p>"
    return f"""
<div class='card noprint'><form method='get' action='{path}'>{extra}
<label>بحث Search <small>ة/ه وى/ي والهمزات والتشكيل والأرقام العربية
بتتقرا زي بعض — spelling variants match</small></label>
<input name='q' value='{esc(query)}'>
<button class='secondary'>ابحث — Search</button></form>{note}</div>"""

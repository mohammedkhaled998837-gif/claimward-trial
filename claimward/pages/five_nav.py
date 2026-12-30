"""Navigation landmark shared by the agreed five screens.

One place builds it so the five screens cannot drift apart: the
back-to-contract link, links to the other four screens in the
agreed order, and the CSV export link where that screen already
had one. The screen the contractor is on is named in place,
marked aria-current="page" and bold, but is not a link: a link
to its own bare path would be a useless tab stop and activating
it would reload the screen dropping the context he entered (the
RFI as-of date, a search query). The landmark stays out of print.
"""

from __future__ import annotations

FIVE_SCREENS = (
    ("materials", "المواد في الموقع — Materials on site"),
    ("site-diary", "يومية الموقع — Site diary"),
    ("temporary-works", "RFI والتقديمات — RFI and submittals"),
    ("cash-flow-forecasts", "تكلفة الإتمام — Cost to complete"),
    ("purchase-orders", "أوامر الشراء — Purchase orders"),
)


def five_nav(
    contract_id: int,
    current: str,
    label: str,
    export: tuple[str, str] | None = None,
) -> str:
    links = [f"<a href='/contracts/{contract_id}'>← العقد Contract</a>"]
    for slug, name in FIVE_SCREENS:
        href = f"/contracts/{contract_id}/{slug}"
        if slug == current:
            links.append(f"<span aria-current='page'><strong>{name}</strong></span>")
        else:
            links.append(f"<a href='{href}'>{name}</a>")
    if export is not None:
        links.append(f"<a href='{export[0]}'>{export[1]}</a>")
    joined = " |\n".join(links)
    return f"<nav class='noprint' aria-label='{label}'><p>{joined}</p></nav>"

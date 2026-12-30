"""BOQ and claim tables for the contract detail page."""

from __future__ import annotations

from typing import Any

from ..money import Rounding, fmt, fmt_qty
from .common import esc

BOQ_PAGE_SIZE = 200


def boq_page_count(total: int) -> int:
    return max(1, (total + BOQ_PAGE_SIZE - 1) // BOQ_PAGE_SIZE)


def items_table(contract_id: int, items: list[dict[str, Any]], rnd: Rounding, boq_page: int = 1) -> str:
    # A large BOQ (tens of thousands of lines) must not render as
    # one multi-megabyte page: show one named page of items, say
    # how many of how many, and link every other page so each
    # item and its delete form stays reachable from the screen.
    total = len(items)
    start = (boq_page - 1) * BOQ_PAGE_SIZE
    shown = items[start : start + BOQ_PAGE_SIZE]
    item_rows = "".join(
        f"<tr><td class='code'>{esc(i['code'])}</td><td>{esc(i['description'])}</td>"
        f"<td>{esc(i['unit'])}</td>"
        f"<td class='num'>{fmt_qty(i['boq_qty'])}</td>"
        f"<td class='num'>{fmt(i['rate'])}</td>"
        f"<td class='num'>{fmt(rnd.line_amount(i['boq_qty'], i['rate']))}</td>"
        f"<td>{'أمر تغيير VO' if i['source'] == 'variation' else 'مقايسة BOQ'}"
        f"<form method='post' class='noprint' "
        f"action='/contracts/{contract_id}/items/{i['id']}/delete'>"
        f"<button class='secondary' type='submit'>حذف البند</button>"
        f"</form></td></tr>"
        for i in shown
    )
    if not items:
        return "<p>لسه مفيش بنود — استورد المقايسة من إكسيل أو CSV.</p>"
    pages = boq_page_count(total)
    nav = ""
    if pages > 1:
        prev_link = (
            f"<a href='/contracts/{contract_id}?boq_page={boq_page - 1}'>← الصفحة اللي قبلها Previous</a> "
            if boq_page > 1
            else ""
        )
        next_link = (
            f"<a href='/contracts/{contract_id}?boq_page={boq_page + 1}'>الصفحة اللي بعدها Next →</a>"
            if boq_page < pages
            else ""
        )
        nav = f"<p class='noprint'>{prev_link}{next_link}</p>"
    return (
        f"<p>عرض البنود {start + 1:,}–{start + len(shown):,} من {total:,} — "
        f"showing items {start + 1:,}–{start + len(shown):,} of {total:,} "
        f"(صفحة {boq_page:,} من {pages:,} — page {boq_page:,} of {pages:,})</p>"
        "<table><tr><th>رقم البند Code</th><th>البيان Description</th>"
        "<th>الوحدة Unit</th><th>الكمية Qty</th><th>الفئة Rate</th>"
        f"<th>القيمة Amount</th><th>المصدر Source</th></tr>{item_rows}</table>"
        f"{nav}"
    )


def claims_table(claims: list[dict[str, Any]]) -> str:
    STATUS_LABELS = {
        "draft": "مسودة draft",
        "submitted": "مقدّم submitted",
        "certified": "معتمد certified",
        "superseded": "مستبدَلة بنسخة مصححة superseded",
        "returned": "مرتجع للتصحيح returned",
    }
    claim_rows = "".join(
        f"<tr><td><a href='/claims/{c['id']}'>مستخلص {c['number']}"
        f"{' (صرف باقي المحتجز retention release)' if c['is_final'] == 2 else ' (ختامي final)' if c['is_final'] == 1 else ''}</a></td>"
        f"<td>{esc(c['period_from'])} ← {esc(c['period_to'])}</td>"
        f"<td>{esc(STATUS_LABELS.get(c['status'], c['status']))}"
        f"{' — أعدّه ' + esc(c.get('prepared_by') or '—') + ' / الاستشاري ' + esc(c.get('consultant_name') or '—') if c.get('prepared_by') or c.get('consultant_name') else ''}"
        f"{' — نسخة ' + str(c['version']) if c.get('version', 1) > 1 else ''}</td></tr>"
        for c in claims
    )
    return (
        f"<table><tr><th>المستخلص Claim</th><th>الفترة Period</th><th>الحالة Status</th></tr>{claim_rows}</table>"
        if claims
        else "<p>لسه مفيش مستخلصات.</p>"
    )

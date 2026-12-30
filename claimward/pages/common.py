"""Local web UI for Claimward (stdlib only).

Arabic first with English alongside, because that is how the technical
office works: مستخلص, مقايسة, حصر, محتجز — with the English term next to
it for the consultant's copy.  Every percentage, rate and rule shown on a
claim comes from the contract settings the user entered; the forms ask
for them explicitly and preselect nothing.
"""

from __future__ import annotations

import html
import json
from collections.abc import Iterable
from datetime import date
from decimal import Decimal
from typing import Any, cast

from ..domain import (
    ADVANCE_RECOVERY_METHODS,
    PRICE_ADJUSTMENT_BASES,
    RETENTION_RELEASE_MODES,
    advance_due,
    delay_damages_cap,
    delay_damages_rate_per_day,
    price_inputs_of,
)
from ..money import ZERO, Rounding, fmt, fmt_plain, fmt_qty
from .close_guard import CLOSE_GUARD
from .common_css import CSS
from .host import Files, Form, PageHost, Query, Response, Row
from .labels import label_controls, table_headers

__all__ = ["Files", "Form", "PageHost", "Query", "Response", "Row"]


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def delimiter_text(filename: str | None, info: Row) -> str:
    """Name the delimiter honestly: xlsx has none; an unread CSV's
    delimiter was never detected (e.g. encoding refusal), so say so
    instead of calling it xlsx."""
    if info.get("delimiter"):
        return cast(str, info["delimiter"])
    if (filename or "").lower().endswith(".xlsx"):
        return "xlsx (no delimiter)"
    return "not read — لم يُقرأ"


def page(title: str, body: str, status: int = 200) -> Response:
    today = date.today().isoformat()
    # The document title becomes the print-to-PDF file name, so it
    # carries the print date and no character a file system forbids
    # in a name; the print-only line below keeps the title exactly
    # as entered.
    file_title = "".join("-" if char in '/\\:*?"<>|' else char for char in title)
    guard = CLOSE_GUARD if "method='post'" in body else ""
    document = (
        "<!DOCTYPE html><html lang='ar' dir='rtl'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{esc(file_title)} — {today} — Claimward</title><style>{CSS}</style></head>"
        "<body><a class='skip noprint' href='#main-content'>"
        "تخطي للمحتوى — Skip to main content</a>"
        f"<p class='printonly'>طُبع في — Printed on {today}"
        f" — {esc(title)}</p>"
        f"<main id='main-content' tabindex='-1' aria-label='{esc(title)}'>"
        f"{label_controls(table_headers(body))}</main>"
        f"{guard}"
        "</body></html>"
    )
    return status, "text/html; charset=utf-8", document.encode("utf-8"), {}


def redirect(location: str) -> Response:
    return 303, "text/html; charset=utf-8", b"", {"Location": location}


def error_page(errors: Iterable[str], back: str = "/", status: int = 400) -> Response:
    items = "".join(f"<li>{esc(e)}</li>" for e in errors)
    body = (
        f"<h1 tabindex='-1'>فيه حاجات ناقصة أو غلط — Please fix</h1>"
        f"<div class='err' role='alert'><ul>{items}</ul></div>"
        f"<p><a href='{esc(back)}'>رجوع — Back</a></p>"
    )
    return page("أخطاء", body, status=status)


def full_qty_rate_change_question(existing: Row, qty_delta: Decimal, rate: Decimal | None) -> str | None:
    """Ask before a rate change written with the whole item quantity.

    A rate-change VO whose qty_delta equals the item's current
    quantity doubles the item (318.4 written for a rate change
    became 636.8 without a question).  The question shows before
    and after; 0 = rate only.  Confirmed with the
    confirm_full_qty_rate_change checkbox on the VO forms.
    """
    if rate is None:
        return None
    current = Decimal(str(existing["boq_qty"]))
    if qty_delta != current or current == 0 or rate == Decimal(str(existing["rate"])):
        return None
    after = current + qty_delta
    return (
        f"بند {existing['code']}: الكمية المضافة {fmt_qty(qty_delta)} هي كمية البند الحالية كلها "
        f"مع تغيير فئة من {fmt(existing['rate'])} إلى {fmt(rate)} — قبل: {fmt_qty(current)} "
        f"{existing['unit']}، وبعد التسجيل: {fmt_qty(after)} {existing['unit']} (الضعف). "
        "لو قصدك تغيير فئة بس اكتب الكمية 0 (0 = تغيير فئة بس)؛ ولو الزيادة مقصودة "
        "علّم تأكيد الكمية الكاملة وابعت تاني. مفيش حاجة اتسجلت. — "
        f"item {existing['code']}: the added quantity {fmt_qty(qty_delta)} equals the item's "
        f"whole current quantity with a rate change {fmt(existing['rate'])} -> {fmt(rate)}; "
        f"before {fmt_qty(current)} {existing['unit']}, after {fmt_qty(after)} {existing['unit']}. "
        "Write 0 for a rate change only, or confirm the full-quantity increase; nothing recorded."
    )


def _first(form: Form, name: str, default: str = "") -> str:
    value = form.get(name, default)
    if isinstance(value, list):
        return cast(str, value[0]) if value else default
    return cast(str, value)


def _select(name: str, options: Iterable[tuple[object, object]], current: object = "", required: bool = True) -> str:
    attrs = " required" if required else ""
    parts = [f"<select name='{name}'{attrs}>", "<option value=''>— اختر / choose —</option>"]
    for value, label in options:
        selected = " selected" if str(current) == str(value) else ""
        parts.append(f"<option value='{esc(value)}'{selected}>{esc(label)}</option>")
    parts.append("</select>")
    return "".join(parts)


def _rule_source_links() -> str:
    """Source URLs shown next to the rule-set choice itself,
    the same sources README lists beside each rule."""
    return (
        "<small>مصادر الأنظمة — rule sources: "
        "<a href='https://documents1.worldbank.org/curated/en/"
        "099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt'>"
        "World Bank SPD Small Works, September 2025</a> | "
        "<a href='https://www.acquisition.gov/far/52.232-5'>"
        "FAR 52.232-5</a> | "
        "<a href='https://www.acquisition.gov/far/52.232-27'>"
        "FAR 52.232-27</a></small>"
    )


def _encoding_select() -> str:
    return (
        "<label>ترميز الملف — File encoding *</label>"
        "<select name='encoding' required>"
        "<option value=''>— اختر / choose —</option>"
        "<option value='utf-8'>UTF-8</option>"
        "<option value='windows-1256'>Windows-1256 "
        "(CSV عربي من إكسيل على ويندوز)</option></select>"
        "<small>لو العربي طالع مشوّه أو الملف اترفض، جرّب الترميز "
        "التاني — مفيش حرف هيضيع بصمت.</small>"
    )


def _rerate_rule_text(contract: Row) -> str:
    """The contract's re-rating rule in words, from its own settings."""
    if contract.get("rerate_mode") == "no_adjustment":
        return "مفيش إعادة تسعير في العقد — no re-rating in this contract"
    if (
        contract.get("rerate_mode") == "adjustment_decision"
        and contract.get("rerate_qty_threshold_pct") is not None
        and contract.get("rerate_value_threshold_pct") is not None
    ):
        return (
            "إعادة التسعير: تُعدَّل الفئة بقرار معتمد فقط إذا اختلفت "
            "الكمية النهائية عن كمية المقايسة بأكثر من "
            f"{fmt_plain(contract['rerate_qty_threshold_pct'])}% وتجاوزت "
            "قيمة التغيير "
            f"{fmt_plain(contract['rerate_value_threshold_pct'])}% من قيمة "
            "العقد الأولية (GCC 41.1 في نظام البنك الدولي) — rate "
            "adjusted by approved decision only if the final quantity "
            "differs from the BOQ by more than "
            f"{fmt_plain(contract['rerate_qty_threshold_pct'])}% and the "
            "change exceeds "
            f"{fmt_plain(contract['rerate_value_threshold_pct'])}% of the "
            "initial contract price"
        )
    return (
        "قاعدة إعادة التسعير مش مسجلة في إعدادات العقد — صحّح "
        "الإعدادات؛ البرنامج مش هيخمنها. Re-rating rule not "
        "recorded; correct the contract settings"
    )


def _price_inputs_text(contract: Row) -> str:
    try:
        rows = json.loads(contract.get("price_inputs_json") or "[]")
    except (ValueError, TypeError):
        rows = []
    return "\n".join(
        " | ".join(
            str(r.get(k, ""))
            for k in (
                "name_ar",
                "name",
                "coefficient_b",
                "base_index_io",
                "current_index_im",
                "index_source",
                "index_reference",
                "period",
            )
        )
        for r in rows
    )


def _price_inputs_lines(contract: Row) -> str:
    """Each index input exactly as entered, for contract/claim pages."""
    return "<br>".join(
        f"مؤشر {esc(r['name_ar'])} {esc(r['name'])}: "
        f"B={esc(r['coefficient_b'])} Io={esc(r['base_index_io'])} "
        f"Im={esc(r['current_index_im'])}؛ المصدر source: "
        f"{esc(r['index_source'])}؛ المرجع reference: "
        f"{esc(r['index_reference'])}؛ الفترة period: "
        f"{esc(r['period'])}"
        for r in price_inputs_of(contract)
    )


def _price_audit_block(contract: Row, summary: Row) -> str:
    """Index audit trail behind Pc on the claim pack.

    Inputs come from the claim summary frozen at submit/certify when
    present, else the contract snapshot shown on this page — never
    silently from settings corrected afterwards.
    """
    inputs = summary.get("price_inputs") or price_inputs_of(contract)
    fixed_a = summary.get("price_fixed_a")
    if fixed_a in (None, ""):
        fixed_a = contract.get("price_fixed_a") or ""
    rows = "".join(
        f"<tr><td>{esc(r['name_ar'])} {esc(r['name'])}</td>"
        f"<td class='num'>{esc(r['coefficient_b'])}</td>"
        f"<td class='num'>{esc(r['base_index_io'])}</td>"
        f"<td class='num'>{esc(r['current_index_im'])}</td>"
        f"<td>{esc(r['index_source'])}</td>"
        f"<td>{esc(r['index_reference'])}</td>"
        f"<td>{esc(r['period'])}</td></tr>"
        for r in inputs
    )
    table = (
        "<table><tr><th>المؤشر index name</th>"
        "<th>B coefficient_b</th><th>Io base_index_io</th>"
        "<th>Im current_index_im</th><th>المصدر index_source</th>"
        "<th>المرجع index_reference</th>"
        f"<th>الفترة index_period</th></tr>{rows}</table>"
        if inputs
        else "<p>مفيش مدخلات مؤشرات مسجلة — no index inputs recorded.</p>"
    )
    pc = summary.get("price_pc")
    gross_before = summary.get("gross_before_adjustment", summary.get("gross_current", ZERO))
    return f"""
<h2>مراجعة فروق الأسعار — Price adjustment audit</h2>
<p>المعامل الثابت A: {esc(fixed_a) if fixed_a else "—"} |
gross_before: <span class='num'>{fmt(gross_before)}</span> |
price_adjustment: <span class='num'>{fmt(summary.get("price_adjustment", ZERO))}</span> |
{"Pc=" + format(pc, "f") if pc is not None else "Pc: — (لا ينطبق)"}
{esc(contract["currency"])}</p>
{table}"""


def _price_fields(contract: Row | None = None) -> str:
    c = contract or {}
    return f"""
<div><label>أساس فروق الأسعار — Price adjustment basis</label>
{_select("price_adjustment_basis", list(PRICE_ADJUSTMENT_BASES.items()), c.get("price_adjustment_basis") or "")}
<small>سيبها فاضية لو لسه ما اخترتش؛ البرنامج مش هيخمن، والمستخلص
هيقول إنها مش مسجلة. Leave blank until chosen; never assumed.</small></div>
<div><label>المعامل الثابت A — Fixed coefficient A (GCC 49)</label>
<input name='price_fixed_a' inputmode='decimal'
 value='{esc(c.get("price_fixed_a") or "")}'></div>
<div><label>أساس المحتجز مع فروق الأسعار — Retention base</label>
{
        _select(
            "price_retention_base",
            [
                ("adjusted_certified", "على المعتمد بعد فروق الأسعار — adjusted certified"),
                ("unadjusted", "على المعتمد قبل فروق الأسعار — before adjustment"),
            ],
            c.get("price_retention_base") or "",
        )
    }</div>
<div><label>مدخلات المؤشرات — Indexed inputs, one per line:
الاسم عربي | name | B | Io | Im | المصدر source | المرجع reference | الفترة period</label>
<textarea name='price_inputs' rows='4'>{esc(_price_inputs_text(c))}</textarea>
<small>الأرقام والمصدر من عقدك ونشرة المؤشر اللي تدخلها؛ البرنامج
مش بيجيب مؤشرات. A + مجموع B لازم يساوي 1 بالظبط.</small></div>
<div><label>فائدة تأخير الدفع — Late-payment interest</label>
{
        _select(
            "interest_enabled",
            [("yes", "في فائدة في العقد — interest agreed"), ("no", "مفيش فائدة متفق عليها — no interest agreed")],
            c.get("interest_enabled") or "",
        )
    }</div>
<div><label>نسبة الفائدة % سنويًا — Interest rate % per annum</label>
<input name='interest_rate_pct' inputmode='decimal'
 value='{esc(c.get("interest_rate_pct") or "")}'></div>
<div><label>أساس عدّ الأيام — Interest day-count</label>
{
        _select(
            "interest_day_count",
            [("actual/365", "actual/365"), ("actual/360", "actual/360")],
            c.get("interest_day_count") or "",
        )
    }</div>
"""


def _settings_lines(contract: Row, revised: Decimal | None = None) -> str:
    """Every named contract setting, shown back exactly as entered."""
    rnd = Rounding(contract["rounding_rule"])
    if revised is None:
        revised = Decimal(contract["contract_amount"])
    _adv_due, _adv_later = advance_due(contract)
    adv_total = rnd.money(_adv_due + _adv_later)
    cap = delay_damages_cap(contract, revised)
    rate = delay_damages_rate_per_day(contract, revised)
    defects_days = contract.get("defects_liability_days")
    defects = contract.get("defects_liability_months")
    due_days = contract.get("payment_due_days")
    price_lines = _price_inputs_lines(contract)
    # Advance / recovery values are percents, money or an instalment
    # count depending on the chosen kind -- never quantities, so no
    # three-decimal padding (10% prints 10%, an amount prints money).
    if not contract.get("advance_value"):
        adv_value = ""
    elif contract["advance_kind"] == "percent":
        adv_value = f" {fmt_plain(contract['advance_value'])}%"
    elif contract["advance_kind"] == "amount":
        adv_value = f" {fmt(contract['advance_value'])}"
    else:
        adv_value = f" {fmt_plain(contract['advance_value'])}"
    if not contract.get("advance_recovery_value"):
        recovery_value = ""
    elif contract["advance_recovery_method"] == "percent_of_gross":
        recovery_value = f" — القيمة {fmt_plain(contract['advance_recovery_value'])}%"
    else:
        recovery_value = f" — القيمة {fmt_plain(contract['advance_recovery_value'])}"
    return (
        f"المحتجز: {fmt_plain(contract['retention_pct'])}% من إجمالي "
        f"المستخلص المعتمد؛ صرفه: "
        f"{esc(RETENTION_RELEASE_MODES[contract['retention_release_mode']])}<br>"
        f"فترة ضمان العيوب: "
        f"{esc(fmt_plain(defects_days)) + ' يوم (PCC 38.1) — defects liability period ' + esc(fmt_plain(defects_days)) + ' days' if defects_days is not None else esc(fmt_plain(defects)) + ' شهر — defects liability period ' + esc(fmt_plain(defects)) + ' months' if defects is not None else 'مش مسجلة — صحّح الإعدادات'}<br>"
        f"استحقاق الدفع: "
        f"{esc(fmt_plain(due_days)) + ' يوم بعد الشهادة — payment due ' + esc(fmt_plain(due_days)) + ' days after certificate' if due_days is not None else 'مش مسجل — صحّح الإعدادات'}<br>"
        f"الدفعة المقدمة: {fmt(adv_total)} {esc(contract['currency'])}"
        f" ({esc(contract['advance_kind'])}{adv_value})"
        f"؛ استردادها: "
        f"{esc(ADVANCE_RECOVERY_METHODS[contract['advance_recovery_method']])}"
        f"{recovery_value}<br>"
        f"غرامة التأخير: {fmt(rate)} {esc(contract['currency'])}/يوم"
        f"{' بحد أقصى ' + fmt(rnd.money(cap)) if cap is not None else ' بدون حد أقصى في العقد'}"
        f"؛ تاريخ الإتمام التعاقدي: "
        f"{esc(contract['completion_date'] or 'مش مسجل')}<br>"
        f"{esc(_rerate_rule_text(contract))}<br>"
        f"فروق الأسعار: {esc(PRICE_ADJUSTMENT_BASES.get(contract.get('price_adjustment_basis') or '', 'مش مسجلة — صحّح الإعدادات؛ price adjustment basis not recorded'))}"
        f"{'؛ A=' + esc(fmt_plain(contract['price_fixed_a'])) if contract.get('price_fixed_a') else ''}"
        f"{'؛ المحتجز على ' + esc(contract['price_retention_base']) if contract.get('price_retention_base') else ''}<br>"
        f"{price_lines + '<br>' if price_lines else ''}"
        f"فائدة التأخير: {esc(fmt_plain(contract['interest_rate_pct'])) + '% ' + esc(contract.get('interest_day_count') or '') if contract.get('interest_enabled') == 'yes' and contract.get('interest_rate_pct') else ('مفيش فائدة متفق عليها — no interest agreed' if contract.get('interest_enabled') == 'no' else 'مش مسجلة — interest not recorded')}<br>"
        f"السنة المالية تبدأ شهر: "
        f"{esc(contract.get('fiscal_year_start_month')) if contract.get('fiscal_year_start_month') else 'مش مسجلة — صحّح الإعدادات؛ البرنامج مش هيخمنها'}"
        f" — fiscal year starts in month "
        f"{esc(contract.get('fiscal_year_start_month') or 'not recorded')}<br>"
        f"<small>قاعدة التقريب: {esc(rnd.label)}</small>"
    )


def csv_attachment(stem: str, contract_id: int, extra: int | None = None) -> dict[str, str]:
    """Download name: screen, contract and export day, so a second
    contract's export, or a re-export after a correction on another
    day, never lands on the earlier file's name."""
    middle = f"{contract_id}-{extra}" if extra is not None else str(contract_id)
    name = f"{stem}-{middle}-{date.today().isoformat()}.csv"
    return {"Content-Disposition": f"attachment; filename={name}"}


def _safe_csv_cell(value: object) -> object:
    """Neutralise spreadsheet formula injection in text cells."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _deduction_snapshot(deductions: Iterable[Row]) -> list[dict[str, Any]]:
    return [
        {
            "item_code": d.get("item_code"),
            "qty_deducted": str(d["qty_deducted"]),
            "amount_deducted": str(d["amount_deducted"]),
            "reason": d["reason"],
        }
        for d in deductions
    ]


def _withholding_snapshot(withholdings: Iterable[Row]) -> list[dict[str, Any]]:
    return [
        {
            "claim_number": w["claim_number"],
            "amount": str(w["amount"]),
            "obligation_kind": w["obligation_kind"],
            "obligation_name": w.get("obligation_name") or "",
            "reason": w["reason"],
            "release_condition": w["release_condition"],
            "status": w["status"],
            "released_claim_number": w.get("released_claim_number"),
            "release_note": w.get("release_note") or "",
            "release_date": w.get("release_date") or "",
        }
        for w in withholdings
    ]


def _sheet_snapshot(sheets: Iterable[Row]) -> list[dict[str, Any]]:
    return [
        {
            "item_code": s.get("item_code"),
            "item_description": s.get("item_description", ""),
            "item_unit": s.get("item_unit", ""),
            "location": s.get("location", ""),
            "dimensions": s.get("dimensions", ""),
            "count": s.get("count", ""),
            "quantity": str(s["quantity"]),
            "measured_on": s.get("measured_on", ""),
            "measured_by": s.get("measured_by", ""),
            "notes": s.get("notes") or "",
        }
        for s in sheets
    ]


def _add_months(iso_date: str, months: int) -> str:
    """Add calendar months, keeping the day of month.

    Clamp only when the target month lacks that day
    (31 Jan + 1 month -> 28 Feb, 29 Feb in a leap year); otherwise
    the day stands (9 Apr + 12 months -> 9 Apr next year), so the
    defects-period end stated to the user is the contract's date.
    """
    import calendar

    year, month, day = (int(part) for part in iso_date.split("-"))
    month += int(months)
    year += (month - 1) // 12
    month = (month - 1) % 12 + 1
    day = min(day, calendar.monthrange(year, month)[1])
    return date(year, month, day).isoformat()


def _claim_kind_suffix(is_final: int) -> tuple[str, str]:
    """Title suffix by claim kind: 1 final, 2 retention release."""
    if is_final == 2:
        return (" — صرف باقي المحتجز", " (retention-release)")
    if is_final == 1:
        return (" الختامي", " (final)")
    return ("", "")


def legacy_mismatch_warning(per_item: dict[str, Row]) -> str:
    """Warning block for legacy rate parts not matching certified.

    Pages still open; the warning names each item, the rebuilt and
    approved numbers, and what to do.  Only calculating, submitting
    or certifying a claim containing the item is refused.
    """
    messages = [entry["legacy_mismatch"]["message"] for entry in per_item.values() if entry.get("legacy_mismatch")]
    if not messages:
        return ""
    joined = "<br>".join(esc(message) for message in messages)
    return f"<div class='warn' role='alert'>{joined}</div>"

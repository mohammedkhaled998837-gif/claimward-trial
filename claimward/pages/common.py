"""Local web UI for Claimward (stdlib only).

English program text; user data (names, notes, files) may be in any
language and is shown exactly as entered.  Every percentage, rate and rule shown on a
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
    return "not read"


def page(title: str, body: str, status: int = 200) -> Response:
    today = date.today().isoformat()
    # The document title becomes the print-to-PDF file name, so it
    # carries the print date and no character a file system forbids
    # in a name; the print-only line below keeps the title exactly
    # as entered.
    file_title = "".join("-" if char in '/\\:*?"<>|' else char for char in title)
    guard = CLOSE_GUARD if "method='post'" in body else ""
    document = (
        "<!DOCTYPE html><html lang='en' dir='ltr'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>{esc(file_title)} — {today} — Claimward</title><style>{CSS}</style></head>"
        "<body><a class='skip noprint' href='#main-content'>"
        "Skip to main content</a>"
        f"<p class='printonly'>Printed on {today}"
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
        "<h1 tabindex='-1'>Please fix</h1>"
        f"<div class='err' role='alert'><ul>{items}</ul></div>"
        f"<p><a href='{esc(back)}'>Back</a></p>"
    )
    return page("Errors", body, status=status)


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
    parts = [f"<select name='{name}'{attrs}>", "<option value=''>— choose —</option>"]
    for value, label in options:
        selected = " selected" if str(current) == str(value) else ""
        parts.append(f"<option value='{esc(value)}'{selected}>{esc(label)}</option>")
    parts.append("</select>")
    return "".join(parts)


def _incident_fields(incident_forms: dict[str, str]) -> str:
    """Incident state/form/date/description inputs shared by registers
    whose clause names an incident state explicitly; the caller passes
    its own clause's incident forms, so no form word is invented here."""
    options = "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in incident_forms.items())
    return (
        "<div><label>Incident state *</label>\n"
        "<select name='incident_state' required>\n"
        "<option value=''>choose</option>\n"
        "<option value='none'>none</option>\n"
        "<option value='occurred'>occurred</option></select></div>\n"
        "<div><label>Incident form</label>\n"
        "<select name='incident_form'>\n"
        f"<option value=''>choose</option>{options}\n"
        "</select></div>\n"
        "<div><label>Incident date</label>\n"
        "<input name='incident_date' type='date'></div>\n"
        "<div><label>Incident description</label><input name='incident_description'></div>"
    )


def _supervision_totals(totals: dict[str, Any]) -> str:
    """Totals card shared by the supervision registers (safety officer
    and sociologist), whose totals carry the same six counts."""
    return (
        "<div class='card'><h2>Totals</h2>\n"
        "<table><tr><th>Standing</th><th>Days</th>\n"
        "<th>Full</th><th>Partial</th>\n"
        "<th>Reported</th><th>Not reported</th></tr>\n"
        f"<tr><td class='num'>{totals['standing']}</td>\n"
        f"<td class='num'>{totals['days_worked']}</td>\n"
        f"<td class='num'>{totals['full_inspections']}</td>\n"
        f"<td class='num'>{totals['partial_inspections']}</td>\n"
        f"<td class='num'>{totals['reported']}</td>\n"
        f"<td class='num'>{totals['not_reported']}</td></tr></table></div>"
    )


def _rule_source_links() -> str:
    """Source URLs shown next to the rule-set choice itself,
    the same sources README lists beside each rule."""
    return (
        "<small>rule sources: "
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
        "<label>File encoding *</label>"
        "<select name='encoding' required>"
        "<option value=''>— choose —</option>"
        "<option value='utf-8'>UTF-8</option>"
        "<option value='windows-1256'>Windows-1256 "
        "(Arabic CSV from Excel on Windows)</option></select>"
        "<small>If Arabic text looks garbled or the file is refused, "
        "try the other encoding — no character is lost silently.</small>"
    )


def _rerate_rule_text(contract: Row) -> str:
    """The contract's re-rating rule in words, from its own settings."""
    if contract.get("rerate_mode") == "no_adjustment":
        return "no re-rating in this contract"
    if (
        contract.get("rerate_mode") == "adjustment_decision"
        and contract.get("rerate_qty_threshold_pct") is not None
        and contract.get("rerate_value_threshold_pct") is not None
    ):
        return (
            "rate adjusted by approved decision only if the final quantity "
            "differs from the BOQ by more than "
            f"{fmt_plain(contract['rerate_qty_threshold_pct'])}% and the "
            "change exceeds "
            f"{fmt_plain(contract['rerate_value_threshold_pct'])}% of the "
            "initial contract price"
        )
    return "Re-rating rule not recorded; correct the contract settings"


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
        f"index {esc(r['name_ar'])} {esc(r['name'])}: "
        f"B={esc(r['coefficient_b'])} Io={esc(r['base_index_io'])} "
        f"Im={esc(r['current_index_im'])}; source: "
        f"{esc(r['index_source'])}; reference: "
        f"{esc(r['index_reference'])}; period: "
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
        "<table><tr><th>index name</th>"
        "<th>B coefficient_b</th><th>Io base_index_io</th>"
        "<th>Im current_index_im</th><th>index_source</th>"
        "<th>index_reference</th>"
        f"<th>index_period</th></tr>{rows}</table>"
        if inputs
        else "<p>no index inputs recorded.</p>"
    )
    pc = summary.get("price_pc")
    gross_before = summary.get("gross_before_adjustment", summary.get("gross_current", ZERO))
    return f"""
<h2>Price adjustment audit</h2>
<p>Fixed coefficient A: {esc(fixed_a) if fixed_a else "—"} |
gross_before: <span class='num'>{fmt(gross_before)}</span> |
price_adjustment: <span class='num'>{fmt(summary.get("price_adjustment", ZERO))}</span> |
{"Pc=" + format(pc, "f") if pc is not None else "Pc: — (not applicable)"}
{esc(contract["currency"])}</p>
{table}"""


def _price_fields(contract: Row | None = None) -> str:
    c = contract or {}
    return f"""
<div><label>Price adjustment basis</label>
{_select("price_adjustment_basis", list(PRICE_ADJUSTMENT_BASES.items()), c.get("price_adjustment_basis") or "")}
<small>Leave blank until chosen; never assumed.</small></div>
<div><label>Fixed coefficient A (GCC 49)</label>
<input name='price_fixed_a' inputmode='decimal'
 value='{esc(c.get("price_fixed_a") or "")}'></div>
<div><label>Retention base</label>
{
        _select(
            "price_retention_base",
            [
                ("adjusted_certified", "adjusted certified"),
                ("unadjusted", "before adjustment"),
            ],
            c.get("price_retention_base") or "",
        )
    }</div>
<div><label>Indexed inputs, one per line:
Arabic name | name | B | Io | Im | source | reference | period</label>
<textarea name='price_inputs' rows='4'>{esc(_price_inputs_text(c))}</textarea>
<small>The numbers and source come from your contract and the index
bulletin you enter; the program fetches no indexes. A + sum of B
must equal 1 exactly.</small></div>
<div><label>Late-payment interest</label>
{
        _select(
            "interest_enabled",
            [("yes", "interest agreed"), ("no", "no interest agreed")],
            c.get("interest_enabled") or "",
        )
    }</div>
<div><label>Interest rate % per annum</label>
<input name='interest_rate_pct' inputmode='decimal'
 value='{esc(c.get("interest_rate_pct") or "")}'></div>
<div><label>Interest day-count</label>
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
        recovery_value = f" — value {fmt_plain(contract['advance_recovery_value'])}%"
    else:
        recovery_value = f" — value {fmt_plain(contract['advance_recovery_value'])}"
    return (
        f"Retention: {fmt_plain(contract['retention_pct'])}% of the "
        f"certified claim gross; release: "
        f"{esc(RETENTION_RELEASE_MODES[contract['retention_release_mode']])}<br>"
        f"{'defects liability period ' + esc(fmt_plain(defects_days)) + ' days (PCC 38.1)' if defects_days is not None else 'defects liability period ' + esc(fmt_plain(defects)) + ' months' if defects is not None else 'defects liability period not recorded — correct the settings'}<br>"
        f"{'payment due ' + esc(fmt_plain(due_days)) + ' days after certificate' if due_days is not None else 'payment due days not recorded — correct the settings'}<br>"
        f"Advance payment: {fmt(adv_total)} {esc(contract['currency'])}"
        f" ({esc(contract['advance_kind'])}{adv_value})"
        f"; recovery: "
        f"{esc(ADVANCE_RECOVERY_METHODS[contract['advance_recovery_method']])}"
        f"{recovery_value}<br>"
        f"Delay damages: {fmt(rate)} {esc(contract['currency'])}/day"
        f"{' capped at ' + fmt(rnd.money(cap)) if cap is not None else ' with no cap in the contract'}"
        f"; contractual completion date: "
        f"{esc(contract['completion_date'] or 'not recorded')}<br>"
        f"{esc(_rerate_rule_text(contract))}<br>"
        f"Price adjustment: {esc(PRICE_ADJUSTMENT_BASES.get(contract.get('price_adjustment_basis') or '', 'price adjustment basis not recorded — correct the settings'))}"
        f"{'; A=' + esc(fmt_plain(contract['price_fixed_a'])) if contract.get('price_fixed_a') else ''}"
        f"{'; retention on ' + esc(contract['price_retention_base']) if contract.get('price_retention_base') else ''}<br>"
        f"{price_lines + '<br>' if price_lines else ''}"
        f"Late-payment interest: {esc(fmt_plain(contract['interest_rate_pct'])) + '% ' + esc(contract.get('interest_day_count') or '') if contract.get('interest_enabled') == 'yes' and contract.get('interest_rate_pct') else ('no interest agreed' if contract.get('interest_enabled') == 'no' else 'interest not recorded')}<br>"
        f"fiscal year starts in month "
        f"{esc(contract.get('fiscal_year_start_month') or 'not recorded')}<br>"
        f"<small>Rounding rule: {esc(rnd.label)}</small>"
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
        return (" — retention release", " (retention-release)")
    if is_final == 1:
        return (" final", " (final)")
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

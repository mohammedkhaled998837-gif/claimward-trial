"""Quarterly and annual report handlers."""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from ..money import ZERO, fmt
from .common import PageHost, _add_months, _select, error_page, esc, page


class ReportsMixin(PageHost):
    def _fiscal_period(self, contract: dict[str, Any], fy: int, period: str) -> tuple[str, str] | None:
        """(start, end) ISO dates for a fiscal year/quarter, from the
        contract's own named fiscal-year start month."""
        start_month = contract.get("fiscal_year_start_month")
        if not start_month:
            return None

        start = date(fy, int(start_month), 1)
        if period == "annual":
            months = 12
        else:
            start = date.fromisoformat(_add_months(start.isoformat(), (int(period[1]) - 1) * 3))
            months = 3
        end = date.fromisoformat(_add_months(start.isoformat(), months)) - timedelta(days=1)
        return start.isoformat(), end.isoformat()

    def report_page(self, query: dict[str, str]) -> tuple[int, str, bytes, dict[str, str]]:
        contracts = self.store.list_contracts()
        fy_raw = (query.get("fy") or "").strip()
        fy = 0
        if fy_raw:
            if not re.fullmatch(r"[0-9]{1,4}", fy_raw) or not 1 <= int(fy_raw) <= 9998:
                return error_page(
                    [
                        f"fiscal year must be a calendar year 1-9998 "
                        f"(the start year, ending in the following year): "
                        f"{fy_raw}"
                    ],
                    "/report",
                )
            fy = int(fy_raw)
        period = query.get("period") or "annual"
        if period not in ("annual", "q1", "q2", "q3", "q4"):
            return error_page([f"period must be annual or q1-q4: {period}"], "/report")
        form = f"""
<h1>Quarterly / annual report</h1>
<p><small>Every total is the sum of the rows listed under it; an
original claim belongs to the fiscal quarter containing its
period-to date, and a correction contributes only its difference
in the quarter its certificate was issued, so a closed quarter
never changes. Quarters follow each contract's recorded
fiscal-year start month. Different currencies are shown side by
side, never added.</small></p>
<form method='get' action='/report'>
<label>Fiscal year (start year)</label>
<input name='fy' value='{esc(query.get("fy") or "")}'
 placeholder='e.g. 2027'>
<label>Period</label>
{
            _select(
                "period",
                [
                    ("annual", "annual"),
                    ("q1", "Q1"),
                    ("q2", "Q2"),
                    ("q3", "Q3"),
                    ("q4", "Q4"),
                ],
                period,
                required=False,
            )
        }
<button type='submit'>Show report</button>
</form>"""
        if not fy:
            return page("Report", form + "<p>enter the fiscal year and choose a period.</p>")
        sections = []
        by_currency: dict[str, dict[str, Decimal]] = {}
        for contract in contracts:
            bounds = self._fiscal_period(contract, fy, period)
            if bounds is None:
                sections.append(
                    f"<div class='card'><h2>{esc(contract['name'])}</h2>"
                    "<p>Fiscal year start month not recorded; "
                    "correct the contract settings; the program "
                    "will not guess it.</p></div>"
                )
                continue
            start, end = bounds
            rows = []
            totals = {k: ZERO for k in ("claimed", "certified", "deducted", "net")}
            latest = None
            latest_key: tuple[int, int] | None = None
            contributions = sorted(
                self.store.certified_contributions(contract["id"]),
                key=lambda c: (c["date"], c["number"], c["claim_id"]),
            )
            for contribution in contributions:
                if contribution["date"] <= end:
                    order = (contribution["number"], contribution["claim_id"])
                    if latest_key is None or order > latest_key:
                        latest_key = order
                        latest = contribution["summary"]
                if not (start <= contribution["date"] <= end):
                    continue
                for name in totals:
                    totals[name] += contribution[name]
                correction = ""
                if contribution["correction"]:
                    certified_on = contribution["certificate_date"]
                    correction = (
                        f"<br><small>correction certified {esc(certified_on)}</small>"
                        if certified_on
                        else "<br><small>correction</small>"
                    )
                rows.append(
                    f"<tr><td><a href='/claims/{contribution['claim_id']}'>"
                    f"Claim {contribution['number']}</a></td>"
                    f"<td>{esc(contribution['period_from'])} ← "
                    f"{esc(contribution['period_to'])}{correction}</td>"
                    f"<td class='num'>{fmt(contribution['claimed'])}</td>"
                    f"<td class='num'>{fmt(contribution['certified'])}</td>"
                    f"<td class='num'>{fmt(contribution['deducted'])}</td>"
                    f"<td class='num'>{fmt(contribution['net'])}</td></tr>"
                )
            currency_totals = by_currency.setdefault(contract["currency"], {k: ZERO for k in totals})
            for key in totals:
                currency_totals[key] += totals[key]
            balances = ""
            if latest is not None:
                balances = (
                    f"<p>Retention held: <span class='num'>"
                    f"{fmt(latest['retention_held_cum'])}</span> | "
                    f"Withheld amounts held: <span class='num'>"
                    f"{fmt(latest.get('withholding_held_cum') or ZERO)}</span> | "
                    f"Advance payment balance: <span class='num'>"
                    f"{fmt(latest['advance_balance'])}</span> | "
                    f"Delay damages to date: <span class='num'>"
                    f"{fmt(latest['ld_deducted_cum'])}</span> "
                    f"{esc(contract['currency'])}</p>"
                )
            sections.append(f"""
<div class='card'><h2>{esc(contract["name"])} — {esc(contract["currency"])}</h2>
<p>Fiscal year {fy}, period {esc(period)}: {esc(start)} ← {esc(end)}
(starts in month {esc(contract.get("fiscal_year_start_month"))})</p>
<table><tr><th>Claim</th><th>Period</th><th>Claimed</th>
<th>Certified</th><th>Deducted</th><th>Net certified</th></tr>
{"".join(rows) or "<tr><td colspan=6>No certified claims in this period</td></tr>"}
<tr style='font-weight:700'><td colspan='2'>Total ({esc(contract["currency"])})</td>
<td class='num'>{fmt(totals["claimed"])}</td>
<td class='num'>{fmt(totals["certified"])}</td>
<td class='num'>{fmt(totals["deducted"])}</td>
<td class='num'>{fmt(totals["net"])}</td></tr></table>
{balances}</div>""")
        combined = "".join(
            f"<p><strong>Combined {esc(currency)}:</strong> claimed "
            f"<span class='num'>{fmt(t['claimed'])}</span> | certified "
            f"<span class='num'>{fmt(t['certified'])}</span> | deducted "
            f"<span class='num'>{fmt(t['deducted'])}</span> | net "
            f"<span class='num'>{fmt(t['net'])}</span> {esc(currency)}</p>"
            for currency, t in sorted(by_currency.items())
        )
        return page(
            "Report",
            form + "".join(sections) + "<div class='card'><h2>Combined by currency</h2>" + combined + "</div>",
        )

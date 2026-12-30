"""Portfolio and workload pages across contracts."""

from __future__ import annotations

import csv
import io
from datetime import date

from ..money import (
    ZERO,
    fmt,
)
from ..store_payments_portfolio import PORTFOLIO_MONEY_KEYS
from .common import PageHost, _safe_csv_cell, error_page, esc, page


class PortfolioMixin(PageHost):
    def portfolio_page(self, query: dict[str, str]) -> tuple[int, str, bytes, dict[str, str]]:
        as_of = (query.get("as_of") or "").strip()
        form = f"""<h1>Portfolio</h1>
<form method='get' action='/portfolio'>
<label>As of date *</label>
<input name='as_of' value='{esc(as_of)}' placeholder='YYYY-MM-DD'>
<label><input type='checkbox' name='archived' value='1'
{" checked" if query.get("archived") else ""}>
include archived</label>
<button>Show</button></form>"""
        if not as_of:
            return page(
                "Portfolio",
                form + "<p>choose an as-of date; nothing is assumed and nothing is computed.</p>",
            )
        try:
            date.fromisoformat(as_of)
        except ValueError:
            return error_page([f"as_of must be a date YYYY-MM-DD: {as_of}"], "/portfolio")
        try:
            data = self.store.portfolio(as_of, include_archived=bool(query.get("archived")))
        except ValueError as exc:
            return error_page([str(exc)], "/portfolio")
        blocks = [
            form,
            f"<p>as of {esc(as_of)}; "
            f"archived {'included' if data['include_archived'] else 'excluded'}"
            f" | <a href='/portfolio.csv?as_of={esc(as_of)}'>CSV</a></p>",
        ]
        for currency, sub in sorted(data["by_currency"].items()):
            rows = ""
            for row in data["contracts"]:
                if row["contract"]["currency"] != currency:
                    continue
                c = row["contract"]
                tranches = "".join(
                    f"<tr><td>Claim {t['claim_number']}</td>"
                    f"<td>{esc(t['certificate_date'])}</td>"
                    f"<td>{esc(t['due_date'])}</td>"
                    f"<td class='num'>{fmt(t['net_payable'])}</td>"
                    f"<td class='num'>{fmt(t['allocated'])}</td>"
                    f"<td class='num'>{fmt(t['outstanding'])}</td>"
                    f"<td>{esc(t['status'])} {t['days_overdue']}</td></tr>"
                    for t in row["tranches"]
                )
                rows += (
                    f"<tr><td><a href='/contracts/{c['id']}'>"
                    f"{esc(c['name'])}</a></td><td>{esc(c['owner'])}</td>"
                    f"<td>{esc(row['stage'])}</td>"
                    f"<td>{esc(c.get('engineer') or '')}</td>"
                    f"<td>{esc(c.get('consultant') or '')}</td>"
                    f"<td class='num'>{fmt(row['original'])}</td>"
                    f"<td class='num'>{fmt(row['revised'])}</td>"
                    f"<td class='num'>{fmt(row['certified_gross'])}</td>"
                    f"<td class='num'>{fmt(row['pct_certified'])}</td>"
                    f"<td class='num'>{fmt(row['claimed_uncertified'])}</td>"
                    f"<td class='num'>{fmt(row['retention_held'])}</td>"
                    f"<td class='num'>{fmt(row['advance_outstanding'])}</td>"
                    f"<td class='num'>{fmt(row['damages'])}</td>"
                    f"<td class='num'>{fmt(row['net_payable'])}</td>"
                    f"<td class='num'>{fmt(row['paid'])}</td>"
                    f"<td class='num'>{fmt(row['outstanding'])}</td>"
                    f"<td class='num'>{fmt(row['overdue'])}</td>"
                    f"<td class='num'>{fmt(row['not_yet_due'])}</td>"
                    f"<td class='num'>{fmt(row['employer_credit'])}</td>"
                    f"<td>{esc(row['next_action'])} "
                    f"{esc(row['next_action_date'])}</td></tr>"
                    f"<tr><td colspan='20'><table>{tranches}</table></td></tr>"
                )
            blocks.append(
                f"<h2>{esc(currency)}</h2><table><tr><th>Contract</th>"
                "<th>Owner</th><th>Stage</th><th>Engineer</th>"
                "<th>Consultant</th><th>Original</th>"
                "<th>Revised</th><th>Certified</th>"
                "<th>%</th><th>Claimed</th><th>Held</th>"
                "<th>Advance</th><th>Damages</th>"
                "<th>Net</th><th>Paid</th><th>Outstanding</th>"
                "<th>Overdue</th><th>Not yet due</th>"
                "<th>Employer credit</th>"
                f"<th>Next</th></tr>{rows}"
                f"<tr><td colspan='5'>{esc(currency)} subtotal</td>"
                f"<td class='num'>{fmt(sub['original'])}</td>"
                f"<td class='num'>{fmt(sub['revised'])}</td>"
                f"<td class='num'>{fmt(sub['certified_gross'])}</td>"
                f"<td class='num'>{fmt(sub['pct_certified'])}</td>"
                f"<td class='num'>{fmt(sub['claimed_uncertified'])}</td>"
                f"<td class='num'>{fmt(sub['retention_held'])}</td>"
                f"<td class='num'>{fmt(sub['advance_outstanding'])}</td>"
                f"<td class='num'>{fmt(sub['damages'])}</td>"
                f"<td class='num'>{fmt(sub['net_payable'])}</td>"
                f"<td class='num'>{fmt(sub['paid'])}</td>"
                f"<td class='num'>{fmt(sub['outstanding'])}</td>"
                f"<td class='num'>{fmt(sub['overdue'])}</td>"
                f"<td class='num'>{fmt(sub['not_yet_due'])}</td>"
                f"<td class='num'>{fmt(sub['employer_credit'])}</td><td></td></tr>"
                "</table><p>no total across "
                "currencies.</p>"
            )
        return page("Portfolio", "".join(blocks))

    def portfolio_csv(self, query: dict[str, str]) -> tuple[int, str, bytes, dict[str, str]]:
        as_of = (query.get("as_of") or "").strip()
        if not as_of:
            return error_page(["as_of date is required"], "/portfolio")
        try:
            date.fromisoformat(as_of)
        except ValueError:
            return error_page([f"as_of must be a date YYYY-MM-DD: {as_of}"], "/portfolio")
        data = self.store.portfolio(as_of, include_archived=bool(query.get("archived")))
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["as_of", as_of, "archived", "included" if data["include_archived"] else "excluded"])
        writer.writerow(
            [
                "contract",
                "currency",
                "owner",
                "stage",
                "engineer",
                "consultant",
                *PORTFOLIO_MONEY_KEYS,
                "next_action",
                "next_action_date",
            ]
        )

        # Every text cell goes through the same formula-injection
        # guard as the claim CSV (a leading -, =, + or @ would be
        # evaluated by a spreadsheet); money cells stay numeric.
        for row in data["contracts"]:
            c = row["contract"]
            writer.writerow(
                [
                    _safe_csv_cell(c["name"]),
                    _safe_csv_cell(c["currency"]),
                    _safe_csv_cell(c["owner"]),
                    _safe_csv_cell(row["stage"]),
                    _safe_csv_cell(c.get("engineer") or ""),
                    _safe_csv_cell(c.get("consultant") or ""),
                ]
                + [f"{row[k]:.2f}" for k in PORTFOLIO_MONEY_KEYS]
                + [_safe_csv_cell(row["next_action"]), _safe_csv_cell(row["next_action_date"])]
            )
        for currency, sub in sorted(data["by_currency"].items()):
            writer.writerow(
                [_safe_csv_cell(f"{currency} subtotal"), _safe_csv_cell(currency), "", "", "", ""]
                + [f"{sub[k]:.2f}" for k in PORTFOLIO_MONEY_KEYS]
                + ["", ""]
            )
        return (200, "text/csv; charset=utf-8", out.getvalue().encode("utf-8"), {})

    def workload_page(self, query: dict[str, str]) -> tuple[int, str, bytes, dict[str, str]]:
        as_of = (query.get("as_of") or "").strip()
        form = f"""<h1>Workload</h1>
<form method='get' action='/workload'>
<label>As of date *</label>
<input name='as_of' value='{esc(as_of)}' placeholder='YYYY-MM-DD'>
<button>Show</button></form>"""
        if not as_of:
            return page("Workload", form + "<p>choose an as-of date.</p>")
        try:
            date.fromisoformat(as_of)
        except ValueError:
            return error_page([f"as_of must be a date YYYY-MM-DD: {as_of}"], "/workload")
        try:
            people = self.store.workload(as_of)
        except ValueError as exc:
            return error_page([str(exc)], "/workload")
        rows = "".join(
            f"<tr><td>{esc(r['role'])}</td><td>{esc(r['name'])}</td>"
            f"<td class='num'>{r['contracts_carried']}</td>"
            f"<td class='num'>{r['draft_claims_open']}</td>"
            f"<td class='num'>{r['awaiting_certification']}</td>"
            f"<td class='num'>{r['oldest_waiting_days']}</td>"
            f"<td class='num'>{r['overdue_tranches_owned']}</td>"
            f"<td class='num'>{r['deadlines_next_90_days']}</td></tr>"
            for r in people
        )
        return page(
            "Workload",
            form + f"<p>as of {esc(as_of)}</p><table>"
            "<tr><th>Role</th><th>Name</th>"
            "<th>Contracts</th><th>Drafts</th>"
            "<th>Awaiting</th><th>Oldest waiting days</th>"
            "<th>Overdue tranches</th>"
            "<th>Deadlines 90 days</th></tr>"
            f"{rows}</table>",
        )

    def _sub_totals_block(self, contract_id: int, as_of: str) -> str:
        if not as_of:
            return "<div class='card'><p>choose an as-of date to see totals; nothing is assumed.</p></div>"
        totals_all = self.store.subcontractor_totals(contract_id, as_of)
        blocks = []
        for currency, totals in sorted(totals_all["by_currency"].items()):
            labels = [
                ("Certified to subcontractors", "certified_gross"),
                ("Retention held", "retention_held"),
                ("Advance recovered", "advance_recovered"),
                ("Back-charges", "back_charges"),
                ("Net payable", "net_payable"),
                ("Paid", "paid"),
                ("Outstanding", "outstanding"),
            ]
            if totals["overpaid"] > ZERO:
                # Negative outstanding is money owed back, named as
                # such; gross per subcontractor, never netted against
                # amounts still owed to other subcontractors.
                labels.append(("Overpaid — owed back", "overpaid"))
            labels += [("Overdue", "overdue"), ("Carried forward", "carried_forward")]
            rows = "".join(
                f"<tr><td>{esc(label)}</td><td class='num'>{fmt(totals[key])}</td></tr>" for label, key in labels
            )
            blocks.append(
                f"<div class='card'><h2>Subcontractor totals {esc(currency)} "
                f"as of {esc(as_of)}</h2><table>{rows}</table>"
                "<p>due date not yet computable: "
                f"<span class='num'>{fmt(totals['not_yet_computable'])}</span></p></div>"
            )
        blocks.append(
            "<div class='card'><p>"
            "Linked main certified value (never added to subcontract "
            f"cost): <span class='num'>{fmt(totals_all['main_certified_value'])}</span></p></div>"
        )
        return "".join(blocks) or "<div class='card'>No subcontractors yet</div>"

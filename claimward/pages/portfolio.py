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
        form = f"""<h1>كل العقود — Portfolio</h1>
<form method='get' action='/portfolio'>
<label>حتى تاريخ — As of date *</label>
<input name='as_of' value='{esc(as_of)}' placeholder='YYYY-MM-DD'>
<label><input type='checkbox' name='archived' value='1'
{" checked" if query.get("archived") else ""}>
إظهار المؤرشفة — include archived</label>
<button>عرض — Show</button></form>"""
        if not as_of:
            return page(
                "كل العقود",
                form + "<p>اختر تاريخ العرض — choose an as-of date; nothing is assumed and nothing is computed.</p>",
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
            f"<p>حتى {esc(as_of)} — as of {esc(as_of)}; "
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
                    f"<tr><td>مستخلص {t['claim_number']}</td>"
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
                    f"<td>{esc(row['next_action'])} "
                    f"{esc(row['next_action_date'])}</td></tr>"
                    f"<tr><td colspan='19'><table>{tranches}</table></td></tr>"
                )
            blocks.append(
                f"<h2>{esc(currency)}</h2><table><tr><th>العقد Contract</th>"
                "<th>المالك Owner</th><th>المرحلة Stage</th><th>المهندس</th>"
                "<th>الاستشاري</th><th>الأصلي Original</th>"
                "<th>المعدّل Revised</th><th>معتمد Certified</th>"
                "<th>%</th><th>مطالب Claimed</th><th>محتجز Held</th>"
                "<th>دفعة باقية Advance</th><th>غرامة Damages</th>"
                "<th>صافي Net</th><th>مدفوع Paid</th><th>باقي Outstanding</th>"
                "<th>متأخر Overdue</th><th>مش مستحق Not yet due</th>"
                f"<th>التالي Next</th></tr>{rows}"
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
                f"<td class='num'>{fmt(sub['not_yet_due'])}</td><td></td></tr>"
                "</table><p>مفيش إجمالي عبر العملات — no total across "
                "currencies.</p>"
            )
        return page("كل العقود", "".join(blocks))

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
        form = f"""<h1>حمل الشغل — Workload</h1>
<form method='get' action='/workload'>
<label>حتى تاريخ — As of date *</label>
<input name='as_of' value='{esc(as_of)}' placeholder='YYYY-MM-DD'>
<button>عرض — Show</button></form>"""
        if not as_of:
            return page("حمل الشغل", form + "<p>اختر تاريخ العرض — choose an as-of date.</p>")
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
            "حمل الشغل",
            form + f"<p>حتى {esc(as_of)} — as of {esc(as_of)}</p><table>"
            "<tr><th>الدور Role</th><th>الاسم Name</th>"
            "<th>عقود Contracts</th><th>مسودات Drafts</th>"
            "<th>منتظر اعتماد Awaiting</th><th>أقدم انتظار أيام</th>"
            "<th>شرائح متأخرة Overdue tranches</th>"
            "<th>مواعيد 90 يوم Deadlines</th></tr>"
            f"{rows}</table>",
        )

    def _sub_totals_block(self, contract_id: int, as_of: str) -> str:
        if not as_of:
            return (
                "<div class='card'><p>اختر تاريخ العرض — choose an "
                "as-of date to see totals; nothing is assumed.</p></div>"
            )
        totals_all = self.store.subcontractor_totals(contract_id, as_of)
        blocks = []
        for currency, totals in sorted(totals_all["by_currency"].items()):
            labels = [
                ("معتمد Certified to subcontractors", "certified_gross"),
                ("محتجز Retention held", "retention_held"),
                ("دفعة مستردة Advance recovered", "advance_recovered"),
                ("خصومات مستحقات Back-charges", "back_charges"),
                ("صافي مستحق Net payable", "net_payable"),
                ("مدفوع Paid", "paid"),
                ("باقي Outstanding", "outstanding"),
            ]
            if totals["overpaid"] > ZERO:
                # Negative outstanding is money owed back, named as
                # such; gross per subcontractor, never netted against
                # amounts still owed to other subcontractors.
                labels.append(("مدفوع زيادة مستحق الرد Overpaid — owed back", "overpaid"))
            labels += [("متأخر Overdue", "overdue"), ("مرحّل Carried forward", "carried_forward")]
            rows = "".join(
                f"<tr><td>{esc(label)}</td><td class='num'>{fmt(totals[key])}</td></tr>" for label, key in labels
            )
            blocks.append(
                f"<div class='card'><h2>إجماليات {esc(currency)} حتى "
                f"{esc(as_of)} — Subcontractor totals {esc(currency)} "
                f"as of {esc(as_of)}</h2><table>{rows}</table>"
                "<p>due date not yet computable: "
                f"<span class='num'>{fmt(totals['not_yet_computable'])}</span></p></div>"
            )
        blocks.append(
            "<div class='card'><p>قيمة البنود الرئيسية المرتبطة المعتمدة "
            "Linked main certified value (never added to subcontract "
            f"cost): <span class='num'>{fmt(totals_all['main_certified_value'])}</span></p></div>"
        )
        return "".join(blocks) or "<div class='card'>لا تعاقدات باطن بعد</div>"

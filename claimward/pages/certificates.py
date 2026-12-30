"""Payment certificate register page: claimed vs certified."""

from __future__ import annotations

import csv
import io
from decimal import Decimal

from ..money import fmt
from .common import PageHost, Response, _safe_csv_cell, error_page, esc, page

_STATE_AR = {
    "certified": "معتمد — certified",
    "pending_certification": "مقدّم ومنتظر الاعتماد — pending certification",
    "not_submitted": "لسه ما اتقدّمش — not submitted",
    "superseded": "نسخة مستبدلة بره الإجمالي — superseded, outside totals",
    "returned": "مرتجع للتصحيح بره إجمالي المنتظر — returned, outside pending",
}


def _money(value: Decimal | None) -> str:
    return "—" if value is None else fmt(value)


def _pct(value: Decimal | None) -> str:
    return "غير معرّفة — undefined" if value is None else f"{value:.4f}"


class CertificatesMixin(PageHost):
    def certificates_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        register = self.store.certificate_register(contract_id)
        totals = register["totals"]
        rows = "".join(
            f"<tr><td>{r['claim_number']}</td>"
            f"<td>{esc(r['period_from'])} – {esc(r['period_to'])}</td>"
            f"<td>{esc(_STATE_AR[r['state']])}</td>"
            f"<td>{esc(r['submitted_date']) or '—'}</td>"
            f"<td class='num'>{_money(r['claimed_net'])}</td>"
            f"<td>{esc(r['certificate_date']) or '—'}</td>"
            f"<td class='num'>{_money(r['certified_net'])}</td>"
            f"<td class='num'>{_money(r['variance'])}</td>"
            f"<td class='num'>{esc(_pct(r['variance_pct'])) if r['state'] == 'certified' else '—'}</td></tr>"
            for r in register["rows"]
        )
        body = f"""
<h1>سجل شهادات الدفع — Payment certificate register</h1>
<p><a href='/contracts/{contract_id}'>رجوع للعقد — Back to contract</a></p>
<p>كل مستخلص: الصافي المقدّم زي ما اتجمّد وقت التقديم قصاد الصافي
المعتمد زي ما اتجمّد في الشهادة، والفرق بينهم بالمبلغ ونسبته من
المقدّم (GCC 44: المعتمد هو اللي بيتدفع، والفرق هو خصم الاستشاري
اللي محتاج سبب). المسودة مالها رقم مقدّم، والمقدّم المنتظر الاعتماد
بره إجمالي المعتمد، والنسخة المستبدلة بره الإجمالي عشان مفيش
مستخلص يتحسب مرتين. (Each claim: the net as frozen at submission
against the net as frozen in its certificate, variance in money and
as a percent of claimed, GCC 44. Drafts carry no claimed figure,
pending claims stay out of the certified totals, superseded
versions are named and excluded.)</p>
<table><tr><th>رقم No.</th><th>الفترة Period</th><th>الحالة State</th>
<th>اتقدّم Submitted</th>
<th>المقدّم Claimed ({esc(contract["currency"])})</th>
<th>الشهادة Certificate</th><th>المعتمد Certified</th>
<th>الفرق Variance</th><th>الفرق % من المقدّم Variance %</th></tr>
{rows}
<tr><th colspan='4'>إجمالي المعتمد ({totals["certified_claims"]} مستخلص)
— Certified totals ({totals["certified_claims"]} claims)</th>
<th class='num'>{fmt(totals["claimed_net"])}</th><th></th>
<th class='num'>{fmt(totals["certified_net"])}</th>
<th class='num'>{fmt(totals["variance"])}</th><th></th></tr></table>
<p>منتظر الاعتماد: {totals["pending_claims"]} مستخلص بمقدّم
{fmt(totals["pending_claimed_net"])} {esc(contract["currency"])} —
لسه ما اتقدّمش: {totals["not_submitted"]} — نسخ مستبدلة:
{totals["superseded"]} — مرتجع للتصحيح: {totals["returned"]}.
(Pending certification:
{totals["pending_claims"]} claims claiming
{fmt(totals["pending_claimed_net"])}; not submitted:
{totals["not_submitted"]}; superseded versions:
{totals["superseded"]}; returned: {totals["returned"]}.)</p>
<p><a href='/contracts/{contract_id}/certificates.csv'>تصدير CSV —
Export CSV</a></p>"""
        return page("سجل شهادات الدفع — Payment certificate register", body)

    def certificates_csv(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        register = self.store.certificate_register(contract_id)
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "claim_number",
                "version",
                "period_from",
                "period_to",
                "state",
                "submitted_date",
                "claimed_net",
                "certificate_date",
                "certified_net",
                "variance",
                "variance_pct_of_claimed",
                "currency",
            ]
        )
        for r in register["rows"]:
            writer.writerow(
                [
                    r["claim_number"],
                    r["version"],
                    r["period_from"],
                    r["period_to"],
                    r["state"],
                    r["submitted_date"],
                    "" if r["claimed_net"] is None else f"{r['claimed_net']:.2f}",
                    r["certificate_date"],
                    "" if r["certified_net"] is None else f"{r['certified_net']:.2f}",
                    "" if r["variance"] is None else f"{r['variance']:.2f}",
                    "" if r["variance_pct"] is None else f"{r['variance_pct']:.4f}",
                    _safe_csv_cell(contract["currency"]),
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8"),
            {"Content-Disposition": f"attachment; filename=certificates-{contract_id}.csv"},
        )

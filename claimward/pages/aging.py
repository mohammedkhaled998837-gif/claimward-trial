"""Receivables aging page: certified unpaid in declared buckets."""

from __future__ import annotations

import csv
import io

from ..money import fmt
from ..store_payments_portfolio import parse_aging_edges
from .common import PageHost, Query, Response, _safe_csv_cell, error_page, esc, page

_BUCKET_LABELS = {
    "not_yet_due": "not yet due",
    "no_due_date": "no due date recorded",
}


def _bucket_label(label: str) -> str:
    if label in _BUCKET_LABELS:
        return _BUCKET_LABELS[label]
    if label.startswith("over_"):
        return f"over {label[5:]} days overdue"
    _low, _high = label.split("-")
    return f"{label} days overdue"


class AgingMixin(PageHost):
    def _aging_inputs(self, query: Query) -> tuple[str, list[int]]:
        as_of = (query.get("as_of") or "").strip()
        if not as_of:
            raise ValueError("as_of is required: declare the aging date (YYYY-MM-DD) — nothing was aged or exported")
        return as_of, parse_aging_edges(query.get("edges") or "")

    def aging_page(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        form = f"""
<h1>Receivables aging</h1>
<p><a href='/contracts/{contract_id}'>Back to contract</a></p>
<p>Certified and not yet paid, divided into overdue buckets whose
edges you declare in days. The due date is the first certificate
in the claim's chain plus the payment days recorded in the
contract (the GCC 45 period as written in the contract), so a
correction never resets the age of certified money.</p>
<form method='get' action='/contracts/{contract_id}/aging'>
<label>As of <input name='as_of' placeholder='YYYY-MM-DD'
value='{esc(query.get("as_of") or "")}' required></label>
<label>Bucket edges, days overdue
<input name='edges' placeholder='30,60,90'
value='{esc(query.get("edges") or "")}' required></label>
<button>Show aging</button></form>"""
        if not query.get("as_of") and not query.get("edges"):
            return page("Receivables aging", form)
        try:
            as_of, edges = self._aging_inputs(query)
            aging = self.store.receivables_aging(contract_id, as_of, edges)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/aging", status=400)
        bucket_rows = "".join(
            f"<tr><td>{esc(_bucket_label(b['label']))}</td>"
            f"<td class='num'>{b['claims']}</td>"
            f"<td class='num'>{fmt(b['amount'])}</td></tr>"
            for b in aging["buckets"]
        )
        detail_rows = "".join(
            f"<tr><td>{r['claim_number']}</td>"
            f"<td>{esc(r['certificate_date'])}</td>"
            f"<td>{esc(r['due_date']) or '—'}</td>"
            f"<td class='num'>{r['days_overdue']}</td>"
            f"<td class='num'>{fmt(r['net_payable'])}</td>"
            f"<td class='num'>{fmt(r['allocated'])}</td>"
            f"<td class='num'>{fmt(r['outstanding'])}</td>"
            f"<td>{esc(_bucket_label(r['bucket']))}</td></tr>"
            for r in aging["rows"]
        )
        body = (
            form
            + f"""
<h2>Buckets as of {esc(aging["as_of"])}</h2>
<table><tr><th>Bucket</th><th>Claims</th>
<th>Amount ({esc(contract["currency"])})</th></tr>
{bucket_rows}
<tr><th>Total outstanding</th>
<th class='num'>{len(aging["rows"])}</th>
<th class='num'>{fmt(aging["total_outstanding"])}</th></tr></table>
<p>Employer credit (paid more than the corrected net, owed
back): <span class='num'>{fmt(aging["employer_credit"])}</span></p>
<p>Fully paid tranches are outside the table and are counted:
{aging["paid_tranches"]}
(Fully paid tranches excluded and counted: {aging["paid_tranches"]}.)</p>
<p><a href='/contracts/{contract_id}/aging.csv?as_of={esc(aging["as_of"])}
&amp;edges={esc(",".join(str(e) for e in edges))}'>Export CSV</a></p>
<h2>Each claim</h2>
<table><tr><th>No.</th><th>Certificate</th>
<th>Due</th><th>Days overdue</th>
<th>Net</th><th>Allocated</th>
<th>Outstanding</th><th>Bucket</th></tr>
{detail_rows}</table>"""
        )
        return page("Receivables aging", body)

    def aging_csv(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        try:
            as_of, edges = self._aging_inputs(query)
            aging = self.store.receivables_aging(contract_id, as_of, edges)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/aging", status=400)
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["bucket", "claims", "amount", "currency", "as_of", "edges"])
        edges_text = ",".join(str(e) for e in edges)
        for bucket in aging["buckets"]:
            writer.writerow(
                [
                    _safe_csv_cell(bucket["label"]),
                    bucket["claims"],
                    f"{bucket['amount']:.2f}",
                    _safe_csv_cell(contract["currency"]),
                    aging["as_of"],
                    edges_text,
                ]
            )
        writer.writerow(
            [
                "employer_credit",
                "",
                f"{aging['employer_credit']:.2f}",
                _safe_csv_cell(contract["currency"]),
                aging["as_of"],
                edges_text,
            ]
        )
        writer.writerow(
            [
                "total",
                len(aging["rows"]),
                f"{aging['total_outstanding']:.2f}",
                _safe_csv_cell(contract["currency"]),
                aging["as_of"],
                edges_text,
            ]
        )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8"),
            {"Content-Disposition": f"attachment; filename=aging-{contract_id}.csv"},
        )

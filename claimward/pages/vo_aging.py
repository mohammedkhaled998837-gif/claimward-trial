"""Variation instruction aging page: unapproved value at risk."""

from __future__ import annotations

import csv
import io

from ..money import fmt
from .common import PageHost, Query, Response, _safe_csv_cell, error_page, esc, page

_STATE_AR = {
    "approved": "معتمد — approved",
    "unapproved": "لسه غير معتمد — unapproved",
    "unpriced": "غير مسعّر — unpriced (new item without a rate)",
    "undated": "من غير تاريخ تعليم مسجل — no instruction date recorded",
    "instructed_after_as_of": "تعليمه بعد تاريخ العرض — instructed after the as-of date",
}


class VoAgingMixin(PageHost):
    def _vo_aging_inputs(self, query: Query) -> str:
        as_of = (query.get("as_of") or "").strip()
        if not as_of:
            raise ValueError("as_of is required: declare the aging date (YYYY-MM-DD) — nothing was aged or exported")
        return as_of

    def vo_aging_page(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        form = f"""
<h1>تقادم أوامر التغيير — Variation instruction aging</h1>
<p><a href='/contracts/{contract_id}'>رجوع للعقد — Back to contract</a></p>
<p>أوامر تغيير اتعلّمت ولسه ما اتعتمدتش: عمرها من تاريخ التعليم
المسجل، وقيمتها المعرضة للخطر محسوبة زي ما تطبيقها هيحسبها.
اللي من غير تاريخ تعليم بيتمسّى، واللي فيه بند جديد من غير فئة
غير مسعّر وبره مجموع القيمة. مفيش ميعاد اعتماد مخترع: العمر
بيتعرض ومابيتحكمش عليه. (Instructed but unapproved variation
orders aged from their recorded instruction date to a date you
declare, GCC 42; value at risk is the lines value applying them
would add. Undated and unpriced orders are named, never guessed
or zeroed, and no approval deadline is invented.)</p>
<form method='get' action='/contracts/{contract_id}/vo-aging'>
<label>حتى تاريخ As of <input name='as_of' placeholder='YYYY-MM-DD'
value='{esc(query.get("as_of") or "")}' required></label>
<button>اعرض التقادم — Show aging</button></form>"""
        if not query.get("as_of"):
            return page("تقادم أوامر التغيير — Variation aging", form)
        try:
            aging = self.store.vo_aging(contract_id, self._vo_aging_inputs(query))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/vo-aging", status=400)
        rows = "".join(
            f"<tr><td>{esc(r['number'])}</td><td>{esc(r['title'])}</td>"
            f"<td>{esc(_STATE_AR[r['state']])}</td>"
            f"<td>{esc(r['instruction_date']) or '—'}</td>"
            f"<td class='num'>{r['age_days'] if r['age_days'] is not None else '—'}</td>"
            f"<td class='num'>{r['approval_lag_days'] if r['approval_lag_days'] is not None else '—'}</td>"
            f"<td class='num'>{fmt(r['value']) if r['value'] is not None else 'غير مسعّر — unpriced'}</td></tr>"
            for r in aging["rows"]
        )
        body = (
            form
            + f"""
<h2>حتى {esc(aging["as_of"])} — As of {esc(aging["as_of"])}</h2>
<p>غير معتمد: {aging["unapproved"]} — قيمة معرضة للخطر
Value at risk: <b>{fmt(aging["value_at_risk"])}</b>
{esc(contract["currency"])}؛ غير مسعّر: {aging["unpriced"]}؛
من غير تاريخ تعليم: {aging["undated"]}؛ أقدم غير معتمد مؤرخ:
{esc(aging["oldest_unapproved"] or "—")}؛ معتمد:
{aging["approved"]} بقيمة {fmt(aging["approved_value"])}؛
مسحوب بره الحساب: {aging["withdrawn"]}.
(Unapproved {aging["unapproved"]}, value at risk
{fmt(aging["value_at_risk"])}, unpriced {aging["unpriced"]},
undated {aging["undated"]}, approved {aging["approved"]},
withdrawn excluded {aging["withdrawn"]}.)</p>
<p><a href='/contracts/{contract_id}/vo-aging.csv?as_of={esc(aging["as_of"])}'>
تصدير CSV — Export CSV</a></p>
<table><tr><th>رقم VO</th><th>العنوان Title</th><th>الحالة State</th>
<th>تاريخ التعليم Instructed</th><th>العمر (يوم) Age days</th>
<th>مدة الاعتماد Approval lag</th>
<th>القيمة Value ({esc(contract["currency"])})</th></tr>
{rows}</table>"""
        )
        return page("تقادم أوامر التغيير — Variation aging", body)

    def vo_aging_csv(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        try:
            aging = self.store.vo_aging(contract_id, self._vo_aging_inputs(query))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/vo-aging", status=400)
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "vo_number",
                "title",
                "state",
                "instruction_date",
                "age_days",
                "approval_lag_days",
                "value",
                "currency",
                "as_of",
            ]
        )
        for r in aging["rows"]:
            writer.writerow(
                [
                    _safe_csv_cell(r["number"]),
                    _safe_csv_cell(r["title"]),
                    r["state"],
                    r["instruction_date"],
                    "" if r["age_days"] is None else r["age_days"],
                    "" if r["approval_lag_days"] is None else r["approval_lag_days"],
                    "" if r["value"] is None else f"{r['value']:.2f}",
                    _safe_csv_cell(contract["currency"]),
                    aging["as_of"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8"),
            {"Content-Disposition": f"attachment; filename=vo-aging-{contract_id}.csv"},
        )

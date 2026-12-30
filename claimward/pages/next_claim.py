"""Next-claim forecast page: measured work plus materials."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..money import fmt, fmt_qty
from .common import PageHost, Response, _safe_csv_cell, error_page, esc, page


class NextClaimMixin(PageHost):
    def next_claim_forecast_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        raw_pct = query.get("expected_pct", "")
        result = ""
        export_link = ""
        if raw_pct.strip():
            try:
                forecast = self.store.next_claim_forecast(contract_id, raw_pct)
            except ValueError as exc:
                return error_page([str(exc)], f"/contracts/{contract_id}/next-claim-forecast")
            result = self._forecast_block(forecast)
            export_link = (
                f" | <a href='/contracts/{contract_id}/next-claim-forecast.csv"
                f"?expected_pct={esc(raw_pct.strip())}'>تصدير CSV — Export</a>"
            )
        body = f"""
<h1>توقع المستخلص الجاي — Next-claim forecast</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a>{export_link}</p>
<p>التوقع من الشغل المقاس ولسه ما اتعتمدش (كميات أحدث
مستخلص مسودة أو مقدّم ناقص المعتمد بند بند) زائد تغيّر
موقف المواد في الموقع من آخر اعتماد. نسبة الاعتماد
المتوقعة انت اللي تكتبها كل مرة — مفيش نسبة افتراضية.
الأرقام إجمالية قبل الاحتجاز واسترداد الدفعة المقدمة
والغرامات. (Forecast from measured-but-uncertified work —
the latest draft or submitted claim's cumulative quantities
minus certified, item by item — plus the change in the
materials-on-site position since certification. The expected
certification percentage is yours to enter every time; none
is assumed. Figures are gross, before retention, advance
recovery and damages.)</p>
<form method='get' action='/contracts/{contract_id}/next-claim-forecast'>
<div><label>نسبة الاعتماد المتوقعة % Expected certification % *</label>
<input name='expected_pct' value='{esc(raw_pct)}' required></div>
<button>احسب التوقع — Forecast</button></form>
{result}"""
        return page("توقع المستخلص الجاي", body)

    def _forecast_block(self, forecast: dict[str, Any]) -> str:
        rows = "".join(
            f"<tr><td class='code'>{esc(line['code'])}</td><td>{esc(line['description'])}</td>"
            f"<td class='num'>{fmt_qty(line['certified_qty'])}</td>"
            f"<td class='num'>{fmt(line['certified_amount'])}</td>"
            f"<td class='num'>{fmt_qty(line['measured_qty'])}</td>"
            f"<td class='num'>{fmt(line['measured_amount'])}</td>"
            f"<td class='num'>{fmt(line['uncertified_amount'])}</td></tr>"
            for line in forecast["lines"]
        )
        open_text = (
            f"مستخلص {forecast['open_claim_number']} ({esc(forecast['open_claim_status'])})"
            if forecast["open_claim_number"] is not None
            else "مفيش مستخلص مفتوح — no open claim"
        )
        return f"""
<div class='card'><h2>التوقع — Forecast ({esc(forecast["currency"])})</h2>
<p>أساس القياس Measured from: {open_text} |
نسبة الاعتماد المتوقعة Expected %: {esc(forecast["expected_pct"])}</p>
<table><tr><th>بند Item</th><th>وصف Description</th>
<th>كمية معتمدة Certified qty</th><th>قيمة معتمدة Certified</th>
<th>كمية مقاسة Measured qty</th><th>قيمة مقاسة Measured</th>
<th>لسه ما اتعتمدش Uncertified</th></tr>{rows}</table>
<table>
<tr><td>شغل معتمد تراكمي Certified work (cumulative)</td>
<td class='num'>{fmt(forecast["certified_work_cum"])}</td></tr>
<tr><td>شغل مقاس تراكمي Measured work (cumulative)</td>
<td class='num'>{fmt(forecast["measured_work_cum"])}</td></tr>
<tr><td>شغل مقاس لسه ما اتعتمدش Measured, uncertified</td>
<td class='num'>{fmt(forecast["uncertified_work"])}</td></tr>
<tr><td>مواد في الموقع دلوقتي Materials on site now</td>
<td class='num'>{fmt(forecast["materials_on_site_cum"])}</td></tr>
<tr><td>مواد معتمدة قبل كده Materials already certified</td>
<td class='num'>{fmt(forecast["materials_certified_cum"])}</td></tr>
<tr><td>تغيّر المواد Materials change</td>
<td class='num'>{fmt(forecast["materials_delta"])}</td></tr>
<tr><td><strong>إجمالي المستخلص الجاي المتوقع Forecast gross</strong></td>
<td class='num'><strong>{fmt(forecast["forecast_gross"])}</strong></td></tr>
<tr><td><strong>المتوقع اعتماده Expected certified gross</strong></td>
<td class='num'><strong>{fmt(forecast["expected_certified_gross"])}</strong></td></tr>
<tr><td>الباقي بعد المتوقع Remaining after expected</td>
<td class='num'>{fmt(forecast["remaining_after_expected"])}</td></tr>
</table></div>"""

    def next_claim_forecast_csv(self, contract_id: int, query: dict[str, str]) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        try:
            forecast = self.store.next_claim_forecast(contract_id, query.get("expected_pct", ""))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/next-claim-forecast")
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["expected_pct", str(forecast["expected_pct"])])
        writer.writerow(["currency", _safe_csv_cell(forecast["currency"])])
        writer.writerow(
            [
                "item_code",
                "description",
                "certified_qty",
                "certified_amount",
                "measured_qty",
                "measured_amount",
                "uncertified_amount",
            ]
        )
        for line in forecast["lines"]:
            writer.writerow(
                [
                    _safe_csv_cell(line["code"]),
                    _safe_csv_cell(line["description"]),
                    str(line["certified_qty"]),
                    str(line["certified_amount"]),
                    str(line["measured_qty"]),
                    str(line["measured_amount"]),
                    str(line["uncertified_amount"]),
                ]
            )
        for key in (
            "certified_work_cum",
            "measured_work_cum",
            "uncertified_work",
            "materials_on_site_cum",
            "materials_certified_cum",
            "materials_delta",
            "forecast_gross",
            "expected_certified_gross",
            "remaining_after_expected",
        ):
            writer.writerow([key, str(forecast[key])])
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode(),
            {"Content-Disposition": "attachment; filename=next-claim-forecast.csv"},
        )

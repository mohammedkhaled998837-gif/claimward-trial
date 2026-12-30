"""Cash flow forecast register page (SPD GCC 43.1)."""

from __future__ import annotations

import csv
import io
from decimal import Decimal
from typing import Any

from ..money import ZERO, fmt, fmt_exact
from .common import Form, PageHost, Response, _first, _safe_csv_cell, csv_attachment, error_page, esc, page, redirect
from .five_nav import five_nav
from .search import filter_rows, hidden_search, kept_search, search_box


class ForecastsMixin(PageHost):
    def cash_flow_forecasts_page(self, contract_id: int, query: dict[str, str] | None = None) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_cash_flow_forecasts(contract_id)
        q = (query or {}).get("q", "")
        current = self.store.current_cash_flow_forecast(contract_id)
        actual = self.store.certified_net_by_month(contract_id)
        blocks = []
        for r in rows:
            is_current = current is not None and r["id"] == current["id"]
            if r["status"] == "cancelled":
                status = "ملغي بسبب — cancelled with reason"
            elif is_current:
                status = "الحالي — current"
            else:
                status = "واقف واتبدل بالأحدث — standing, superseded by the latest"
            total = sum((Decimal(line["amount"]) for line in r["lines"]), ZERO)
            lines_html = "".join(
                f"<tr><td>{esc(line['month'])}</td><td class='num'>{fmt(line['amount'])}</td></tr>"
                for line in r["lines"]
            )
            action_name = "cancel" if r["status"] == "standing" else "restore"
            action_label = (
                "الغِ التوقع بسبب — Cancel forecast"
                if action_name == "cancel"
                else "استرجع التوقع بسبب — Restore forecast"
            )
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>تاريخ التوقع Forecast date: {esc(r["forecast_date"])} |
العملة Currency: {esc(r["currency"])} |
الحالة Status: <strong>{status}</strong> |
الإجمالي Total: <span class='num'>{fmt(total)}</span></p>
<table><tr><th>الشهر Month</th><th>المتوقع Forecast</th></tr>{lines_html}</table>
<form method='post' action='/cash-flow-forecasts/{r["id"]}/{action_name}'>
{hidden_search(q)}
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>""")
        comparison = ""
        receipts_section = ""
        if current is not None:
            _, forecast, result = self.store.converted_current_forecast(contract_id)
            if forecast is not None:
                converted_note = (
                    ""
                    if result is None
                    else (
                        f"<p>التوقع الحالي بعملة {esc(current['currency'])} "
                        f"اتحول لعملة العقد {esc(contract['currency'])} بسعر "
                        f"صرف العقد المسجل {esc(result['reference'])} "
                        f"({esc(result['rate'])}, {esc(result['rate_basis'])}) "
                        "حسب GCC 43.1. (Current forecast converted to the "
                        "contract currency at the recorded Contract exchange "
                        f"rate {esc(result['reference'])}, GCC 43.1.)</p>"
                    )
                )
                months = sorted(set(forecast) | set(actual))
                rows_html = []
                for month in months:
                    f_amount = forecast.get(month)
                    a_amount = actual.get(month)
                    if f_amount is None:
                        rows_html.append(
                            f"<tr><td>{esc(month)}</td><td>مفيش سطر توقع — no forecast line</td>"
                            f"<td class='num'>{fmt(a_amount)}</td><td>—</td></tr>"
                        )
                    elif a_amount is None:
                        rows_html.append(
                            f"<tr><td>{esc(month)}</td><td class='num'>{fmt(f_amount)}</td>"
                            "<td>لسه مفيش معتمد — no certified claim yet</td><td>—</td></tr>"
                        )
                    else:
                        rows_html.append(
                            f"<tr><td>{esc(month)}</td><td class='num'>{fmt(f_amount)}</td>"
                            f"<td class='num'>{fmt(a_amount)}</td>"
                            f"<td class='num'>{fmt(a_amount - f_amount)}</td></tr>"
                        )
                forecast_total = sum(forecast.values(), ZERO)
                actual_total = sum(actual.values(), ZERO)
                comparison = f"""
<div class='card'><h2>المتوقع قصاد المعتمد فعليًا — Forecast vs actual certified</h2>
<p>الفعلي هو صافي المستخلصات المعتمدة مجمعًا بشهر نهاية فترة كل
مستخلص، والفرق = الفعلي − المتوقع. (Actual is certified net by
claim period-end month; difference = actual − forecast.)</p>
{converted_note}
<table><tr><th>الشهر Month</th><th>المتوقع Forecast</th>
<th>المعتمد فعليًا Actual certified</th><th>الفرق Difference</th></tr>
{"".join(rows_html)}
<tr><th>الإجمالي Total</th><th class='num'>{fmt(forecast_total)}</th>
<th class='num'>{fmt(actual_total)}</th>
<th class='num'>{fmt(actual_total - forecast_total)}</th></tr></table></div>"""
                receipts = self.store.cash_receipts_comparison(contract_id)
                receipt_rows = []
                for row in receipts["rows"]:
                    if row["forecast"] is None:
                        forecast_cell = "مفيش سطر توقع — no forecast line"
                        variance_cell = "—"
                    else:
                        forecast_cell = fmt(row["forecast"])
                        variance_cell = fmt(row["variance"])
                    receipt_rows.append(
                        f"<tr><td>{esc(row['month'])}</td>"
                        f"<td class='num'>{forecast_cell}</td>"
                        f"<td class='num'>{fmt(row['receipts'])}</td>"
                        f"<td class='num'>{variance_cell}</td>"
                        f"<td class='num'>{fmt(row['cumulative_forecast'])}</td>"
                        f"<td class='num'>{fmt(row['cumulative_receipts'])}</td>"
                        f"<td class='num'>{fmt(row['cumulative_variance'])}</td></tr>"
                    )
                receipts_section = f"""
<div class='card'><h2>المتوقع قصاد المقبوض فعليًا — Forecast vs actual receipts</h2>
<p>المقبوض هو الدفعات الواقفة مجمعة بشهر تاريخ دفعها، والدفعة
المعكوسة ما بتتحسبش؛ شهر توقع من غير دفعات مقبوضه صفر وفرقه
سالب بكامل التوقع، والفرق = المقبوض − المتوقع شهريًا وتراكميًا.
(Actual receipts are standing payments grouped by the month paid;
reversed payments count nowhere. A forecast month with no payment
shows receipts 0 and its full negative variance; variance =
receipts − forecast, monthly and cumulative.)</p>
{converted_note}
<table><tr><th>الشهر Month</th><th>المتوقع Forecast</th>
<th>المقبوض فعليًا Actual receipts</th><th>الفرق Variance</th>
<th>تراكمي متوقع Cumulative forecast</th>
<th>تراكمي مقبوض Cumulative receipts</th>
<th>فرق تراكمي Cumulative variance</th></tr>
{"".join(receipt_rows)}
<tr><th>الإجمالي Total</th><th class='num'>{fmt(receipts["forecast_total"])}</th>
<th class='num'>{fmt(receipts["receipts_total"])}</th>
<th class='num'>{fmt(receipts["receipts_total"] - receipts["forecast_total"])}</th>
<td></td><td></td><td></td></tr></table>
<p class='noprint'><a href='/contracts/{contract_id}/cash-receipts.csv'>تصدير المقبوض قصاد المتوقع CSV — Export forecast vs actual receipts CSV</a></p></div>"""
            else:
                comparison = f"""
<div class='card'><h2>المتوقع قصاد المعتمد فعليًا — Forecast vs actual certified</h2>
<p>التوقع الحالي بعملة {esc(current["currency"])} وعملة العقد
{esc(contract["currency"])}: مش بيتحول ومش بيتقارن هنا — التحويل
في GCC 43.1 بأسعار صرف العقد، ومفيش سعر صرف عقد واقف مسجل
للزوج ده فالبرنامج مش بيخترع سعر؛ سجّل السعر من صفحة أسعار
صرف العقد. (Current forecast is in
{esc(current["currency"])}, contract currency is
{esc(contract["currency"])}: not converted and not compared here —
GCC 43.1 conversion uses Contract exchange rates and no standing
rate is recorded for this pair, so no rate is invented.)</p></div>"""
                receipts_section = f"""
<div class='card'><h2>المتوقع قصاد المقبوض فعليًا — Forecast vs actual receipts</h2>
<p>المقبوض الفعلي بعملة العقد {esc(contract["currency"])} إجماليه
<span class='num'>{fmt(self.store.cash_receipts_comparison(contract_id)["receipts_total"])}</span>،
بس التوقع الحالي بعملة {esc(current["currency"])} ومفيش سعر صرف
عقد واقف مسجل للزوج ده، فالمقارنة والتصدير واقفين لحد ما السعر
يتسجل ومفيش سعر بيتخترع. (Actual receipts in the contract
currency total the amount above, but the current forecast is in
{esc(current["currency"])} with no standing Contract exchange rate
recorded for the pair, so comparison and export wait for that rate;
none is invented.)</p></div>"""

        cost = self.store.cost_position_summary(contract_id)
        cost_rows = self.store.list_cost_positions(contract_id)
        cur = cost["current"]
        if cur is None:
            cost_html = "<p>لسه مفيش موقف تكلفة مسجل — no cost position recorded yet.</p>"
        elif not cost["converted"]:
            cost_html = (
                f"<p>موقف التكلفة الحالي {esc(cur['reference'])} بعملة "
                f"{esc(cur['currency'])} وعملة العقد {esc(contract['currency'])}: "
                "مش بيتحول ومش بيتقارن — مفيش سعر صرف عقد واقف مسجل للزوج "
                "ده ومفيش سعر بيتخترع. (Current cost position is in "
                f"{esc(cur['currency'])}, contract currency is "
                f"{esc(contract['currency'])}: not converted and not compared; "
                "no standing Contract exchange rate is recorded.)</p>"
                f"<p>التكلفة الفعلية Actual cost: <span class='num'>{fmt_exact(cost['actual_cost'])}</span> | "
                f"تكلفة الإتمام Cost to complete: <span class='num'>{fmt_exact(cost['cost_to_complete'])}</span> | "
                f"التكلفة النهائية المتوقعة Forecast final cost: <span class='num'>{fmt_exact(cost['forecast_final_cost'])}</span> | "
                f"الالتزامات Commitments: <span class='num'>{fmt_exact(cost['commitments_total'])}</span></p>"
            )
        else:
            headroom = cost["commitments_headroom"]
            over = (
                " <strong>الالتزامات عدّت الباقي من قيمة العقد — over-committed "
                "against the remaining contract value.</strong>"
                if headroom < 0
                else ""
            )
            conversion_note = ""
            if cost["conversion_reference"]:
                conversion_note = (
                    f"<p>الجدول بعملة العقد {esc(contract['currency'])}: موقف التكلفة "
                    f"المسجل بعملة {esc(cur['currency'])} اتحوّل بسعر صرف العقد "
                    f"المسجل {esc(cost['conversion_reference'])} حسب GCC 43.1. "
                    f"(Table in contract currency {esc(contract['currency'])}: the cost "
                    f"position recorded in {esc(cur['currency'])} was converted at the "
                    f"recorded Contract exchange rate {esc(cost['conversion_reference'])} "
                    "under GCC 43.1.)</p>"
                )
            cost_html = f"""{conversion_note}
<table>
<tr><th>قيمة العقد المعدّلة Revised contract value</th><td class='num'>{fmt_exact(cost["revised_value"])}</td></tr>
<tr><th>المعتمد تراكميًا Certified gross cumulative</th><td class='num'>{fmt_exact(cost["certified_gross"])}</td></tr>
<tr><th>الباقي من قيمة العقد Remaining contract value</th><td class='num'>{fmt_exact(cost["remaining_value"])}</td></tr>
<tr><th>التكلفة الفعلية Actual cost to date</th><td class='num'>{fmt_exact(cost["actual_cost"])}</td></tr>
<tr><th>تكلفة الإتمام Cost to complete</th><td class='num'>{fmt_exact(cost["cost_to_complete"])}</td></tr>
<tr><th>التكلفة النهائية المتوقعة Forecast final cost</th><td class='num total'>{fmt_exact(cost["forecast_final_cost"])}</td></tr>
<tr><th>الهامش قصاد القيمة المعدّلة Margin vs revised value</th><td class='num total'>{fmt_exact(cost["margin"])}</td></tr>
<tr><th>الالتزامات Commitments (باطن/شراء/أخرى)</th><td class='num total'>{fmt_exact(cost["commitments_total"])}</td></tr>
<tr><th>مساحة الالتزامات قصاد الباقي Commitments headroom</th><td class='num total'>{fmt_exact(headroom)}</td></tr>
</table>{over}"""
        shown_cost = filter_rows(
            cost_rows,
            q,
            lambda r: (r["reference"], r["as_of_date"], r["currency"], r["status"], r["history"]),
        )
        cost_search = search_box(
            f"/contracts/{contract_id}/cash-flow-forecasts",
            q,
            len(shown_cost),
            len(cost_rows),
            cancelled=sum(1 for r in cost_rows if r["status"] == "cancelled"),
        )
        cost_blocks = []
        for r in shown_cost:
            action_name = "cancel" if r["status"] == "standing" else "restore"
            cost_blocks.append(f"""
<p>{esc(r["reference"])} | {esc(r["as_of_date"])} | {esc(r["currency"])} |
{esc(r["status"])} | فعلي Actual <span class='num'>{fmt(r["actual_cost"])}</span> |
إتمام To complete <span class='num'>{fmt(r["cost_to_complete"])}</span></p>
<form method='post' action='/cost-positions/{r["id"]}/{action_name}'>
{hidden_search(q)}
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_name}</button></form>
<p><small>{esc(r["history"])}</small></p>""")
        cost_section = f"""
<div class='card'><h2>موقف التكلفة — Cost position</h2>
<p>التكلفة الفعلية وتكلفة الإتمام والالتزامات أرقام بيكتبها المهندس
زي ما هي، من غير نسبة أو هامش مخترع. الالتزامات شغل متعاقد عليه
أصلًا داخل تكلفة الإتمام زي ما اتكتبت، فبتتقارن بالباقي من قيمة
العقد ومش بتتزود على تكلفة الإتمام مرة تانية. الباقي = القيمة
المعدّلة − المعتمد تراكميًا. النهائية المتوقعة = الفعلية + تكلفة الإتمام،
والهامش = القيمة المعدّلة − النهائية المتوقعة،
ومساحة الالتزامات = الباقي − الالتزامات.
(forecast final = actual + cost to complete; margin =
revised value - forecast final; headroom = remaining
value - commitments.) (Actual cost, cost to complete and
commitments are entered as known; commitments already sit inside
cost to complete as entered, are compared with the remaining
contract value, and are never added twice.)</p>
{cost_html}
{cost_search}
{"".join(cost_blocks)}
<h3 class='noprint'>موقف تكلفة جديد — New cost position</h3>
<form method='post' action='/contracts/{contract_id}/cost-positions'>
{hidden_search(q)}
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>بتاريخ As of date *</label><input name='as_of_date' placeholder='YYYY-MM-DD' required dir='ltr'></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>التكلفة الفعلية Actual cost *</label><input name='actual_cost' required inputmode='decimal' dir='ltr'></div>
<div><label>تكلفة الإتمام Cost to complete *</label><input name='cost_to_complete' required inputmode='decimal' dir='ltr'></div>
<div><label>التزامات باطن Subcontract commitments *</label><input name='commitments_subcontract' required inputmode='decimal' dir='ltr'></div>
<div><label>التزامات شراء Purchase commitments *</label><input name='commitments_purchase' required inputmode='decimal' dir='ltr'></div>
<div><label>التزامات أخرى Other commitments *</label><input name='commitments_other' required inputmode='decimal' dir='ltr'></div>
</div>
<button>سجل موقف التكلفة — Record cost position</button></form></div>"""
        nav = five_nav(
            contract_id,
            "cash-flow-forecasts",
            "تنقل شاشة تكلفة الإتمام — Cost to complete screen navigation",
            (
                f"/contracts/{contract_id}/cost-position.csv",
                "تصدير موقف التكلفة CSV — Export cost position CSV",
            ),
        )
        body = f"""
<h1>تكلفة الإتمام وتوقعات التدفق النقدي — Cost to complete &amp; cash flow forecasts</h1>
{nav}
<p>لما البرنامج الزمني يتحدّث، المقاول بيقدم لمدير المشروع توقع
تدفق نقدي محدّث (GCC 43.1)، بعملات العقد المختلفة محولة بأسعار
صرف العقد. سجّل كل نسخة بمرجعها وتاريخها وعملتها مكتوبة صراحة
وسطور شهورها؛ النسخة الواقفة الأحدث تاريخًا هي الحالية والقديمة
بتفضل ظاهرة متبدلة ومش بتتمسح، والإلغاء والاسترجاع بسبب مكتوب.
المصدر: World Bank SPD Small Works GCC 43.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Updated forecast when the Program is updated; latest standing
version is current, older ones superseded, never deleted.)</p>
{comparison}
{receipts_section}
{cost_section}
{"".join(blocks) or "<p>لسه مفيش توقعات مسجلة — no forecasts recorded yet.</p>"}
<div class='card noprint'><h2>توقع جديد — New forecast</h2>
<form method='post' action='/contracts/{contract_id}/cash-flow-forecasts'>
{hidden_search(q)}
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>تاريخ التوقع Forecast date *</label>
<input name='forecast_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required dir='ltr'></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
</div>
<label>سطور الشهور Month lines * (سطر لكل شهر: YYYY-MM = amount)</label>
<textarea name='lines' rows='6' required></textarea>
<button>سجل التوقع — Record forecast</button></form></div>"""
        return page(
            f"تكلفة الإتمام وتوقعات التدفق النقدي — Cost to complete & cash flow forecasts — {contract['name']}",
            body,
        )

    def create_cash_flow_forecast(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ("reference", "forecast_date", "currency", "lines")}
        try:
            self.store.create_cash_flow_forecast(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/cash-flow-forecasts{kept_search(form)}")
        self.store.audit(contract_id, "cash_flow_forecast", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/cash-flow-forecasts{kept_search(form)}")

    def cash_flow_forecast_action(self, forecast_id: int, form: Form, action: str) -> Response:
        row = self.store.get_cash_flow_forecast(forecast_id)
        if not row:
            return error_page(["cash flow forecast not found"], status=404)
        try:
            status = {"cancel": "cancelled", "restore": "standing"}.get(action)
            if status is None:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown cash flow forecast action {action}"], status=404)
            self.store.set_cash_flow_forecast_status(forecast_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/cash-flow-forecasts{kept_search(form)}")
        self.store.audit(row["contract_id"], f"cash_flow_forecast_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/cash-flow-forecasts{kept_search(form)}")

    def create_cost_position(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {
            k: _first(form, k)
            for k in (
                "reference",
                "as_of_date",
                "currency",
                "actual_cost",
                "cost_to_complete",
                "commitments_subcontract",
                "commitments_purchase",
                "commitments_other",
            )
        }
        try:
            self.store.create_cost_position(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/cash-flow-forecasts{kept_search(form)}")
        self.store.audit(contract_id, "cost_position", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/cash-flow-forecasts{kept_search(form)}")

    def cost_position_action(self, position_id: int, form: Form, action: str) -> Response:
        row = self.store.get_cost_position(position_id)
        if not row:
            return error_page(["cost position not found"], status=404)
        try:
            status = {"cancel": "cancelled", "restore": "standing"}.get(action)
            if status is None:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown cost position action {action}"], status=404)
            self.store.set_cost_position_status(position_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/cash-flow-forecasts{kept_search(form)}")
        self.store.audit(row["contract_id"], f"cost_position_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/cash-flow-forecasts{kept_search(form)}")

    def cash_receipts_csv(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        summary = self.store.cash_receipts_comparison(contract_id)
        current = summary["current"]
        if current is None:
            return error_page(
                [
                    "no current cash flow forecast recorded for this contract; "
                    "record a forecast first — nothing exported"
                ],
                f"/contracts/{contract_id}/cash-flow-forecasts",
                status=400,
            )
        if summary["forecast"] is None:
            return error_page(
                [
                    f"current forecast {current['reference']} is in {current['currency']}, "
                    f"contract currency is {contract['currency']}, and no standing "
                    "Contract exchange rate is recorded for the pair; record the "
                    "rate first — nothing exported, no rate invented"
                ],
                f"/contracts/{contract_id}/cash-flow-forecasts",
                status=400,
            )
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(
            [
                "month",
                "forecast",
                "actual_receipts",
                "variance",
                "cumulative_forecast",
                "cumulative_actual_receipts",
                "cumulative_variance",
                "currency",
                "forecast_reference",
            ]
        )
        for row in summary["rows"]:
            writer.writerow(
                [
                    row["month"],
                    "" if row["forecast"] is None else str(row["forecast"]),
                    str(row["receipts"]),
                    "" if row["variance"] is None else str(row["variance"]),
                    str(row["cumulative_forecast"]),
                    str(row["cumulative_receipts"]),
                    str(row["cumulative_variance"]),
                    _safe_csv_cell(contract["currency"]),
                    _safe_csv_cell(current["reference"]),
                ]
            )
        writer.writerow(
            [
                "TOTAL",
                str(summary["forecast_total"]),
                str(summary["receipts_total"]),
                str(summary["receipts_total"] - summary["forecast_total"]),
                "",
                "",
                "",
                _safe_csv_cell(contract["currency"]),
                _safe_csv_cell(current["reference"]),
            ]
        )
        return (200, "text/csv; charset=utf-8", out.getvalue().encode("utf-8"), {})

    def cost_position_csv(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        summary = self.store.cost_position_summary(contract_id)
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["field", "amount", "currency"])
        cur = summary["current"]
        position_currency = contract["currency"] if summary["converted"] or cur is None else cur["currency"]
        for field, currency in (
            ("revised_value", contract["currency"]),
            ("certified_gross", contract["currency"]),
            ("remaining_value", contract["currency"]),
            ("actual_cost", position_currency),
            ("cost_to_complete", position_currency),
            ("forecast_final_cost", position_currency),
            ("margin", contract["currency"]),
            ("commitments_subcontract", position_currency),
            ("commitments_purchase", position_currency),
            ("commitments_other", position_currency),
            ("commitments_total", position_currency),
            ("commitments_headroom", contract["currency"]),
        ):
            value = summary.get(field)
            writer.writerow([field, "" if value is None else str(value), currency])
        if cur:
            writer.writerow(["reference", _safe_csv_cell(cur["reference"]), _safe_csv_cell(cur["currency"])])
            writer.writerow(["as_of_date", cur["as_of_date"], ""])
        if summary["conversion_reference"]:
            writer.writerow(
                ["conversion", _safe_csv_cell(summary["conversion_reference"]), _safe_csv_cell(contract["currency"])]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            csv_attachment("cost-position", contract_id),
        )

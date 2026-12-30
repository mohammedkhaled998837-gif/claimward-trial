"""Advance balance recovery forecast screen: future gross, recovery."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_advance_forecast import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class AdvanceForecastMixin(PageHost):
    def advance_forecast_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        totals = self.store.advance_forecast_totals(contract_id)
        rows = self.store.list_advance_forecast(contract_id)
        lines = {line["reference"]: line for line in totals["lines"]}
        balance_note = (
            "من آخر مستخلص معتمد — from the latest certified claim"
            if totals["balance_recorded"]
            else "لسه مفيش مستخلص معتمد، فالرصيد هو الدفعة المسجلة في إعدادات العقد كلها — "
            "no certified claim yet, the balance is the whole advance recorded in the contract settings"
        )
        full_note = ""
        if totals["fully_recovered_at"]:
            full_note = (
                "<p class='warn'>الدفعة بتسترد بالكامل عند "
                f"{esc(totals['fully_recovered_at'])} — advance fully recovered at "
                f"{esc(totals['fully_recovered_at'])}; later future claims recover nothing.</p>"
            )
        blocks = []
        for r in rows:
            line = lines.get(r["reference"]) if r["status"] == "standing" else None
            computed = (
                f"الاسترداد المتوقع Expected recovery: {line['recovery']} | "
                f"الرصيد بعده Balance after: {line['balance_after']}<br>"
                if line
                else ""
            )
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/advance-forecast/{r["id"]}/correct'>
<input name='expected_date' value='{esc(r["expected_date"])}' required>
<input name='expected_gross' value='{esc(r["expected_gross"])}' required>
<input name='manual_recovery' value='{esc(r["manual_recovery"] or "")}'
 placeholder='استرداد يدوي — manual recovery (manual method only)'>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/advance-forecast/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/advance-forecast/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["label"])}</h2>
<p>نهاية الفترة المتوقعة Expected period end: {esc(r["expected_date"])} |
الإجمالي المتوقع Expected gross: {esc(r["expected_gross"])} {esc(contract["currency"])}
{f" (ملغي — {esc(r['status'])})" if r["status"] != "standing" else ""}<br>
{computed}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        body = f"""
<h1>توقع استرداد الدفعة المقدمة — Advance recovery forecast</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/advance-forecast.csv'>تصدير CSV — Export</a></p>
<p>الدفعة المقدمة في GCC 53 وطريقة استردادها زي ما العقد بيقول
ومسجلة في إعدادات العقد، لكن إجمالي كل مستخلص جاي المهندس بيكتبه
بنفسه من توقعه — البرنامج ما بيخترعش إجمالي، والخانة الفاضية
بتترفض باسمها. الاسترداد في كل مستخلص جاي بيتحسب بطريقة العقد
المسجلة ({esc(totals["method"])}) وبتقريب العقد، ومقفول عند الرصيد
الباقي فالدفعة ما بتستردش مرتين، والمستخلص اللي بيكمل الاسترداد
بيتمسّى. الرصيد الحالي من آخر مستخلص معتمد. لو طريقة العقد يدوية،
مبلغ الاسترداد اليدوي لكل مستخلص جاي مطلوب وبيترفض فاضي، وكتابته
مع طريقة تانية بتترفض بدل ما تتجاهل في صمت. تصحيح التاريخ/الإجمالي
والإلغاء والاسترجاع بسبب والتاريخ محفوظ.
(Balance now from the latest certified claim; each future gross is
written by the user; recovery follows the contract's recorded method
and rounding, capped at the outstanding balance.)</p>
<p>رصيد الدفعة الحالي Advance balance now: {totals["balance_now"]} {esc(contract["currency"])}
({balance_note})<br>
واقفة Standing: {totals["standing"]} |
ملغية Cancelled: {totals["cancelled"]} |
إجمالي جاي Future gross: {totals["future_gross"]} |
استرداد متوقع Future recovery: {totals["future_recovery"]} |
الباقي بعد التوقع Remaining: {totals["remaining"]}</p>
{full_note}
{"".join(blocks) or "<p>لسه مفيش مستخلصات جاية مسجلة.</p>"}
<div class='card'><h2>مستخلص جاي جديد — New expected claim</h2>
<form method='post' action='/contracts/{contract_id}/advance-forecast'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الوصف Label *</label>
<input name='label' placeholder='مستخلص فبراير المتوقع — expected February claim' required></div>
<div><label>نهاية الفترة المتوقعة Expected period end *</label>
<input name='expected_date' placeholder='YYYY-MM-DD' required></div>
<div><label>الإجمالي المتوقع Expected gross *</label><input name='expected_gross' required></div>
<div><label>استرداد يدوي Manual recovery (manual method only)</label>
<input name='manual_recovery'></div>
</div><button>سجل المستخلص الجاي — Record</button></form></div>"""
        return page("توقع استرداد الدفعة المقدمة", body)

    def create_advance_forecast(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_advance_forecast(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/advance-forecast")
        self.store.audit(contract_id, "advance_forecast", f"{fields['reference']} {fields['expected_date']}")
        return redirect(f"/contracts/{contract_id}/advance-forecast")

    def advance_forecast_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_advance_forecast(record_id)
        if not record:
            return error_page(["advance forecast future claim not found"], status=404)
        back = f"/contracts/{record['contract_id']}/advance-forecast"
        try:
            if action == "correct":
                self.store.correct_advance_forecast(
                    record_id,
                    {k: _first(form, k) for k in ("expected_date", "expected_gross", "manual_recovery", "reason")},
                )
            elif action == "cancel":
                self.store.set_advance_forecast_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_advance_forecast_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown advance forecast action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"advance_forecast_{action}", record["reference"])
        return redirect(back)

    def advance_forecast_csv(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        totals = self.store.advance_forecast_totals(contract_id)
        lines = {line["reference"]: line for line in totals["lines"]}
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "currency",
                _safe_csv_cell(contract["currency"]),
                "method",
                totals["method"],
                "balance_now",
                str(totals["balance_now"]),
                "future_gross",
                str(totals["future_gross"]),
                "future_recovery",
                str(totals["future_recovery"]),
                "remaining",
                str(totals["remaining"]),
                "fully_recovered_at",
                _safe_csv_cell(totals["fully_recovered_at"]),
            ]
        )
        writer.writerow(
            ["reference", "label", "expected_date", "expected_gross", "recovery", "balance_after", "status"]
        )
        for r in self.store.list_advance_forecast(contract_id):
            line = lines.get(r["reference"]) if r["status"] == "standing" else None
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    _safe_csv_cell(r["label"]),
                    r["expected_date"],
                    r["expected_gross"],
                    str(line["recovery"]) if line else "",
                    str(line["balance_after"]) if line else "",
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=advance-forecast-{contract_id}.csv"},
        )

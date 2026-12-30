"""Retention release forecast screen: held now, expected releases."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_retention_forecast import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class RetentionForecastMixin(PageHost):
    def retention_forecast_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = (query.get("as_of") or "").strip()
        try:
            totals = self.store.retention_forecast_totals(contract_id, as_of=as_of)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/retention-forecast")
        as_of = totals["as_of"]
        rows = self.store.list_retention_forecast(contract_id)
        held_note = (
            "من آخر مستخلص معتمد — from the latest certified claim"
            if totals["held_recorded"]
            else "لسه مفيش مستخلص معتمد، فالمحتجز المسجل صفر — no certified claim yet, held recorded as zero"
        )
        overdue_note = ""
        if as_of:
            overdue_note = (
                f"متأخر عن {esc(as_of)} Overdue: {totals['overdue_count']} "
                f"بمبلغ {totals['overdue_amount']}"
                + (f" ({esc(', '.join(totals['overdue_refs']))})" if totals["overdue_refs"] else "")
                + f" | جاي Upcoming: {totals['upcoming_amount']}<br>"
            )
        else:
            overdue_note = (
                "اكتب تاريخ عرض عشان المتأخر يتحكم عليه — write an as-of date "
                "to judge overdue; nothing is judged without it.<br>"
            )
        over_note = ""
        if totals["over_planned"]:
            over_note = (
                "<p class='warn'>المخطط أكبر من المحتجز الحالي بزيادة "
                f"{totals['over_planned']} — planned above held now, named "
                "over-planned (it may cover retention not yet withheld).</p>"
            )
        months = "".join(
            f"<tr><td>{esc(month)}</td><td class='num'>{amount}</td></tr>"
            for month, amount in sorted(totals["by_month"].items())
        )
        blocks = []
        for r in rows:
            overdue = bool(as_of and r["status"] == "standing" and r["expected_date"] < as_of)
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/retention-forecast/{r["id"]}/correct'>
<input name='expected_date' value='{esc(r["expected_date"])}' required>
<input name='amount' value='{esc(r["amount"])}' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/retention-forecast/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/retention-forecast/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["label"])}</h2>
<p>المتوقع Expected: {esc(r["expected_date"])} |
المبلغ Amount: {esc(r["amount"])} {esc(contract["currency"])}
{"| <strong>متأخر — overdue</strong>" if overdue else ""}
{f" (ملغي — {esc(r['status'])})" if r["status"] != "standing" else ""}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        csv_link = (
            f"<a href='/contracts/{contract_id}/retention-forecast.csv?as_of={esc(as_of)}'>تصدير CSV — Export</a>"
            if as_of
            else "تصدير CSV بعد كتابة تاريخ العرض — CSV export once an as-of date is written"
        )
        body = f"""
<h1>توقع صرف المحتجز — Retention release forecast</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> | {csv_link}</p>
<p>المحتجز بيتصرف على نصين في GCC 50: نص عند الإتمام ونص بعد فترة
الضمان (GCC 50.2)، لكن تاريخ ومبلغ كل دفعة متوقعة المهندس بيكتبهم
بنفسه من توقعه — البرنامج ما بيخترعش تاريخ ولا مبلغ، والخانة
الفاضية بتترفض باسمها. المحتجز الحالي من آخر مستخلص معتمد،
والمخطط مجموع الدفعات الواقفة، والباقي غير المخطط هو الفرق،
والمخطط فوق المحتجز بيتمسّى بزيادته. المتأخر بيتحكم عليه بس
بتاريخ عرض تكتبه. تصحيح التاريخ/المبلغ والإلغاء والاسترجاع بسبب
والتاريخ محفوظ.
(Held now from the latest certified claim; each expected release
date and amount is written by the user; overdue is judged only
against an as-of date the user writes.)</p>
<form method='get' action='/contracts/{contract_id}/retention-forecast'>
<label>تاريخ العرض — As of date</label>
<input name='as_of' value='{esc(as_of)}' placeholder='YYYY-MM-DD'>
<button>عرض — Show</button></form>
<p>المحتجز الحالي Held now: {totals["held"]} {esc(contract["currency"])}
({held_note})<br>
واقفة Standing: {totals["standing"]} |
ملغية Cancelled: {totals["cancelled"]} |
المخطط Planned: {totals["planned"]} |
غير المخطط Unplanned: {totals["unplanned"]}<br>
{overdue_note}</p>
{over_note}
{"<table><tr><th>شهر التوقع Expected month</th><th>المبلغ Amount</th></tr>" + months + "</table>" if months else ""}
{"".join(blocks) or "<p>لسه مفيش دفعات متوقعة مسجلة.</p>"}
<div class='card'><h2>دفعة متوقعة جديدة — New expected release</h2>
<form method='post' action='/contracts/{contract_id}/retention-forecast'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الوصف Label *</label>
<input name='label' placeholder='النص الأول عند الإتمام — first half at completion' required></div>
<div><label>التاريخ المتوقع Expected date *</label>
<input name='expected_date' placeholder='YYYY-MM-DD' required></div>
<div><label>المبلغ Amount *</label><input name='amount' required></div>
</div><button>سجل الدفعة — Record</button></form></div>"""
        return page("توقع صرف المحتجز", body)

    def create_retention_forecast(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_retention_forecast(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/retention-forecast")
        self.store.audit(contract_id, "retention_forecast", f"{fields['reference']} {fields['expected_date']}")
        return redirect(f"/contracts/{contract_id}/retention-forecast")

    def retention_forecast_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_retention_forecast(record_id)
        if not record:
            return error_page(["retention forecast tranche not found"], status=404)
        back = f"/contracts/{record['contract_id']}/retention-forecast"
        try:
            if action == "correct":
                self.store.correct_retention_forecast(
                    record_id,
                    {k: _first(form, k) for k in ("expected_date", "amount", "reason")},
                )
            elif action == "cancel":
                self.store.set_retention_forecast_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_retention_forecast_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown retention forecast action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"retention_forecast_{action}", record["reference"])
        return redirect(back)

    def retention_forecast_csv(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = (query.get("as_of") or "").strip()
        if not as_of:
            return error_page(
                ["as_of date is required — write the date overdue is judged against"],
                f"/contracts/{contract_id}/retention-forecast",
            )
        try:
            totals = self.store.retention_forecast_totals(contract_id, as_of=as_of)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/retention-forecast")
        as_of = totals["as_of"]
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "as_of",
                as_of,
                "currency",
                _safe_csv_cell(contract["currency"]),
                "held_now",
                str(totals["held"]),
                "planned",
                str(totals["planned"]),
                "unplanned",
                str(totals["unplanned"]),
                "over_planned",
                str(totals["over_planned"]),
            ]
        )
        writer.writerow(["reference", "label", "expected_date", "amount", "overdue", "status"])
        for r in self.store.list_retention_forecast(contract_id):
            overdue = r["status"] == "standing" and r["expected_date"] < as_of
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    _safe_csv_cell(r["label"]),
                    r["expected_date"],
                    r["amount"],
                    "yes" if overdue else "no",
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=retention-forecast-{contract_id}.csv"},
        )

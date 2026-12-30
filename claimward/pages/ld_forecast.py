"""Delay damages exposure forecast screen."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_ld_forecast import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _money_text(value: Any) -> str:
    return "not recorded — مش مسجل" if value is None else str(value)


class LdForecastMixin(PageHost):
    def ld_forecast_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_ld_forecast(contract_id)
        totals = self.store.ld_forecast_totals(contract_id)
        blocks = []
        for r in rows:
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/ld-forecast/{r["id"]}/correct'>
<input name='forecast_date' placeholder='تاريخ إتمام متوقع مصحح YYYY-MM-DD' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/ld-forecast/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/ld-forecast/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            if r["delay_days"] is None:
                standing = (
                    "التعرّض مش مسجل — مفيش تاريخ إتمام تعاقدي مسجل Exposure not recorded: no completion date recorded"
                )
            elif r["early_days"]:
                standing = f"بدري {r['early_days']} يوم — Early by {r['early_days']} days, no delay damages"
            else:
                standing = (
                    f"تأخير {r['delay_days']} يوم × {r['rate_per_day']} = {r['raw_exposure']}، "
                    f"التعرّض Exposure: <strong>{r['exposure']}</strong>"
                    + (" (وصل السقف — cap reached)" if r["cap_reached"] else "")
                    + f"، باقي من السقف Cap headroom: {_money_text(r['cap_headroom'])}"
                )
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>{f"(ملغي — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
الإتمام المتوقع Forecast completion: {esc(r["forecast_date"])} |
أساس التوقع Basis: {esc(r["basis"] or "مش مسجل — not recorded")}<br>
{standing}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        worst = "—"
        if totals["worst_exposure"] is not None:
            worst = f"{esc(totals['worst_reference'])}: {totals['worst_exposure']}"
        body = f"""
<h1>تعرّض غرامات التأخير المتوقع — Delay damages exposure forecast</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/ld-forecast.csv'>تصدير CSV — Export</a></p>
<p>المهندس بيسجل سيناريوهات إتمام متوقع — مرجع وتاريخ إتمام متوقع
بيكتبه بنفسه وأساس التوقع — والبرنامج بيحسب التعرّض لغرامات
التأخير قبل ما تتخصم: أيام التأخير بعد تاريخ الإتمام المعدّل
(من سجل المدّ، وإلا تاريخ الإتمام التعاقدي) في معدل الغرامة
اليومي المسجل في إعدادات العقد، وبحد أقصى سقف الغرامة المسجل
فيها (GCC 51 زي ما العقد بيقول). البرنامج ما بيخترعش توقع ولا
معدل ولا سقف، والخانة الفاضية بتترفض باسمها، والتوقع البدري
بيتمسّى بدري وتعرّضه صفر، ولو مفيش تاريخ إتمام مسجل التعرّض
بيتمسّى مش مسجل ومش بيتحسب صفر. تصحيح وإلغاء واسترجاع بسبب
والتاريخ محفوظ.
(The engineer records forecast completion scenarios; exposure is
delay days past the revised completion date at the contract's
recorded delay-damages rate, capped at the recorded cap.)</p>
<p>الإتمام المعدّل Revised completion: {esc(totals["revised_completion_date"] or "مش مسجل — not recorded")} |
المعدل اليومي Rate per day: {totals["rate_per_day"]} |
السقف Cap: {_money_text(totals["cap"])}<br>
سيناريوهات واقفة Standing: {totals["standing"]} |
ملغية Cancelled: {totals["cancelled"]} |
أسوأ تعرّض Worst exposure: {worst}</p>
{"".join(blocks) or "<p>لسه مفيش سيناريوهات إتمام متوقع مسجلة.</p>"}
<div class='card'><h2>سيناريو جديد — New scenario</h2>
<form method='post' action='/contracts/{contract_id}/ld-forecast'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الإتمام المتوقع Forecast completion *</label>
<input name='forecast_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>أساس التوقع Basis</label><input name='basis'></div>
</div><button>سجل السيناريو — Record</button></form></div>"""
        return page("تعرّض غرامات التأخير", body)

    def create_ld_forecast(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_ld_forecast(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/ld-forecast")
        self.store.audit(contract_id, "ld_forecast", fields["reference"])
        return redirect(f"/contracts/{contract_id}/ld-forecast")

    def ld_forecast_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_ld_forecast(record_id)
        if not record:
            return error_page(["delay damages forecast not found"], status=404)
        back = f"/contracts/{record['contract_id']}/ld-forecast"
        try:
            if action == "correct":
                self.store.correct_ld_forecast(
                    record_id,
                    {k: _first(form, k) for k in ("forecast_date", "reason")},
                )
            elif action == "cancel":
                self.store.set_ld_forecast_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_ld_forecast_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown delay damages forecast action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"ld_forecast_{action}", record["reference"])
        return redirect(back)

    def ld_forecast_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "forecast_date",
                "basis",
                "revised_completion_date",
                "delay_days",
                "early_days",
                "rate_per_day",
                "raw_exposure",
                "exposure",
                "cap",
                "cap_headroom",
                "cap_reached",
                "status",
            ]
        )
        for r in self.store.list_ld_forecast(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    r["forecast_date"],
                    _safe_csv_cell(r["basis"]),
                    r["revised_completion_date"],
                    "" if r["delay_days"] is None else r["delay_days"],
                    "" if r["early_days"] is None else r["early_days"],
                    str(r["rate_per_day"]),
                    "" if r["raw_exposure"] is None else str(r["raw_exposure"]),
                    "" if r["exposure"] is None else str(r["exposure"]),
                    "" if r["cap"] is None else str(r["cap"]),
                    "" if r["cap_headroom"] is None else str(r["cap_headroom"]),
                    "yes" if r["cap_reached"] else "no",
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=ld-forecast-{contract_id}.csv"},
        )

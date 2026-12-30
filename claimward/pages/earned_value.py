"""Earned value screen: monthly PV/EV/AC and the indices."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_earned_value import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _index_text(value: Any) -> str:
    return "undefined" if value is None else str(value)


class EarnedValueMixin(PageHost):
    def earned_value_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_earned_value(contract_id)
        totals = self.store.earned_value_totals(contract_id)
        blocks = []
        for r in rows:
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/earned-value/{r["id"]}/correct'>
<input name='pv' placeholder='PV مصحح' required>
<input name='ev' placeholder='EV مصحح' required>
<input name='ac' placeholder='AC مصحح' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/earned-value/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/earned-value/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["month"])}</h2>
<p>{f"(ملغي — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
المخطط PV: {esc(r["pv"])} |
المكتسب EV: {esc(r["ev"])} |
التكلفة الفعلية AC: {esc(r["ac"])}<br>
فرق التكلفة CV = EV − AC: {r["cv"]:+} |
فرق الجدول SV = EV − PV: {r["sv"]:+}<br>
مؤشر التكلفة CPI = EV/AC: <strong>{_index_text(r["cpi"])}</strong> |
مؤشر الجدول SPI = EV/PV: <strong>{_index_text(r["spi"])}</strong></p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        latest = "—"
        if totals["latest_month"]:
            latest = (
                f"{esc(totals['latest_month'])}: CV {totals['latest_cv']:+}، "
                f"SV {totals['latest_sv']:+}، CPI {_index_text(totals['latest_cpi'])}، "
                f"SPI {_index_text(totals['latest_spi'])}"
            )
        body = f"""
<h1>القيمة المكتسبة — Earned value</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/earned-value.csv'>تصدير CSV — Export</a></p>
<p>القيمة المكتسبة (Earned Value Management) مفهوم من PMI: المهندس
بيكتب لكل شهر القيم التراكمية بنفسه — المخطط PV من البرنامج،
والمكتسب EV من الشغل المنفذ مقيمًا بأسعار المقايسة، والتكلفة
الفعلية AC من سجلات التكلفة. البرنامج ما بيخترعش قيمة ولا ميزانية،
والخانة الفاضية بتترفض باسمها. فرق التكلفة CV = EV − AC وفرق
الجدول SV = EV − PV، ومؤشر التكلفة CPI = EV/AC ومؤشر الجدول
SPI = EV/PV؛ والمقام صفر يخلي المؤشر undefined مسمّى، عمره ما صفر.
تصحيح وإلغاء واسترجاع بسبب والتاريخ محفوظ.
(The engineer writes cumulative PV, EV and AC per month; CV is
EV minus AC, SV is EV minus PV, CPI is EV over AC and SPI is EV
over PV, with a zero denominator named undefined.)</p>
<p>شهور واقفة Standing months: {totals["standing"]} |
ملغية Cancelled: {totals["cancelled"]} |
أحدث شهر Latest: {latest}</p>
{"".join(blocks) or "<p>لسه مفيش شهور قيمة مكتسبة مسجلة.</p>"}
<div class='card'><h2>شهر جديد — New month</h2>
<form method='post' action='/contracts/{contract_id}/earned-value'>
<div class='grid'>
<div><label>الشهر Month *</label>
<input name='month' placeholder='YYYY-MM' required></div>
<div><label>المخطط التراكمي PV *</label><input name='pv' required></div>
<div><label>المكتسب التراكمي EV *</label><input name='ev' required></div>
<div><label>التكلفة الفعلية التراكمية AC *</label><input name='ac' required></div>
</div><button>سجل الشهر — Record</button></form></div>"""
        return page("القيمة المكتسبة", body)

    def create_earned_value(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_earned_value(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/earned-value")
        self.store.audit(contract_id, "earned_value", fields["month"])
        return redirect(f"/contracts/{contract_id}/earned-value")

    def earned_value_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_earned_value(record_id)
        if not record:
            return error_page(["earned value record not found"], status=404)
        back = f"/contracts/{record['contract_id']}/earned-value"
        try:
            if action == "correct":
                self.store.correct_earned_value(
                    record_id,
                    {k: _first(form, k) for k in ("pv", "ev", "ac", "reason")},
                )
            elif action == "cancel":
                self.store.set_earned_value_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_earned_value_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown earned value action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"earned_value_{action}", record["month"])
        return redirect(back)

    def earned_value_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["month", "pv", "ev", "ac", "cv", "sv", "cpi", "spi", "status"])
        for r in self.store.list_earned_value(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["month"]),
                    r["pv"],
                    r["ev"],
                    r["ac"],
                    str(r["cv"]),
                    str(r["sv"]),
                    _index_text(r["cpi"]),
                    _index_text(r["spi"]),
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=earned-value-{contract_id}.csv"},
        )

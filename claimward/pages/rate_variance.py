"""BOQ tender rate vs actual unit cost variance screen."""

from __future__ import annotations

import csv
import io
from typing import Any

from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect


def _money(value: Any) -> str:
    return "—" if value is None else f"{value:+,.2f}"


class RateVarianceMixin(PageHost):
    def rate_variance_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.rate_variance(contract_id)
        totals = self.store.rate_variance_totals(contract_id)
        currency = esc(contract.get("currency") or "")
        losing = ""
        if totals["losing"]:
            losing = (
                "<p class='warn'>بنود خسرانة — التكلفة الفعلية فوق سعر "
                "المقايسة — losing items: " + esc(", ".join(totals["losing"])) + "</p>"
            )
        blocks = []
        for r in rows:
            if r["actual_unit_cost"] is None:
                actual = "لسه ما اتسجلتش — not recorded"
                variance = "—"
                forms = (
                    f"""
<form method='post' action='/rate-variance/{r["record_id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع التكلفة الملغية بسبب — Restore cancelled</button></form>"""
                    if r["record_id"]
                    else ""
                )
            else:
                actual = f"{r['actual_unit_cost']:,.2f} (حتى as of {esc(r['as_of'])})"
                variance = f"{r['variance_per_unit']:+,.2f}" + (
                    f" ({r['margin_percent']:+}%)" if r["margin_percent"] is not None else ""
                )
                forms = f"""
<form method='post' action='/rate-variance/{r["record_id"]}/correct'>
<input name='actual_unit_cost' placeholder='تكلفة فعلية مصححة — corrected actual' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/rate-variance/{r["record_id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            measured = (
                "لسه مفيش حصر — no claim line yet"
                if r["measured_qty"] is None
                else f"{r['measured_qty']} {esc(r['unit'])}"
            )
            blocks.append(f"""
<div class='card'><h2>{esc(r["code"])} — {esc(r["description"])}</h2>
<p>سعر المقايسة Tender rate: {r["tender_rate"]:,.2f} {currency} / {esc(r["unit"])}<br>
التكلفة الفعلية Actual unit cost: {actual}<br>
الفرق لكل وحدة Variance per unit: {variance}<br>
الكمية المحصورة Measured qty (latest claim): {measured}<br>
قيمة المقايسة للمحصور Tender value measured: {_money(r["tender_value_measured"])} |
التكلفة الفعلية للمحصور Actual cost measured: {_money(r["actual_cost_measured"])} |
الهامش على المحصور Margin measured: {_money(r["margin_measured"])}</p>
{forms}
{f"<p><small>{esc(r['history'])}</small></p>" if r["history"] else ""}</div>""")
        body = f"""
<h1>فرق سعر المقايسة عن التكلفة الفعلية — Rate variance</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/rate-variance.csv'>تصدير CSV — Export</a></p>
<p>المهندس بيسجل التكلفة الفعلية لكل وحدة من بند المقايسة من
سجلات التكلفة بتاعته، بتاريخها — البرنامج ما بيخترعش تكلفة،
والخانة الفاضية بتترفض باسمها، والبند اللي لسه مالوش تكلفة
مسجلة بيتمسّى not recorded ومش بيتحسب صفر. الفرق لكل وحدة =
سعر المقايسة ناقص التكلفة الفعلية، ونسبة الهامش من سعر
المقايسة، والكمية المحصورة هي آخر كمية تراكمية في المستخلصات،
والهامش على المحصور = الفرق × الكمية المحصورة. البند اللي
تكلفته فوق سعره بيتمسّى خسران باسمه.
(Tender rate against the actual unit cost the engineer writes from
his cost records; variance and margin percent per unit, measured
quantity from the latest claim, margin on measured work, losing
items named, unrecorded items never zero.)</p>
<p>مسجلة Recorded: {totals["recorded"]} |
لسه ما اتسجلتش Not recorded: {totals["not_recorded"]}<br>
قيمة المقايسة للمحصور Tender value measured: {_money(totals["tender_value_measured"])} {currency} |
التكلفة الفعلية للمحصور Actual cost measured: {_money(totals["actual_cost_measured"])} |
الهامش على المحصور Margin measured: {_money(totals["margin_measured"])}</p>
{losing}
{"".join(blocks) or "<p>لسه مفيش بنود مقايسة.</p>"}
<div class='card'><h2>تكلفة فعلية جديدة — New actual unit cost</h2>
<form method='post' action='/contracts/{contract_id}/rate-variance'>
<div class='grid'>
<div><label>بند المقايسة BOQ item *</label><input name='boq_code' required></div>
<div><label>التكلفة الفعلية للوحدة Actual unit cost *</label>
<input name='actual_unit_cost' required></div>
<div><label>حتى تاريخ As of *</label>
<input name='as_of' placeholder='YYYY-MM-DD' required></div>
<div><label>ملحوظة Note</label>
<input name='note' placeholder='من سجلات التكلفة — cost records'></div>
</div><button>سجل التكلفة — Record actual cost</button></form></div>"""
        return page("فرق سعر المقايسة", body)

    def create_rate_variance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ("boq_code", "actual_unit_cost", "as_of", "note")}
        try:
            self.store.create_rate_variance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/rate-variance")
        self.store.audit(contract_id, "rate_variance", f"{fields['boq_code']} {fields['actual_unit_cost']}")
        return redirect(f"/contracts/{contract_id}/rate-variance")

    def rate_variance_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_rate_variance_record(record_id)
        if not record:
            return error_page(["rate variance record not found"], status=404)
        back = f"/contracts/{record['contract_id']}/rate-variance"
        try:
            if action == "correct":
                self.store.correct_rate_variance(
                    record_id,
                    {k: _first(form, k) for k in ("actual_unit_cost", "reason")},
                )
            elif action == "cancel":
                self.store.set_rate_variance_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_rate_variance_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown rate variance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"rate_variance_{action}", record["boq_code"])
        return redirect(back)

    def rate_variance_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "boq_item",
                "description",
                "unit",
                "boq_qty",
                "tender_rate",
                "actual_unit_cost",
                "as_of",
                "variance_per_unit",
                "margin_percent",
                "measured_qty",
                "tender_value_measured",
                "actual_cost_measured",
                "margin_measured",
                "note",
            ]
        )
        for r in self.store.rate_variance(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["code"]),
                    _safe_csv_cell(r["description"]),
                    _safe_csv_cell(r["unit"]),
                    str(r["boq_qty"]),
                    str(r["tender_rate"]),
                    "" if r["actual_unit_cost"] is None else str(r["actual_unit_cost"]),
                    r["as_of"],
                    "" if r["variance_per_unit"] is None else str(r["variance_per_unit"]),
                    "" if r["margin_percent"] is None else str(r["margin_percent"]),
                    "" if r["measured_qty"] is None else str(r["measured_qty"]),
                    "" if r["tender_value_measured"] is None else str(r["tender_value_measured"]),
                    "" if r["actual_cost_measured"] is None else str(r["actual_cost_measured"]),
                    "" if r["margin_measured"] is None else str(r["margin_measured"]),
                    _safe_csv_cell(r["note"]),
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=rate-variance-{contract_id}.csv"},
        )

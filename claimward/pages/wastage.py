"""Material wastage reconciliation screen."""

from __future__ import annotations

from typing import Any

from ..store_wastage import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import csv_open

_VERDICT_AR = {
    "over": "فوق الهالك المسموح — over allowance",
    "within": "داخل الهالك المسموح — within allowance",
}

_FIELDS = ENTRY_FIELDS


class WastageMixin(PageHost):
    def wastage_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_wastage(contract_id)
        totals = self.store.wastage_totals(contract_id)
        by_item = "، ".join(
            f"{esc(code)}: {v['standing']} (فوق المسموح {v['over']})" for code, v in sorted(totals["by_item"].items())
        )
        over = ""
        if totals["over_refs"]:
            over = (
                "<p class='warn'>فوق الهالك المسموح — over allowance: " + esc(", ".join(totals["over_refs"])) + "</p>"
            )
        blocks = []
        for r in rows:
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/wastage/{r["id"]}/correct'>
<input name='actual_qty' placeholder='فعلي مصحح — corrected actual' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/wastage/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/wastage/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["material"])}</h2>
<p>الحكم Verdict: <strong>{_VERDICT_AR[r["verdict"]]}</strong>
{f" (ملغي — {esc(r['status'])})" if r["status"] != "standing" else ""}<br>
بند المقايسة BOQ item: {esc(r["boq_code"])} |
الفترة Period: {esc(r["period_from"])} ← {esc(r["period_to"])}<br>
النظري Theoretical: {esc(r["theoretical_qty"])} {esc(r["unit"])} |
الفعلي Actual: {esc(r["actual_qty"])} {esc(r["unit"])} |
الفرق Variance: {r["variance_qty"]:+} ({r["variance_pct"]:+}%)<br>
الهالك المسموح Allowance: {esc(r["allowance_pct"])}% |
المسموح Allowed: {r["allowed_qty"]} {esc(r["unit"])} |
الزيادة Excess: {r["excess_qty"]} {esc(r["unit"])} |
قيمة الزيادة Excess value: {r["excess_value"]} (سعر الوحدة unit price {esc(r["unit_price"])})</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        body = f"""
<h1>تسوية هالك المواد — Material wastage reconciliation</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/wastage.csv'>تصدير CSV — Export</a></p>
<p>المهندس بيقارن استهلاك المادة النظري (من الشغل المقاس ومعدل
الاستهلاك أو الخلطة) بالفعلي اللي اتصرف أو اتركّب، لكل بند مقايسة
وفترة. نسبة الهالك المسموح وسعر الوحدة بيكتبهم بنفسه من التقدير —
البرنامج ما بيخترعش نسبة ولا سعر، والخانة الفاضية بتترفض باسمها.
المسموح = النظري × (1 + النسبة)، والفعلي فوق المسموح زيادة هالك
بتتمسّى وتتقيم بسعر الوحدة المكتوب؛ والفعلي عند المسموح أو تحته
داخل الهالك. تصحيح الفعلي والإلغاء والاسترجاع بسبب والتاريخ محفوظ.
(Theoretical vs actual material usage per BOQ item and period; the
allowance percent and unit price are written by the user, allowed is
theoretical times one plus the allowance, and actual beyond that is
excess wastage valued at the written price.)</p>
<p>واقفة Standing: {totals["standing"]} |
فوق المسموح Over allowance: {totals["over"]} |
داخل المسموح Within: {totals["within"]} |
ملغية Cancelled: {totals["cancelled"]} |
قيمة الزيادة Excess value: {totals["excess_value"]}<br>
حسب البند By BOQ item: {by_item or "—"}</p>
{over}
{"".join(blocks) or "<p>لسه مفيش تسويات هالك مسجلة.</p>"}
<div class='card'><h2>تسوية جديدة — New wastage record</h2>
<form method='post' action='/contracts/{contract_id}/wastage'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المادة Material *</label>
<input name='material' placeholder='أسمنت — cement' required></div>
<div><label>بند المقايسة BOQ item *</label><input name='boq_code' required></div>
<div><label>الوحدة Unit *</label><input name='unit' placeholder='kg' required></div>
<div><label>من Period from *</label>
<input name='period_from' placeholder='YYYY-MM-DD' required></div>
<div><label>إلى Period to *</label>
<input name='period_to' placeholder='YYYY-MM-DD' required></div>
<div><label>النظري Theoretical qty *</label><input name='theoretical_qty' required></div>
<div><label>الفعلي Actual qty *</label><input name='actual_qty' required></div>
<div><label>الهالك المسموح % Allowance percent *</label>
<input name='allowance_pct' required></div>
<div><label>سعر الوحدة Unit price *</label><input name='unit_price' required></div>
</div><button>سجل التسوية — Record</button></form></div>"""
        return page("تسوية هالك المواد", body)

    def create_wastage(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_wastage(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/wastage")
        self.store.audit(contract_id, "wastage", f"{fields['reference']} {fields['boq_code']}")
        return redirect(f"/contracts/{contract_id}/wastage")

    def wastage_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_wastage(record_id)
        if not record:
            return error_page(["wastage record not found"], status=404)
        back = f"/contracts/{record['contract_id']}/wastage"
        try:
            if action == "correct":
                self.store.correct_wastage(
                    record_id,
                    {k: _first(form, k) for k in ("actual_qty", "reason")},
                )
            elif action == "cancel":
                self.store.set_wastage_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_wastage_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown wastage action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"wastage_{action}", record["reference"])
        return redirect(back)

    def wastage_csv(self, contract_id: int) -> Response:
        out, writer, error = csv_open(self.store, contract_id)
        if error is not None:
            return error
        writer.writerow(
            [
                "reference",
                "material",
                "boq_item",
                "unit",
                "period_from",
                "period_to",
                "theoretical_qty",
                "actual_qty",
                "variance_qty",
                "variance_pct",
                "allowance_pct",
                "allowed_qty",
                "excess_qty",
                "unit_price",
                "excess_value",
                "verdict",
                "status",
            ]
        )
        for r in self.store.list_wastage(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    _safe_csv_cell(r["material"]),
                    _safe_csv_cell(r["boq_code"]),
                    _safe_csv_cell(r["unit"]),
                    r["period_from"],
                    r["period_to"],
                    r["theoretical_qty"],
                    r["actual_qty"],
                    str(r["variance_qty"]),
                    str(r["variance_pct"]),
                    r["allowance_pct"],
                    str(r["allowed_qty"]),
                    str(r["excess_qty"]),
                    r["unit_price"],
                    str(r["excess_value"]),
                    r["verdict"],
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=wastage-{contract_id}.csv"},
        )

"""Cost codes screen: budget vs actual vs open commitments."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_cost_codes import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class CostCodesMixin(PageHost):
    def cost_codes_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_cost_codes(contract_id)
        totals = self.store.cost_code_totals(contract_id)
        blocks = []
        for r in rows:
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/cost-codes/{r["id"]}/correct'>
<input name='budget' placeholder='ميزانية مصححة Budget' required>
<input name='actual' placeholder='فعلي مصحح Actual' required>
<input name='committed' placeholder='التزامات مفتوحة مصححة Committed' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/cost-codes/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/cost-codes/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            percent = (
                "مش معرفة — undefined (budget 0)" if r["percent_of_budget"] is None else f"{r['percent_of_budget']}%"
            )
            standing = (
                f"الميزانية Budget: {r['budget']} | الفعلي Actual: {r['actual']} | "
                f"التزامات مفتوحة Open committed: {r['committed']}<br>"
                f"المتوقع Forecast (actual + committed): <strong>{r['forecast']}</strong> | "
                f"الفرق Variance (budget − forecast): {r['variance']} | "
                f"من الميزانية Of budget: {percent}"
                + ("<br><strong>فوق الميزانية — Over budget</strong>" if r["over_budget"] else "")
            )
            blocks.append(f"""
<div class='card'><h2>{esc(r["code"])} — {esc(r["description"])}</h2>
<p>{f"(ملغي — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
{standing}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        over = ", ".join(esc(c) for c in totals["over_budget_codes"]) or "—"
        body = f"""
<h1>أكواد التكلفة — Cost codes: budget vs actual vs committed</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/cost-codes.csv'>تصدير CSV — Export</a></p>
<p>المهندس بيسجل كل كود تكلفة من سجلات تكلفة المقاول: الكود
ووصفه والميزانية والتكلفة الفعلية لحد دلوقتي والالتزامات
المفتوحة (متعاقد عليها ولسه ما بقتش فعلية). التكلفة النهائية
المتوقعة = الفعلي + الالتزامات المفتوحة، فالالتزام بيتحسب مرة
واحدة: لما يبقى فعلي بيتنقل من الالتزامات للفعلي والمتوقع
مابيتحركش. الفرق = الميزانية − المتوقع، والكود اللي متوقعه
عدّى ميزانيته بيتمسّى فوق الميزانية. البرنامج ما بيخترعش
ميزانية ولا فعلي ولا التزام: الخانة الفاضية بتترفض باسمها
ومفيش حاجة بتتسجل، والصفر الصريح معناه مفيش. مفيش مصدر منشور
لتقسيم أكواد تكلفة مقاول بعينه ولا مبالغها؛ دي من سجلات
المقاول. تصحيح وإلغاء واسترجاع بسبب والتاريخ محفوظ، ونفس الكود
مرتين واقف بيترفض.
(The engineer records each cost code's budget, actual cost and open
commitments from the contractor's cost records; forecast = actual +
open committed, variance = budget − forecast, over-budget codes
named; CSV export.)</p>
<p>العملة Currency: {esc(contract.get("currency") or "مش مسجلة — not recorded")}<br>
أكواد واقفة Standing: {totals["standing"]} |
ملغية Cancelled: {totals["cancelled"]}<br>
الميزانية Budget: {totals["budget"]} |
الفعلي Actual: {totals["actual"]} |
التزامات مفتوحة Committed: {totals["committed"]}<br>
المتوقع Forecast: {totals["forecast"]} |
الفرق Variance: {totals["variance"]} |
فوق الميزانية Over budget: {over}</p>
{"".join(blocks) or "<p>لسه مفيش أكواد تكلفة مسجلة.</p>"}
<div class='card'><h2>كود جديد — New cost code</h2>
<form method='post' action='/contracts/{contract_id}/cost-codes'>
<div class='grid'>
<div><label>الكود Code *</label><input name='code' required></div>
<div><label>الوصف Description *</label><input name='description' required></div>
<div><label>الميزانية Budget *</label><input name='budget' required></div>
<div><label>الفعلي Actual *</label><input name='actual' required></div>
<div><label>التزامات مفتوحة Open committed *</label><input name='committed' required></div>
</div><button>سجل الكود — Record</button></form></div>"""
        return page("أكواد التكلفة", body)

    def create_cost_code(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_cost_code(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/cost-codes")
        self.store.audit(contract_id, "cost_code", fields["code"])
        return redirect(f"/contracts/{contract_id}/cost-codes")

    def cost_code_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_cost_code(record_id)
        if not record:
            return error_page(["cost code not found"], status=404)
        back = f"/contracts/{record['contract_id']}/cost-codes"
        try:
            if action == "correct":
                self.store.correct_cost_code(
                    record_id,
                    {k: _first(form, k) for k in ("budget", "actual", "committed", "reason")},
                )
            elif action == "cancel":
                self.store.set_cost_code_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_cost_code_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown cost code action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"cost_code_{action}", record["code"])
        return redirect(back)

    def cost_codes_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "code",
                "description",
                "budget",
                "actual",
                "committed",
                "forecast",
                "variance",
                "percent_of_budget",
                "over_budget",
                "status",
            ]
        )
        for r in self.store.list_cost_codes(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["code"]),
                    _safe_csv_cell(r["description"]),
                    str(r["budget"]),
                    str(r["actual"]),
                    str(r["committed"]),
                    str(r["forecast"]),
                    str(r["variance"]),
                    "" if r["percent_of_budget"] is None else str(r["percent_of_budget"]),
                    "yes" if r["over_budget"] else "no",
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=cost-codes-{contract_id}.csv"},
        )

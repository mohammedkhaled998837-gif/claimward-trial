"""Plant hire page: on/off hire, idle days, cost statement."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..money import fmt, fmt_plain
from ..store_plant_hire import plant_hire_position
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "plant_name",
    "hirer",
    "on_hire",
    "off_hire",
    "as_of",
    "idle_days",
    "daily_rate",
    "idle_daily_rate",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _inputs() -> str:
    return """
<div><label>المعدة Plant *</label><input name='plant_name' required></div>
<div><label>المؤجّر Hirer *</label><input name='hirer' required></div>
<div><label>دخول الإيجار On hire (YYYY-MM-DD) *</label><input name='on_hire' required></div>
<div><label>خروج الإيجار Off hire (فارغ = لسه في الإيجار)</label><input name='off_hire'></div>
<div><label>تاريخ الكشف Statement date as of *</label><input name='as_of' required></div>
<div><label>أيام خاملة Idle days *</label><input name='idle_days' required></div>
<div><label>سعر اليوم Daily rate *</label><input name='daily_rate' required></div>
<div><label>سعر اليوم الخامل Idle daily rate *</label><input name='idle_daily_rate' required></div>"""


class PlantHireMixin(PageHost):
    def plant_hire_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_plant_hire(contract_id)
        totals = self.store.plant_hire_totals(contract_id)
        blocks = [self._plant_hire_block(row) for row in rows]
        body = f"""
<h1>تأجير المعدات — Plant hire</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/plant-hire.csv'>كشف التكلفة CSV — Cost statement</a></p>
<p>كل معدة مستأجرة بسجل: دخول وخروج الإيجار والأيام
الخاملة، والأسعار من اتفاق الإيجار وانت تكتبها في كل
سجل — مفيش سعر افتراضي. أيام الإيجار تشمل يوم الدخول
ويوم الخروج؛ واللي لسه في الإيجار يتحسب لحد تاريخ
الكشف اللي تكتبه. التكلفة = أيام شغل × سعر اليوم +
أيام خاملة × سعر اليوم الخامل. (Each hired machine:
on/off hire and idle days, rates written by you from the
hire agreement — no default. Hire days include both end
dates; a machine still on hire is costed to the statement
date you write. Cost = working days x daily rate + idle
days x idle daily rate.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>سجلات Records</th><th>في الإيجار الآن On hire now</th>
<th>أيام إيجار Hire days</th><th>أيام شغل Working</th>
<th>أيام خاملة Idle</th><th>التكلفة Cost</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["on_hire_now"]}</td>
<td class='num'>{totals["hire_days"]}</td>
<td class='num'>{fmt_plain(totals["working_days"])}</td>
<td class='num'>{fmt_plain(totals["idle_days"])}</td>
<td class='num'>{fmt(totals["cost"])}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش معدات مستأجرة — no plant hire recorded yet.</p>"}
<div class='card'><h2>معدة جديدة — New hire</h2>
<form method='post' action='/contracts/{contract_id}/plant-hire'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
{_inputs()}
</div>
<button>سجل — Record hire</button></form></div>"""
        return page("تأجير المعدات", body)

    def _plant_hire_block(self, row: dict[str, Any]) -> str:
        pos = plant_hire_position(row)
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "الغِ بسبب — Cancel" if action_name == "cancel" else "استرجع بسبب — Restore"
        off = esc(row["off_hire"]) if row["off_hire"] else "لسه في الإيجار — still on hire"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["plant_name"])}</h2>
<p>المؤجّر Hirer: {esc(row["hirer"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
دخول On hire: {esc(row["on_hire"])} | خروج Off hire: {off} |
كشف As of: {esc(row["as_of"])}<br>
أيام إيجار Hire days: {pos["hire_days"]} |
شغل Working: {fmt_plain(pos["working_days"])} |
خامل Idle: {fmt_plain(pos["idle_days"])} |
سعر اليوم Rate: {fmt(row["daily_rate"])} |
سعر الخامل Idle rate: {fmt(row["idle_daily_rate"])} |
التكلفة Cost: <strong>{fmt(pos["cost"])}</strong></p>
<form method='post' action='/plant-hire/{row["id"]}/correct'>
<div class='grid'>{_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح — Correct hire</button></form>
<form method='post' action='/plant-hire/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_plant_hire(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_plant_hire(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/plant-hire")
        self.store.audit(contract_id, "plant_hire", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/plant-hire")

    def plant_hire_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_plant_hire(entry_id)
        if not row:
            return error_page(["plant hire record not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_plant_hire(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_plant_hire_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown plant hire action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/plant-hire")
        self.store.audit(row["contract_id"], f"plant_hire_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/plant-hire")

    def plant_hire_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow([*_FIELDS, "hire_days", "working_days", "cost", "status"])
        for row in self.store.list_plant_hire(contract_id):
            pos = plant_hire_position(row)
            writer.writerow(
                [_safe_csv_cell(row[k]) for k in _FIELDS]
                + [pos["hire_days"], str(pos["working_days"]), str(pos["cost"]), row["status"]]
            )
        totals = self.store.plant_hire_totals(contract_id)
        writer.writerow(
            [
                "TOTAL",
                "",
                "",
                "",
                "",
                "",
                str(totals["idle_days"]),
                "",
                "",
                totals["hire_days"],
                str(totals["working_days"]),
                str(totals["cost"]),
                "standing",
            ]
        )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode(),
            {"Content-Disposition": "attachment; filename=plant-hire.csv"},
        )

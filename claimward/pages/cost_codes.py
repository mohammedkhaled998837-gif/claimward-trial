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
<input name='budget' placeholder='Corrected budget' required>
<input name='actual' placeholder='Corrected actual' required>
<input name='committed' placeholder='Corrected open committed' required>
<input name='reason' placeholder='Correction reason' required>
<button class='secondary'>Correct with reason</button></form>
<form method='post' action='/cost-codes/{r["id"]}/cancel'>
<input name='reason' placeholder='Cancellation reason' required>
<button class='secondary'>Cancel with reason</button></form>"""
            else:
                forms = f"""
<form method='post' action='/cost-codes/{r["id"]}/restore'>
<input name='reason' placeholder='Restoration reason' required>
<button class='secondary'>Restore with reason</button></form>"""
            percent = "undefined (budget 0)" if r["percent_of_budget"] is None else f"{r['percent_of_budget']}%"
            standing = (
                f"Budget: {r['budget']} | Actual: {r['actual']} | "
                f"Open committed: {r['committed']}<br>"
                f"Forecast (actual + committed): <strong>{r['forecast']}</strong> | "
                f"Variance (budget − forecast): {r['variance']} | "
                f"Of budget: {percent}" + ("<br><strong>Over budget</strong>" if r["over_budget"] else "")
            )
            blocks.append(f"""
<div class='card'><h2>{esc(r["code"])} — {esc(r["description"])}</h2>
<p>{f"(cancelled — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
{standing}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        over = ", ".join(esc(c) for c in totals["over_budget_codes"]) or "—"
        body = f"""
<h1>Cost codes: budget vs actual vs committed</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/cost-codes.csv'>CSV Export</a></p>
<p>The engineer records each cost code from the contractor's
cost records: the code and its description, the budget, the
actual cost so far, and the open commitments (contracted and
not yet actual). Forecast final cost = actual + open
commitments, so a commitment is counted once: when it becomes
actual it moves from commitments to actual and the forecast
does not move. Variance = budget − forecast, and a code whose
forecast exceeds its budget is named over budget. The program
invents no budget, actual or commitment: a blank field is
refused by name and nothing is recorded, and an explicit zero
means none. There is no published source for a particular
contractor's cost-code breakdown or its amounts; these come
from the contractor's records. Correction, cancellation and
restoration are with a reason and the history is kept, and
the same code twice standing is refused. CSV export is
available.</p>
<p>Currency: {esc(contract.get("currency") or "not recorded")}<br>
Standing: {totals["standing"]} |
Cancelled: {totals["cancelled"]}<br>
Budget: {totals["budget"]} |
Actual: {totals["actual"]} |
Committed: {totals["committed"]}<br>
Forecast: {totals["forecast"]} |
Variance: {totals["variance"]} |
Over budget: {over}</p>
{"".join(blocks) or "<p>No cost codes recorded yet.</p>"}
<div class='card'><h2>New cost code</h2>
<form method='post' action='/contracts/{contract_id}/cost-codes'>
<div class='grid'>
<div><label>Code *</label><input name='code' required></div>
<div><label>Description *</label><input name='description' required></div>
<div><label>Budget *</label><input name='budget' required></div>
<div><label>Actual *</label><input name='actual' required></div>
<div><label>Open committed *</label><input name='committed' required></div>
</div><button>Record</button></form></div>"""
        return page("Cost codes", body)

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

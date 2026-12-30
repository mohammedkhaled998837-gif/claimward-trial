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
            "from the latest certified claim"
            if totals["balance_recorded"]
            else "no certified claim yet, the balance is the whole advance recorded in the contract settings"
        )
        full_note = ""
        if totals["fully_recovered_at"]:
            full_note = (
                "<p class='warn'>advance fully recovered at "
                f"{esc(totals['fully_recovered_at'])}; later future claims recover nothing.</p>"
            )
        blocks = []
        for r in rows:
            line = lines.get(r["reference"]) if r["status"] == "standing" else None
            computed = (
                f"Expected recovery: {line['recovery']} | Balance after: {line['balance_after']}<br>" if line else ""
            )
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/advance-forecast/{r["id"]}/correct'>
<input name='expected_date' value='{esc(r["expected_date"])}' required>
<input name='expected_gross' value='{esc(r["expected_gross"])}' required>
<input name='manual_recovery' value='{esc(r["manual_recovery"] or "")}'
 placeholder='manual recovery (manual method only)'>
<input name='reason' placeholder='Correction reason' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/advance-forecast/{r["id"]}/cancel'>
<input name='reason' placeholder='Cancellation reason' required>
<button class='secondary'>Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/advance-forecast/{r["id"]}/restore'>
<input name='reason' placeholder='Restore reason' required>
<button class='secondary'>Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["label"])}</h2>
<p>Expected period end: {esc(r["expected_date"])} |
Expected gross: {esc(r["expected_gross"])} {esc(contract["currency"])}
{f" ({esc(r['status'])})" if r["status"] != "standing" else ""}<br>
{computed}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        body = f"""
<h1>Advance recovery forecast</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/advance-forecast.csv'>Export CSV</a></p>
<p>The advance payment in GCC 53 and its recovery method are as the
contract states and as recorded in the contract settings, but the
gross of each future claim is written by the engineer himself from
his forecast — the program does not invent a gross, and an empty
field is refused by name. Recovery in each future claim is
calculated by the contract's recorded method
({esc(totals["method"])}) and with the contract's rounding, capped
at the remaining balance so the advance is not recovered twice, and
the claim that completes the recovery is named. The current balance
is from the latest certified claim. If the contract method is
manual, a manual recovery amount for each future claim is required
and is refused empty, and entering it with another method is
refused rather than silently ignored. Correction of the date/gross,
cancellation and restore are by reason and the history is kept.</p>
<p>Advance balance now: {totals["balance_now"]} {esc(contract["currency"])}
({balance_note})<br>
Standing: {totals["standing"]} |
Cancelled: {totals["cancelled"]} |
Future gross: {totals["future_gross"]} |
Future recovery: {totals["future_recovery"]} |
Remaining: {totals["remaining"]}</p>
{full_note}
{"".join(blocks) or "<p>No future claims recorded yet.</p>"}
<div class='card'><h2>New expected claim</h2>
<form method='post' action='/contracts/{contract_id}/advance-forecast'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Label *</label>
<input name='label' placeholder='expected February claim' required></div>
<div><label>Expected period end *</label>
<input name='expected_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Expected gross *</label><input name='expected_gross' required></div>
<div><label>Manual recovery (manual method only)</label>
<input name='manual_recovery'></div>
</div><button>Record</button></form></div>"""
        return page("Advance recovery forecast", body)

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

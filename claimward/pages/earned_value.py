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
<input name='pv' placeholder='Corrected PV' required>
<input name='ev' placeholder='Corrected EV' required>
<input name='ac' placeholder='Corrected AC' required>
<input name='reason' placeholder='Correction reason' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/earned-value/{r["id"]}/cancel'>
<input name='reason' placeholder='Cancellation reason' required>
<button class='secondary'>Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/earned-value/{r["id"]}/restore'>
<input name='reason' placeholder='Restore reason' required>
<button class='secondary'>Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["month"])}</h2>
<p>{f"(cancelled — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
PV: {esc(r["pv"])} |
EV: {esc(r["ev"])} |
AC: {esc(r["ac"])}<br>
CV = EV − AC: {r["cv"]:+} |
SV = EV − PV: {r["sv"]:+}<br>
CPI = EV/AC: <strong>{_index_text(r["cpi"])}</strong> |
SPI = EV/PV: <strong>{_index_text(r["spi"])}</strong></p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        latest = "—"
        if totals["latest_month"]:
            latest = (
                f"{esc(totals['latest_month'])}: CV {totals['latest_cv']:+}, "
                f"SV {totals['latest_sv']:+}, CPI {_index_text(totals['latest_cpi'])}, "
                f"SPI {_index_text(totals['latest_spi'])}"
            )
        body = f"""
<h1>Earned value</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/earned-value.csv'>Export CSV</a></p>
<p>Earned value (Earned Value Management) is a PMI concept: the
engineer writes the cumulative values for each month themselves —
planned PV from the programme, earned EV from the work done
valued at bill rates, and actual cost AC from the cost records.
The program invents no value and no budget, and an empty field is
refused by name. Cost variance CV = EV − AC and schedule variance
SV = EV − PV, cost index CPI = EV/AC and schedule index
SPI = EV/PV; a zero denominator makes the index named undefined,
never zero. Correction, cancellation and restore are with a
reason and the history is kept.
(The engineer writes cumulative PV, EV and AC per month; CV is
EV minus AC, SV is EV minus PV, CPI is EV over AC and SPI is EV
over PV, with a zero denominator named undefined.)</p>
<p>Standing months: {totals["standing"]} |
Cancelled: {totals["cancelled"]} |
Latest: {latest}</p>
{"".join(blocks) or "<p>No earned value months recorded yet.</p>"}
<div class='card'><h2>New month</h2>
<form method='post' action='/contracts/{contract_id}/earned-value'>
<div class='grid'>
<div><label>Month *</label>
<input name='month' placeholder='YYYY-MM' required></div>
<div><label>Cumulative planned PV *</label><input name='pv' required></div>
<div><label>Cumulative earned EV *</label><input name='ev' required></div>
<div><label>Cumulative actual cost AC *</label><input name='ac' required></div>
</div><button>Record</button></form></div>"""
        return page("Earned value", body)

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

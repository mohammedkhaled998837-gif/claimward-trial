"""Delay damages exposure forecast screen."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_ld_forecast import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _money_text(value: Any) -> str:
    return "not recorded" if value is None else str(value)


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
<input name='forecast_date' placeholder='Corrected forecast completion date YYYY-MM-DD' required>
<input name='reason' placeholder='Correction reason' required>
<button class='secondary'>Correct with a reason</button></form>
<form method='post' action='/ld-forecast/{r["id"]}/cancel'>
<input name='reason' placeholder='Cancellation reason' required>
<button class='secondary'>Cancel with a reason</button></form>"""
            else:
                forms = f"""
<form method='post' action='/ld-forecast/{r["id"]}/restore'>
<input name='reason' placeholder='Restore reason' required>
<button class='secondary'>Restore with a reason</button></form>"""
            if r["delay_days"] is None:
                standing = "Exposure not recorded: no contractual completion date recorded"
            elif r["early_days"]:
                standing = f"Early by {r['early_days']} days, no delay damages"
            else:
                standing = (
                    f"Delay {r['delay_days']} days × {r['rate_per_day']} = {r['raw_exposure']}, "
                    f"Exposure: <strong>{r['exposure']}</strong>"
                    + (" (cap reached)" if r["cap_reached"] else "")
                    + f", Cap headroom: {_money_text(r['cap_headroom'])}"
                )
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>{f"(cancelled — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
Forecast completion: {esc(r["forecast_date"])} |
Basis: {esc(r["basis"] or "not recorded")}<br>
{standing}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        worst = "—"
        if totals["worst_exposure"] is not None:
            worst = f"{esc(totals['worst_reference'])}: {totals['worst_exposure']}"
        body = f"""
<h1>Delay damages exposure forecast</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/ld-forecast.csv'>Export CSV</a></p>
<p>The engineer records forecast completion scenarios — a
reference, a forecast completion date he writes himself, and
the basis of the forecast — and the program calculates the
exposure to delay damages before they are deducted: delay
days past the revised completion date (from the extension
register, otherwise the contractual completion date) at the
daily damages rate recorded in the contract settings, up to
the maximum damages cap recorded there (GCC 51 as the
contract says). The program does not invent a forecast, a
rate, or a cap, an empty field is refused by name, an early
forecast is named early and its exposure is zero, and if no
completion date is recorded the exposure is named not
recorded and is not counted as zero. Correction,
cancellation, and restoration are with a reason, and the
history is preserved.
(The engineer records forecast completion scenarios; exposure is
delay days past the revised completion date at the contract's
recorded delay-damages rate, capped at the recorded cap.)</p>
<p>Revised completion: {esc(totals["revised_completion_date"] or "not recorded")} |
Rate per day: {totals["rate_per_day"]} |
Cap: {_money_text(totals["cap"])}<br>
Standing scenarios: {totals["standing"]} |
Cancelled: {totals["cancelled"]} |
Worst exposure: {worst}</p>
{"".join(blocks) or "<p>No forecast completion scenarios recorded yet.</p>"}
<div class='card'><h2>New scenario</h2>
<form method='post' action='/contracts/{contract_id}/ld-forecast'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Forecast completion *</label>
<input name='forecast_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Basis</label><input name='basis'></div>
</div><button>Record scenario</button></form></div>"""
        return page("Delay damages exposure", body)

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

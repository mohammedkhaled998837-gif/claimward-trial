"""Retention release forecast screen: held now, expected releases."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_retention_forecast import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class RetentionForecastMixin(PageHost):
    def retention_forecast_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = (query.get("as_of") or "").strip()
        try:
            totals = self.store.retention_forecast_totals(contract_id, as_of=as_of)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/retention-forecast")
        as_of = totals["as_of"]
        rows = self.store.list_retention_forecast(contract_id)
        held_note = (
            "from the latest certified claim"
            if totals["held_recorded"]
            else "no certified claim yet, held recorded as zero"
        )
        overdue_note = ""
        if as_of:
            overdue_note = (
                f"As of {esc(as_of)} Overdue: {totals['overdue_count']} "
                f"amounting to {totals['overdue_amount']}"
                + (f" ({esc(', '.join(totals['overdue_refs']))})" if totals["overdue_refs"] else "")
                + f" | Upcoming: {totals['upcoming_amount']}<br>"
            )
        else:
            overdue_note = "Write an as-of date to judge overdue; nothing is judged without it.<br>"
        over_note = ""
        if totals["over_planned"]:
            over_note = (
                "<p class='warn'>Planned exceeds held now by "
                f"{totals['over_planned']} — planned above held now, named "
                "over-planned (it may cover retention not yet withheld).</p>"
            )
        months = "".join(
            f"<tr><td>{esc(month)}</td><td class='num'>{amount}</td></tr>"
            for month, amount in sorted(totals["by_month"].items())
        )
        blocks = []
        for r in rows:
            overdue = bool(as_of and r["status"] == "standing" and r["expected_date"] < as_of)
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/retention-forecast/{r["id"]}/correct'>
<input name='expected_date' value='{esc(r["expected_date"])}' required>
<input name='amount' value='{esc(r["amount"])}' required>
<input name='reason' placeholder='Reason for correction' required>
<button class='secondary'>Correct with reason</button></form>
<form method='post' action='/retention-forecast/{r["id"]}/cancel'>
<input name='reason' placeholder='Reason for cancellation' required>
<button class='secondary'>Cancel with reason</button></form>"""
            else:
                forms = f"""
<form method='post' action='/retention-forecast/{r["id"]}/restore'>
<input name='reason' placeholder='Reason for restoration' required>
<button class='secondary'>Restore with reason</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["label"])}</h2>
<p>Expected: {esc(r["expected_date"])} |
Amount: {esc(r["amount"])} {esc(contract["currency"])}
{"| <strong>overdue</strong>" if overdue else ""}
{f" (cancelled — {esc(r['status'])})" if r["status"] != "standing" else ""}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        csv_link = (
            f"<a href='/contracts/{contract_id}/retention-forecast.csv?as_of={esc(as_of)}'>Export CSV</a>"
            if as_of
            else "CSV export once an as-of date is written"
        )
        body = f"""
<h1>Retention release forecast</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> | {csv_link}</p>
<p>Retention is released in two halves under GCC 50: one half at
completion and one half after the defects liability period
(GCC 50.2), but the engineer writes the date and amount of each
expected release himself from his own forecast — the program
invents no date or amount, and an empty field is refused by
name. Held now comes from the latest certified claim, planned
is the sum of the standing releases, the unplanned remainder is
the difference, and planned above held is named with its excess.
Overdue is judged only against an as-of date you write.
Correcting the date/amount, cancelling and restoring require a
reason, and history is preserved.</p>
<form method='get' action='/contracts/{contract_id}/retention-forecast'>
<label>As of date</label>
<input name='as_of' value='{esc(as_of)}' placeholder='YYYY-MM-DD'>
<button>Show</button></form>
<p>Held now: {totals["held"]} {esc(contract["currency"])}
({held_note})<br>
Standing: {totals["standing"]} |
Cancelled: {totals["cancelled"]} |
Planned: {totals["planned"]} |
Unplanned: {totals["unplanned"]}<br>
{overdue_note}</p>
{over_note}
{"<table><tr><th>Expected month</th><th>Amount</th></tr>" + months + "</table>" if months else ""}
{"".join(blocks) or "<p>No expected releases recorded yet.</p>"}
<div class='card'><h2>New expected release</h2>
<form method='post' action='/contracts/{contract_id}/retention-forecast'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Label *</label>
<input name='label' placeholder='first half at completion' required></div>
<div><label>Expected date *</label>
<input name='expected_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Amount *</label><input name='amount' required></div>
</div><button>Record release</button></form></div>"""
        return page("Retention release forecast", body)

    def create_retention_forecast(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_retention_forecast(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/retention-forecast")
        self.store.audit(contract_id, "retention_forecast", f"{fields['reference']} {fields['expected_date']}")
        return redirect(f"/contracts/{contract_id}/retention-forecast")

    def retention_forecast_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_retention_forecast(record_id)
        if not record:
            return error_page(["retention forecast tranche not found"], status=404)
        back = f"/contracts/{record['contract_id']}/retention-forecast"
        try:
            if action == "correct":
                self.store.correct_retention_forecast(
                    record_id,
                    {k: _first(form, k) for k in ("expected_date", "amount", "reason")},
                )
            elif action == "cancel":
                self.store.set_retention_forecast_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_retention_forecast_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown retention forecast action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"retention_forecast_{action}", record["reference"])
        return redirect(back)

    def retention_forecast_csv(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = (query.get("as_of") or "").strip()
        if not as_of:
            return error_page(
                ["as_of date is required — write the date overdue is judged against"],
                f"/contracts/{contract_id}/retention-forecast",
            )
        try:
            totals = self.store.retention_forecast_totals(contract_id, as_of=as_of)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/retention-forecast")
        as_of = totals["as_of"]
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "as_of",
                as_of,
                "currency",
                _safe_csv_cell(contract["currency"]),
                "held_now",
                str(totals["held"]),
                "planned",
                str(totals["planned"]),
                "unplanned",
                str(totals["unplanned"]),
                "over_planned",
                str(totals["over_planned"]),
            ]
        )
        writer.writerow(["reference", "label", "expected_date", "amount", "overdue", "status"])
        for r in self.store.list_retention_forecast(contract_id):
            overdue = r["status"] == "standing" and r["expected_date"] < as_of
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    _safe_csv_cell(r["label"]),
                    r["expected_date"],
                    r["amount"],
                    "yes" if overdue else "no",
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=retention-forecast-{contract_id}.csv"},
        )

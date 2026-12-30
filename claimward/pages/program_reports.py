"""Program and progress reports register page (SPD GCC 30)."""

from __future__ import annotations

import csv
import io
from decimal import Decimal
from typing import Any

from ..money import fmt
from ..store_program_reports import ENTRY_FIELDS, KINDS, current_program_report, program_standing, program_variance
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import open_register_page


class ProgramReportsMixin(PageHost):
    def program_reports_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "program-reports", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_program_reports(contract_id)
        current = current_program_report(rows)
        blocks = []
        for r in rows:
            variance = program_variance(r)
            pace = "behind plan" if variance < 0 else "ahead of plan" if variance > 0 else "on plan"
            marker = " — current" if current is not None and r["id"] == current["id"] else ""
            actions = ""
            if r["status"] == "standing":
                actions = f"""
<form method='post' action='/program-reports/{r["id"]}/approve'>
<input name='approved_date' placeholder='PM approval YYYY-MM-DD' required>
<input name='reason' placeholder='Correction reason (if correcting)'>
<button class='secondary'>Record PM approval</button></form>
<form method='post' action='/program-reports/{r["id"]}/withdraw-approval'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw approval</button></form>
<form method='post' action='/program-reports/{r["id"]}/cancel'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Cancel submission</button></form>"""
            else:
                actions = f"""
<form method='post' action='/program-reports/{r["id"]}/restore'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Restore submission</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}{marker}</h2>
<p>{esc(KINDS[r["kind"]])} | Submitted: {esc(r["submitted_date"])} |
Data date: {esc(r["data_date"])}<br>
Planned: <span class='num'>{esc(r["planned_percent"])}%</span> |
Actual: <span class='num'>{esc(r["actual_percent"])}%</span> |
Variance: <span class='num'>{variance}</span> points ({pace})<br>
Forecast completion: {esc(r["forecast_completion_date"])} |
Next due: {esc(r["next_due_date"])} |
PCC withholding: <span class='num'>{fmt(r["withholding_amount"])}</span> {esc(r["currency"])}<br>
Status: <strong>{esc(r["status"])}</strong>
{f"| PM approved {esc(r['approved_date'])} —" if r["approved_date"] else ""}</p>
{actions}
<p><small>{esc(r["history"])}</small></p></div>""")
        standing, exposure = program_standing(rows, as_of)
        if as_of is None:
            exposure_html = (
                "<p>Choose an as-of date to judge the next submission and "
                "withholding; without one nothing is judged.</p>"
            )
        elif exposure:
            lines = "".join(
                f"<tr><td>{esc(currency)}</td><td class='num'>{fmt(amount)}</td></tr>"
                for currency, amount in sorted(exposure.items())
            )
            exposure_html = f"""
<div class='card'><h2>GCC 30.3 withholding exposure at {as_of.isoformat()}</h2>
<p>{esc(standing)}. The current
standing submission's PCC amount once, never summed over history,
per currency, never converted.</p>
<table><tr><th>Currency</th><th>Amount</th></tr>{lines}</table></div>"""
        else:
            exposure_html = f"<p>At {as_of.isoformat()}: {esc(standing)}. No GCC 30.3 withholding stands.</p>"
        body = f"""
<h1>Program &amp; progress reports</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Within the period stated in the PCC after the Letter of Acceptance,
the contractor submits the program of works for the Project Manager's
approval and may revise it at any time, showing the effect of
variation orders and compensation events (GCC 30.1); updates show
actual progress and its effect on the timing of the remaining work
(GCC 30.2). Progress reports and the updated program are submitted at
intervals no longer than the PCC period, and if the updated program
is not submitted on time the Project Manager may withhold the PCC
amount from the next claim until the claim after the overdue
submission (GCC 30.3). Record each submission with its reference,
explicitly chosen kind, dates, planned and actual percents and
withholding amount written explicitly (write 0 if none); approval,
cancellation and restoration need a written reason and keep their
dates; lateness is judged only at an as-of date you choose. Source:
World Bank SPD Small Works GCC 30.1-30.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<form method='get' action='/contracts/{contract_id}/program-reports'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show</button></form>
{exposure_html}
{self._monthly_progress_section(contract_id, contract)}
{"".join(blocks) or "<p>no submissions recorded yet.</p>"}
<div class='card'><h2>New submission</h2>
<form method='post' action='/contracts/{contract_id}/program-reports'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label><select name='kind' required>
<option value=''>choose</option>
<option value='initial_program'>initial program</option>
<option value='revised_program'>revised program</option>
<option value='progress_report'>progress report</option></select></div>
<div><label>Submitted *</label>
<input name='submitted_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Data date *</label>
<input name='data_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Planned percent * (write 0 if none)</label>
<input name='planned_percent' inputmode='decimal' required></div>
<div><label>Actual percent * (write 0 if none)</label>
<input name='actual_percent' inputmode='decimal' required></div>
<div><label>Forecast completion *</label>
<input name='forecast_completion_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Next due (PCC period) *</label>
<input name='next_due_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>PCC withholding * (write 0 if none)</label>
<input name='withholding_amount' inputmode='decimal' required></div>
<div><label>Currency *</label><input name='currency' required></div>
</div>
<button>Record submission</button></form></div>"""
        return page("Program and progress reports", body)

    def create_program_report(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_program_report(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/program-reports")
        self.store.audit(contract_id, "program_report", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/program-reports")

    def program_report_action(self, report_id: int, form: Form, action: str) -> Response:
        row = self.store.get_program_report(report_id)
        if not row:
            return error_page(["program report not found"], status=404)
        try:
            if action == "approve":
                self.store.approve_program_report(
                    report_id,
                    {"approved_date": _first(form, "approved_date"), "reason": _first(form, "reason")},
                )
            elif action == "withdraw-approval":
                self.store.withdraw_program_approval(report_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_program_report_status(report_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown program report action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/program-reports")
        self.store.audit(row["contract_id"], f"program_report_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/program-reports")

    def _monthly_progress_section(self, contract_id: int, contract: dict[str, Any]) -> str:
        rows = self.store.monthly_progress(contract_id)
        lines = []
        for r in rows:
            variance = r["variance_points"]
            if variance is None:
                pace = "revised value is zero, percent undefined"
            elif variance < 0:
                pace = "behind plan"
            elif variance > 0:
                pace = "ahead of plan"
            else:
                pace = "on plan"
            certified_note = " (no certified claim yet)" if r["certified_value"] == 0 else ""
            if r["status"] == "standing":
                actions = f"""
<form method='post' action='/progress-months/{r["id"]}/correct'>
<input name='planned_percent' placeholder='Corrected planned %' required>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Correct planned</button></form>
<form method='post' action='/progress-months/{r["id"]}/cancel'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Cancel month</button></form>"""
            else:
                actions = f"""
<form method='post' action='/progress-months/{r["id"]}/restore'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Restore month</button></form>"""
            lines.append(f"""
<tr><td>{esc(r["month"])}</td>
<td class='num'>{esc(r["planned_percent"])}%</td>
<td class='num'>{fmt(r["planned_value"])}</td>
<td class='num'>{fmt(r["certified_value"])}{certified_note}</td>
<td class='num'>{fmt(r["actual_percent"])}%</td>
<td class='num'>{fmt(variance)}</td>
<td class='num'>{fmt(r["variance_value"])}</td>
<td>{pace} | {esc(r["status"])}{actions}<br><small>{esc(r["history"])}</small></td></tr>""")
        table = "".join(lines) or "<tr><td colspan='8'>no planned months yet.</td></tr>"
        return f"""
<div class='card'><h2>Monthly progress: planned vs actual</h2>
<p>Write each month's cumulative planned percent as the approved
program states it (GCC 30.1) — no assumed curve and no default
percent. Actual is derived from certified figures only: the
cumulative certified gross of the last certified claim whose period
ended by the month's end, over the revised contract value, with the
variance in points and in value (GCC 30.2). A month with no certified
claim by its end shows certified zero and is labelled so.
<a href='/contracts/{contract_id}/program-reports/progress.csv'>CSV</a></p>
<table><tr><th>Month</th><th>Planned %</th>
<th>Planned value</th><th>Certified</th>
<th>Actual %</th><th>Variance points</th>
<th>Variance value</th><th>Status</th></tr>
{table}</table>
<p>Currency: {esc(contract["currency"])}</p>
<form method='post' action='/contracts/{contract_id}/program-reports/progress'>
<div class='grid'>
<div><label>Month (YYYY-MM) *</label><input name='month' placeholder='2027-01' required></div>
<div><label>Cumulative planned percent * (write 0 if none)</label>
<input name='planned_percent' inputmode='decimal' required></div>
</div>
<button>Record month</button></form></div>"""

    def create_monthly_progress(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {"month": _first(form, "month"), "planned_percent": _first(form, "planned_percent")}
        try:
            self.store.create_monthly_progress(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/program-reports")
        self.store.audit(contract_id, "monthly_progress", str(fields["month"]))
        return redirect(f"/contracts/{contract_id}/program-reports")

    def monthly_progress_action(self, progress_id: int, form: Form, action: str) -> Response:
        row = self.store.get_monthly_progress(progress_id)
        if not row:
            return error_page(["progress month not found"], status=404)
        try:
            if action == "correct":
                self.store.correct_monthly_progress(
                    progress_id,
                    {"planned_percent": _first(form, "planned_percent"), "reason": _first(form, "reason")},
                )
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_monthly_progress_status(progress_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown progress month action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/program-reports")
        self.store.audit(row["contract_id"], f"monthly_progress_{action}", row["month"])
        return redirect(f"/contracts/{row['contract_id']}/program-reports")

    def monthly_progress_csv(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)

        def plain(value: Decimal | None) -> str:
            return "" if value is None else format(value.normalize(), "f")

        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "month",
                "planned_percent",
                "planned_value",
                "certified_value",
                "actual_percent",
                "variance_points",
                "variance_value",
                "currency",
                "status",
            ]
        )
        for r in self.store.monthly_progress(contract_id):
            writer.writerow(
                [
                    r["month"],
                    plain(r["planned_percent_value"]),
                    plain(r["planned_value"]),
                    plain(r["certified_value"]),
                    plain(r["actual_percent"]),
                    plain(r["variance_points"]),
                    plain(r["variance_value"]),
                    _safe_csv_cell(contract["currency"]),
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            ("\ufeff" + out.getvalue()).encode(),
            {"Content-Disposition": "attachment; filename=monthly-progress.csv"},
        )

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
            marker = " — الحالي current" if current is not None and r["id"] == current["id"] else ""
            actions = ""
            if r["status"] == "standing":
                actions = f"""
<form method='post' action='/program-reports/{r["id"]}/approve'>
<input name='approved_date' placeholder='تاريخ اعتماد مدير المشروع PM approval YYYY-MM-DD' required>
<input name='reason' placeholder='سبب التصحيح Correction reason (لو بيتصحح)'>
<button class='secondary'>سجل الاعتماد — Record PM approval</button></form>
<form method='post' action='/program-reports/{r["id"]}/withdraw-approval'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>اسحب الاعتماد — Withdraw approval</button></form>
<form method='post' action='/program-reports/{r["id"]}/cancel'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>الغِ التسليم — Cancel submission</button></form>"""
            else:
                actions = f"""
<form method='post' action='/program-reports/{r["id"]}/restore'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>استرجع التسليم — Restore submission</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}{marker}</h2>
<p>{esc(KINDS[r["kind"]])} | اتقدم Submitted: {esc(r["submitted_date"])} |
بيانات لحد Data date: {esc(r["data_date"])}<br>
مخطط Planned: <span class='num'>{esc(r["planned_percent"])}%</span> |
فعلي Actual: <span class='num'>{esc(r["actual_percent"])}%</span> |
الفرق Variance: <span class='num'>{variance}</span> نقطة points ({pace})<br>
الإتمام المتوقع Forecast completion: {esc(r["forecast_completion_date"])} |
التسليم الجاي مستحق Next due: {esc(r["next_due_date"])} |
مبلغ حجز PCC: <span class='num'>{fmt(r["withholding_amount"])}</span> {esc(r["currency"])}<br>
الحالة Status: <strong>{esc(r["status"])}</strong>
{f"| PM approved {esc(r['approved_date'])} —" if r["approved_date"] else ""}</p>
{actions}
<p><small>{esc(r["history"])}</small></p></div>""")
        standing, exposure = program_standing(rows, as_of)
        if as_of is None:
            exposure_html = (
                "<p>اختار تاريخ عرض as_of عشان تأخير التسليم الجاي ومبلغ "
                "الحجز يتحسبوا؛ من غيره البرنامج مش بيحكم على التأخير. "
                "(Choose an as-of date to judge the next submission and "
                "withholding; without one nothing is judged.)</p>"
            )
        elif exposure:
            lines = "".join(
                f"<tr><td>{esc(currency)}</td><td class='num'>{fmt(amount)}</td></tr>"
                for currency, amount in sorted(exposure.items())
            )
            exposure_html = f"""
<div class='card'><h2>مبلغ الحجز المستحق عند {as_of.isoformat()} —
GCC 30.3 withholding exposure at {as_of.isoformat()}</h2>
<p>{esc(standing)}. مبلغ PCC بتاع التسليم الحالي الواقف مرة واحدة،
مش مجموع على التاريخ، وكل عملة لوحدها من غير تحويل. (The current
standing submission's PCC amount once, never summed over history,
per currency, never converted.)</p>
<table><tr><th>العملة Currency</th><th>المبلغ Amount</th></tr>{lines}</table></div>"""
        else:
            exposure_html = (
                f"<p>عند {as_of.isoformat()}: {esc(standing)}. مفيش مبلغ حجز "
                f"GCC 30.3 واقف. (At {as_of.isoformat()} no GCC 30.3 "
                "withholding stands.)</p>"
            )
        body = f"""
<h1>البرنامج وتقارير التقدم — Program &amp; progress reports</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>في المدة المكتوبة في PCC بعد خطاب القبول، المقاول بيقدم برنامج
الأعمال لاعتماد مدير المشروع ويقدر يعدّله في أي وقت، والتعديل بيبين
أثر أوامر التغيير وأحداث التعويض (GCC 30.1)؛ التحديث بيبين التقدم
الفعلي وأثره على توقيت الشغل الباقي (GCC 30.2). تقارير التقدم
والبرنامج المحدّث بيتقدموا بفواصل مش أطول من مدة PCC، ولو البرنامج
المحدّث ما اتقدمش في مدته مدير المشروع يقدر يحجز مبلغ PCC من
المستخلص الجاي لحد المستخلص اللي بعد تقديم المتأخر (GCC 30.3).
سجّل كل تسليم بمرجعه ونوعه المختار صراحة وتواريخه ونسب المخطط
والفعلي ومبلغ الحجز مكتوبين صراحة (اكتب 0 لو مفيش)، والاعتماد
والإلغاء والاسترجاع بسبب مكتوب والتاريخ محفوظ؛ التأخير بيتحكم عليه
عند تاريخ عرض تختاره بس. المصدر: World Bank SPD Small Works
GCC 30.1-30.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Program for PM approval, revised as needed; progress reports at PCC
intervals, with the PCC amount withheld while an update is overdue.)</p>
<form method='get' action='/contracts/{contract_id}/program-reports'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض — Show</button></form>
{exposure_html}
{self._monthly_progress_section(contract_id, contract)}
{"".join(blocks) or "<p>لسه مفيش تسليمات مسجلة — no submissions recorded yet.</p>"}
<div class='card'><h2>تسليم جديد — New submission</h2>
<form method='post' action='/contracts/{contract_id}/program-reports'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label><select name='kind' required>
<option value=''>اختار — choose</option>
<option value='initial_program'>برنامج أول — initial program</option>
<option value='revised_program'>برنامج معدّل — revised program</option>
<option value='progress_report'>تقرير تقدم وبرنامج محدّث — progress report</option></select></div>
<div><label>تاريخ التقديم Submitted *</label>
<input name='submitted_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>البيانات لحد Data date *</label>
<input name='data_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>المخطط % Planned percent * (اكتب 0 لو مفيش)</label>
<input name='planned_percent' inputmode='decimal' required></div>
<div><label>الفعلي % Actual percent * (اكتب 0 لو مفيش)</label>
<input name='actual_percent' inputmode='decimal' required></div>
<div><label>الإتمام المتوقع Forecast completion *</label>
<input name='forecast_completion_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>التسليم الجاي مستحق Next due (مدة PCC) *</label>
<input name='next_due_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مبلغ حجز PCC — PCC withholding * (اكتب 0 لو مفيش)</label>
<input name='withholding_amount' inputmode='decimal' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
</div>
<button>سجل التسليم — Record submission</button></form></div>"""
        return page("البرنامج وتقارير التقدم", body)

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
<input name='planned_percent' placeholder='مخطط مصحح Corrected planned %' required>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>صحح المخطط — Correct planned</button></form>
<form method='post' action='/progress-months/{r["id"]}/cancel'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>الغِ الشهر — Cancel month</button></form>"""
            else:
                actions = f"""
<form method='post' action='/progress-months/{r["id"]}/restore'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>استرجع الشهر — Restore month</button></form>"""
            lines.append(f"""
<tr><td>{esc(r["month"])}</td>
<td class='num'>{esc(r["planned_percent"])}%</td>
<td class='num'>{fmt(r["planned_value"])}</td>
<td class='num'>{fmt(r["certified_value"])}{certified_note}</td>
<td class='num'>{fmt(r["actual_percent"])}%</td>
<td class='num'>{fmt(variance)}</td>
<td class='num'>{fmt(r["variance_value"])}</td>
<td>{pace} | {esc(r["status"])}{actions}<br><small>{esc(r["history"])}</small></td></tr>""")
        table = "".join(lines) or "<tr><td colspan='8'>لسه مفيش شهور مخططة — no planned months yet.</td></tr>"
        return f"""
<div class='card'><h2>التقدم الشهري: مخطط مقابل فعلي —
Monthly progress: planned vs actual</h2>
<p>اكتب نسبة الإنجاز المخططة التراكمية لكل شهر زي ما البرنامج
المعتمد بيقولها (GCC 30.1) — مفيش منحنى مفترض ومفيش نسبة
افتراضية. الفعلي بيتحسب من المعتمد بس: إجمالي المعتمد التراكمي
لآخر مستخلص معتمد فترته خلصت بنهاية الشهر، على قيمة العقد
المعدّلة، والفرق بالنقط وبالقيمة (GCC 30.2). شهر لسه مفيش
مستخلص معتمد لحد نهايته بيظهر معتمده صفر ومتسمي كده.
(Write each month's cumulative planned percent as the approved
program states it; actual is derived from certified gross only,
never typed. <a href='/contracts/{contract_id}/program-reports/progress.csv'>CSV</a>)</p>
<table><tr><th>الشهر Month</th><th>مخطط % Planned</th>
<th>قيمة مخططة Planned value</th><th>معتمد Certified</th>
<th>فعلي % Actual</th><th>فرق نقط Variance points</th>
<th>فرق قيمة Variance value</th><th>الحالة Status</th></tr>
{table}</table>
<p>العملة Currency: {esc(contract["currency"])}</p>
<form method='post' action='/contracts/{contract_id}/program-reports/progress'>
<div class='grid'>
<div><label>الشهر Month (YYYY-MM) *</label><input name='month' placeholder='2027-01' required></div>
<div><label>المخطط التراكمي % Cumulative planned percent * (اكتب 0 لو مفيش)</label>
<input name='planned_percent' inputmode='decimal' required></div>
</div>
<button>سجل الشهر — Record month</button></form></div>"""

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

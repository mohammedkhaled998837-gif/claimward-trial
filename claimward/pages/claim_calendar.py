"""Claim calendar screen: monthly milestones and overdue steps."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_claim_calendar import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import open_as_of_text_page

_FIELDS = ENTRY_FIELDS
_LABELS = {
    "submission": "التقديم Submission",
    "certification": "الاعتماد Certification",
    "payment": "الدفع Payment",
}
_ACTUALS = {
    "submission": "actual_submitted",
    "certification": "actual_certified",
    "payment": "actual_paid",
}


def _late_text(late: int | None) -> str:
    if late is None:
        return "لسه ما حصلش — not yet"
    if late > 0:
        return f"متأخر {late} يوم — {late} days late"
    if late < 0:
        return f"بدري {-late} يوم — {-late} days early"
    return "في ميعاده — on time"


class ClaimCalendarMixin(PageHost):
    def claim_calendar_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, error = open_as_of_text_page(self.store, contract_id, query)
        if error is not None:
            return error
        rows = self.store.list_claim_calendar(contract_id)
        totals = self.store.claim_calendar_totals(contract_id, as_of or None)
        blocks = []
        for r in rows:
            lines = []
            for milestone in ("submission", "certification", "payment"):
                actual = r[_ACTUALS[milestone]] or "—"
                lines.append(
                    f"{_LABELS[milestone]}: مستحق {esc(r[f'{milestone}_due'])} |"
                    f" فعلي {esc(actual)} | {_late_text(r[f'{milestone}_late_days'])}"
                )
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/claim-calendar/{r["id"]}/correct'>
<input name='period_end' value='{esc(r["period_end"])}' required>
<input name='submission_days' value='{r["submission_days"]}' required>
<input name='certification_days' value='{r["certification_days"]}' required>
<input name='payment_days' value='{r["payment_days"]}' required>
<input name='actual_submitted' value='{esc(r["actual_submitted"] or "")}'
 placeholder='تقديم فعلي YYYY-MM-DD'>
<input name='actual_certified' value='{esc(r["actual_certified"] or "")}'
 placeholder='اعتماد فعلي YYYY-MM-DD'>
<input name='actual_paid' value='{esc(r["actual_paid"] or "")}'
 placeholder='دفع فعلي YYYY-MM-DD'>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/claim-calendar/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/claim-calendar/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["month"])}</h2>
<p>{f"(ملغي — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
نهاية الفترة Period end: {esc(r["period_end"])} |
الأيام Days: تقديم {r["submission_days"]}، اعتماد {r["certification_days"]}،
دفع {r["payment_days"]}<br>
{"<br>".join(lines)}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        if as_of:
            overdue = (
                "، ".join(f"{esc(m)} {_LABELS[s]} متأخر {d} يوم" for m, s, d in totals["overdue"])
                or "مفيش خطوة متأخرة — none overdue"
            )
            overdue_line = f"المتأخر حتى {esc(as_of)} Overdue: {overdue}"
        else:
            overdue_line = "اكتب تاريخ as-of عشان التأخير يتحكم — enter an as-of date to judge overdue steps"
        next_due = totals["next_due"]
        next_line = f"{esc(next_due[0])} {_LABELS[next_due[1]]} مستحق {esc(next_due[2])}" if next_due else "—"
        body = f"""
<h1>تقويم المستخلص الشهري — Monthly claim calendar</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/claim-calendar.csv'>تصدير CSV — Export</a></p>
<p>المستخلص الشهري واعتماده ودفعه هي سلسلة GCC 44/45 في عقد
الأشغال الصغيرة للبنك الدولي المذكور في README، وعدد أيام كل خطوة
مكتوب في العقد فالمهندس بيكتبه لكل شهر بنفسه: التقديم مستحق بعد
نهاية الفترة بأيام التقديم، والاعتماد بعد ميعاد التقديم بأيام
الاعتماد، والدفع بعد ميعاد الاعتماد بأيام الدفع. البرنامج ما
بيخترعش مدة والخانة الفاضية بتترفض باسمها. التاريخ الفعلي الفاضي
معناه لسه ما حصلش، والتأخير بيتحكم بس عند تاريخ as-of يكتبه
المستخدم، وأول خطوة واقفة في كل شهر هي اللي بتتسمى متأخرة.
تصحيح وإلغاء واسترجاع بسبب والتاريخ محفوظ.
(The engineer writes the submission, certification and payment day
counts from the contract for every month; due dates chain from the
period end, actual dates are recorded as they happen, and overdue
is judged only at a user-entered as-of date.)</p>
<form method='get' action='/contracts/{contract_id}/claim-calendar'>
<label>حتى تاريخ As of <input name='as_of' placeholder='YYYY-MM-DD'
value='{esc(as_of)}' required></label>
<button class='secondary'>احكم على التأخير — Judge overdue</button></form>
<p>شهور واقفة Standing months: {totals["standing"]} |
ملغية Cancelled: {totals["cancelled"]} |
أقرب مستحق Next due: {next_line}<br>{overdue_line}</p>
{"".join(blocks) or "<p>لسه مفيش شهور تقويم مسجلة.</p>"}
<div class='card'><h2>شهر جديد — New month</h2>
<form method='post' action='/contracts/{contract_id}/claim-calendar'>
<div class='grid'>
<div><label>الشهر Month *</label>
<input name='month' placeholder='YYYY-MM' required></div>
<div><label>نهاية الفترة Period end *</label>
<input name='period_end' placeholder='YYYY-MM-DD' required></div>
<div><label>أيام التقديم Submission days *</label>
<input name='submission_days' required></div>
<div><label>أيام الاعتماد Certification days *</label>
<input name='certification_days' required></div>
<div><label>أيام الدفع Payment days *</label>
<input name='payment_days' required></div>
<div><label>تقديم فعلي Actual submitted</label>
<input name='actual_submitted' placeholder='YYYY-MM-DD'></div>
<div><label>اعتماد فعلي Actual certified</label>
<input name='actual_certified' placeholder='YYYY-MM-DD'></div>
<div><label>دفع فعلي Actual paid</label>
<input name='actual_paid' placeholder='YYYY-MM-DD'></div>
</div><button>سجل الشهر — Record</button></form></div>"""
        return page("تقويم المستخلص", body)

    def create_claim_calendar(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_claim_calendar(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/claim-calendar")
        self.store.audit(contract_id, "claim_calendar", fields["month"])
        return redirect(f"/contracts/{contract_id}/claim-calendar")

    def claim_calendar_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_claim_calendar(record_id)
        if not record:
            return error_page(["claim calendar record not found"], status=404)
        back = f"/contracts/{record['contract_id']}/claim-calendar"
        try:
            if action == "correct":
                self.store.correct_claim_calendar(
                    record_id,
                    {k: _first(form, k) for k in (*_FIELDS[1:], "reason")},
                )
            elif action == "cancel":
                self.store.set_claim_calendar_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_claim_calendar_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown claim calendar action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"claim_calendar_{action}", record["month"])
        return redirect(back)

    def claim_calendar_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "month",
                "period_end",
                "submission_days",
                "certification_days",
                "payment_days",
                "submission_due",
                "actual_submitted",
                "submission_late_days",
                "certification_due",
                "actual_certified",
                "certification_late_days",
                "payment_due",
                "actual_paid",
                "payment_late_days",
                "status",
            ]
        )
        for r in self.store.list_claim_calendar(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["month"]),
                    r["period_end"],
                    r["submission_days"],
                    r["certification_days"],
                    r["payment_days"],
                    r["submission_due"],
                    r["actual_submitted"] or "",
                    "" if r["submission_late_days"] is None else r["submission_late_days"],
                    r["certification_due"],
                    r["actual_certified"] or "",
                    "" if r["certification_late_days"] is None else r["certification_late_days"],
                    r["payment_due"],
                    r["actual_paid"] or "",
                    "" if r["payment_late_days"] is None else r["payment_late_days"],
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=claim-calendar-{contract_id}.csv"},
        )

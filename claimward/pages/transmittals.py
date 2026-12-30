"""Document transmittal register screen."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_transmittals import ENTRY_FIELDS
from .common import Form, PageHost, Query, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_STATE_AR = {
    "acknowledged": "اتأكد استلامها — acknowledged",
    "awaiting": "مستنية تأكيد — awaiting acknowledgement",
    "overdue": "تأكيدها متأخر — acknowledgement overdue",
    "cancelled": "ملغية — cancelled",
}


class TransmittalsMixin(PageHost):
    def transmittals_page(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = (query.get("as_of") or "").strip()
        try:
            rows = self.store.list_transmittals(contract_id, as_of)
            totals = self.store.transmittal_totals(contract_id, as_of)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/transmittals")
        blocks = []
        for r in rows:
            late = ""
            if r["days_late"]:
                late = f"<br>اتأكدت متأخر {r['days_late']} يوم — acknowledged {r['days_late']} day(s) late"
            overdue = ""
            if r["state"] == "overdue":
                overdue = (
                    f"<br><strong>متأخرة {r['days_overdue']} يوم عند {esc(as_of)} — "
                    f"overdue {r['days_overdue']} day(s) as of {esc(as_of)}</strong>"
                )
            ack = ""
            if r["acknowledged"]:
                ack = f"<br>تأكيد الاستلام Acknowledged: {esc(r['ack_date'])} — {esc(r['ack_by'])}"
            forms = ""
            if r["status"] == "standing":
                ack_form = (
                    f"""
<form method='post' action='/transmittals/{r["id"]}/withdraw-ack'>
<input name='reason' placeholder='سبب سحب التأكيد' required>
<button class='secondary'>اسحب التأكيد بسبب — Withdraw acknowledgement</button></form>"""
                    if r["acknowledged"]
                    else f"""
<form method='post' action='/transmittals/{r["id"]}/acknowledge'>
<input name='ack_date' placeholder='تاريخ التأكيد YYYY-MM-DD' required>
<input name='ack_by' placeholder='مين أكّد الاستلام — acknowledged by' required>
<button>سجل تأكيد الاستلام — Record acknowledgement</button></form>"""
                )
                forms = (
                    ack_form
                    + f"""
<form method='post' action='/transmittals/{r["id"]}/correct'>
<input name='sent_date' placeholder='تاريخ إرسال مصحح YYYY-MM-DD' required>
<input name='ack_days' placeholder='أيام تأكيد مصححة — corrected ack days' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/transmittals/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
                )
            else:
                forms = f"""
<form method='post' action='/transmittals/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["subject"])}</h2>
<p>إلى To: {esc(r["recipient"])} | اتبعتت Sent: {esc(r["sent_date"])} |
تأكيد الاستلام خلال {r["ack_days"]} يوم (مكتوبة) — acknowledgement
within {r["ack_days"]} written day(s), due {esc(r["ack_due_date"])}<br>
<strong>{_STATE_AR[r["state"]]}</strong>{ack}{late}{overdue}
{f"<br>{esc(r['notes'])}" if r["notes"] else ""}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        judged = (
            f" | متأخرة عند {esc(as_of)} Overdue as of {esc(as_of)}: {totals['overdue']}"
            + (f" ({esc(', '.join(totals['overdue_references']))})" if totals["overdue_references"] else "")
            if as_of
            else " | اكتب تاريخ عرض عشان التأخير يتحكم عليه — declare an as-of date to judge overdue"
        )
        body = f"""
<h1>سجل الترانسميتالز — Document transmittals</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/transmittals.csv?as_of={esc(as_of)}'>تصدير CSV — Export</a></p>
<p>المهندس بيسجل كل ترانسميتال زي ما اتبعتت: المرجع والموضوع
والمستلم وتاريخ الإرسال، وبيكتب بنفسه مدة تأكيد الاستلام بالأيام
في كل ترانسميتال — البرنامج ما بيخترعش مدة ولا بيختارها، والخانة
الفاضية بتترفض باسمها ومفيش حاجة بتتسجل. ميعاد التأكيد = تاريخ
الإرسال + الأيام المكتوبة. تأكيد الاستلام بيتسجل بتاريخه ومين
أكّده، والتأكيد قبل تاريخ الإرسال أو تأكيد تاني بيترفض بالاسم.
التأخير بيتحكم عليه بس عند تاريخ عرض إنت تكتبه، والتأكيد بعد
ميعاده بيتمسّى متأخر بأيامه. نفس المرجع واقف مرتين بيترفض،
وتصحيح تاريخ الإرسال أو الأيام والإلغاء والاسترجاع وسحب التأكيد
بسبب مكتوب والتاريخ محفوظ.
(Every transmittal as sent, with the acknowledgement period in days
written by the engineer on each one; due date is sent date plus the
written days, acknowledgement recorded with date and by whom, overdue
judged only at a declared as-of date, late acknowledgements named by
their days, CSV export.)</p>
<form method='get' action='/contracts/{contract_id}/transmittals'>
<label>حتى تاريخ As of <input name='as_of' placeholder='YYYY-MM-DD'
value='{esc(as_of)}'></label>
<button class='secondary'>احكم على التأخير — Judge overdue</button></form>
<p>واقفة Standing: {totals["standing"]} |
اتأكدت Acknowledged: {totals["acknowledged"]} |
مستنية Awaiting: {totals["awaiting"]} |
اتأكدت متأخر Acknowledged late: {totals["acknowledged_late"]} |
ملغية Cancelled: {totals["cancelled"]}{judged}</p>
{"".join(blocks) or "<p>لسه مفيش ترانسميتالز مسجلة.</p>"}
<div class='card'><h2>ترانسميتال جديدة — New transmittal</h2>
<form method='post' action='/contracts/{contract_id}/transmittals'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الموضوع Subject *</label><input name='subject' required></div>
<div><label>المستلم Recipient *</label><input name='recipient' required></div>
<div><label>تاريخ الإرسال Sent date *</label>
<input name='sent_date' placeholder='YYYY-MM-DD' required></div>
<div><label>تأكيد الاستلام خلال (أيام) Acknowledgement within (days) *</label>
<input name='ack_days' required></div>
<div><label>ملاحظات Notes</label><input name='notes'></div>
</div><button>سجل الترانسميتال — Record transmittal</button></form></div>"""
        return page("سجل الترانسميتالز", body)

    def create_transmittal(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_transmittal(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/transmittals")
        self.store.audit(contract_id, "transmittal", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/transmittals")

    def transmittal_action(self, transmittal_id: int, form: Form, action: str) -> Response:
        row = self.store.get_transmittal(transmittal_id)
        if not row:
            return error_page(["transmittal not found"], status=404)
        back = f"/contracts/{row['contract_id']}/transmittals"
        try:
            if action == "acknowledge":
                self.store.acknowledge_transmittal(
                    transmittal_id,
                    {k: _first(form, k) for k in ("ack_date", "ack_by")},
                )
            elif action == "withdraw-ack":
                self.store.withdraw_transmittal_ack(transmittal_id, _first(form, "reason"))
            elif action == "correct":
                self.store.correct_transmittal(
                    transmittal_id,
                    {k: _first(form, k) for k in ("sent_date", "ack_days", "reason")},
                )
            elif action == "cancel":
                self.store.set_transmittal_status(transmittal_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_transmittal_status(transmittal_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown transmittal action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(row["contract_id"], f"transmittal_{action}", row["reference"])
        return redirect(back)

    def transmittals_csv(self, contract_id: int, query: Query) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        as_of = (query.get("as_of") or "").strip()
        if not as_of:
            return error_page(
                ["as_of is required: declare the date overdue is judged at (YYYY-MM-DD) — nothing was exported"],
                status=400,
            )
        try:
            rows = self.store.list_transmittals(contract_id, as_of)
        except ValueError as exc:
            return error_page([str(exc)], status=400)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "subject",
                "recipient",
                "sent_date",
                "ack_days",
                "ack_due_date",
                "ack_date",
                "ack_by",
                "state",
                "days_overdue",
                "days_late",
                "status",
                "notes",
            ]
        )
        for r in rows:
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    _safe_csv_cell(r["subject"]),
                    _safe_csv_cell(r["recipient"]),
                    r["sent_date"],
                    r["ack_days"],
                    r["ack_due_date"],
                    r["ack_date"],
                    _safe_csv_cell(r["ack_by"]),
                    r["state"],
                    "" if r["days_overdue"] is None else r["days_overdue"],
                    "" if r["days_late"] is None else r["days_late"],
                    r["status"],
                    _safe_csv_cell(r["notes"]),
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=transmittals-{contract_id}.csv"},
        )

"""Snagging / punch list screen (same register as defect notices)."""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_STATUS_AR = {
    "open": "مفتوح — open",
    "ready": "جاهز لإعادة الفحص — ready for reinspection",
    "closed": "اتقفل بعد إعادة فحص ناجحة — closed after passed reinspection",
    "withdrawn": "مسحوب بسبب — withdrawn with reason",
}


class SnaggingMixin(PageHost):
    def snagging_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        today = date.today()
        snags = self.store.list_snags(contract_id)
        totals = self.store.snag_totals(contract_id, today)
        by_location = "، ".join(f"{esc(k)}: {v}" for k, v in sorted(totals["by_location"].items()))
        by_party = "، ".join(f"{esc(k)}: {v}" for k, v in sorted(totals["by_party"].items()))
        overdue = ""
        if totals["overdue_refs"]:
            overdue = (
                "<p class='warn'>عدّى ميعادها ولسه واقفة — overdue: " + esc(", ".join(totals["overdue_refs"])) + "</p>"
            )
        blocks = []
        for s in snags:
            forms = ""
            if s["status"] == "open":
                forms = f"""
<form method='post' action='/snags/{s["id"]}/ready'>
<input name='ready_date' placeholder='جاهز YYYY-MM-DD' required>
<button>جاهز لإعادة الفحص — Mark ready for reinspection</button></form>
<form method='post' action='/snags/{s["id"]}/withdraw'>
<input name='reason' placeholder='سبب السحب' required>
<button class='secondary'>اسحب بسبب — Withdraw</button></form>"""
            elif s["status"] == "ready":
                forms = f"""
<form method='post' action='/snags/{s["id"]}/reinspect'>
<select name='outcome' required>
<option value=''>نتيجة إعادة الفحص — outcome</option>
<option value='pass'>ناجحة — pass, close</option>
<option value='fail'>راسبة — fail, back open</option></select>
<input name='reinspection_date' placeholder='YYYY-MM-DD' required>
<input name='reinspector' placeholder='مين فحص — reinspector' required>
<input name='reason' placeholder='سبب الرسوب لو رسبت'>
<button>سجل إعادة الفحص — Record reinspection</button></form>
<form method='post' action='/snags/{s["id"]}/withdraw'>
<input name='reason' placeholder='سبب السحب' required>
<button class='secondary'>اسحب بسبب — Withdraw</button></form>"""
            elif s["status"] == "closed":
                forms = f"""
<form method='post' action='/snags/{s["id"]}/reopen'>
<input name='reason' placeholder='حقيقة جديدة' required>
<button class='secondary'>افتح تاني بسبب — Reopen</button></form>"""
            else:
                forms = f"""
<form method='post' action='/snags/{s["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            if s["status"] in ("open", "ready"):
                forms += f"""
<form method='post' action='/snags/{s["id"]}/correct'>
<input name='location' value='{esc(s["location"])}' required>
<input name='responsible_party' value='{esc(s["responsible_party"])}' required>
<input name='due_date' value='{esc(s["repair_deadline"])}' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح المكان/المسؤول/الميعاد — Correct</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(s["number"])} — {esc(s["description"])}</h2>
<p>الحالة Status: <strong>{_STATUS_AR[s["status"]]}</strong><br>
المكان Location: {esc(s["location"])} | المسؤول Responsible: {esc(s["responsible_party"])}<br>
اترفع Raised: {esc(s["notice_date"])} | الميعاد Due: {esc(s["repair_deadline"])}
{f"<br>جاهز Ready: {esc(s['ready_date'])}" if s["ready_date"] else ""}
{f"<br>آخر إعادة فحص Last reinspection: {esc(s['reinspection_date'])} ({esc(s['reinspector'])})، عدد مرات الفحص {s['reinspection_count']}" if s["reinspection_date"] else ""}</p>
{forms}
<p><small>{esc(s["history"])}</small></p></div>""")
        body = f"""
<h1>قائمة الملاحظات قبل التسليم — Snagging / punch list</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/snagging.csv'>تصدير CSV — Export</a></p>
<p>المهندس بيلف على الشغل قبل التسليم ويسجل اللي ناقص أو مش مظبوط
بمكانه والطرف المسؤول عن إصلاحه وميعاد بيكتبه هو — البرنامج ما
بيخترعش ميعاد ولا بيفرض فترة. المسؤول يعلّم البند جاهز، وإعادة
الفحص يا تقفله يا ترجّعه مفتوح بسبب وعدد مرات الفحص محفوظ. دي
قائمة قبل التسليم، مش إخطارات عيوب GCC 38: البند المفتوح هنا ما
بيوقفش صرف المحتجز ولا بيمد فترة الضمان.
(The pre-handover punch list by location and responsible party,
due dates written by the user; reinspection closes or reopens.
Open snags do not block retention — that gate is GCC 38 defect
notices only.)</p>
<p>واقفة Standing: {totals["open"]} (جاهزة {totals["ready"]}) |
مقفولة Closed: {totals["closed"]} | مسحوبة Withdrawn: {totals["withdrawn"]} |
عدّى ميعادها Overdue: {totals["overdue"]}<br>
حسب المكان By location: {by_location or "—"}<br>
حسب المسؤول By responsible party: {by_party or "—"}</p>
{overdue}
{"".join(blocks) or "<p>لسه مفيش بنود ملاحظات مسجلة.</p>"}
<div class='card'><h2>بند جديد — New snag</h2>
<form method='post' action='/contracts/{contract_id}/snagging'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المكان Location *</label><input name='location' required></div>
<div><label>البيان Description *</label><input name='description' required></div>
<div><label>المسؤول Responsible party *</label><input name='responsible_party' required></div>
<div><label>تاريخ الرفع Raised *</label>
<input name='raised_date' placeholder='YYYY-MM-DD' required></div>
<div><label>الميعاد Due *</label>
<input name='due_date' placeholder='YYYY-MM-DD' required></div>
</div><button>سجل البند — Record snag</button></form></div>"""
        return page("قائمة الملاحظات", body)

    def create_snag(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {
            k: _first(form, k)
            for k in ("reference", "location", "description", "responsible_party", "raised_date", "due_date")
        }
        try:
            self.store.create_snag(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/snagging")
        self.store.audit(contract_id, "snag", f"{fields['reference']} {fields['location']}")
        return redirect(f"/contracts/{contract_id}/snagging")

    def snag_action(self, snag_id: int, form: Form, action: str) -> Response:
        snag = self.store.get_defect_notice(snag_id)
        if not snag or snag["kind"] != "snag":
            return error_page(["snag not found"], status=404)
        back = f"/contracts/{snag['contract_id']}/snagging"
        try:
            if action == "ready":
                self.store.mark_snag_ready(snag_id, {"ready_date": _first(form, "ready_date")})
            elif action == "reinspect":
                self.store.reinspect_snag(
                    snag_id,
                    {k: _first(form, k) for k in ("outcome", "reinspection_date", "reinspector", "reason")},
                )
            elif action == "withdraw":
                self.store.set_snag_status(snag_id, "withdrawn", _first(form, "reason"))
            elif action in ("restore", "reopen"):
                self.store.set_snag_status(snag_id, "open", _first(form, "reason"))
            elif action == "correct":
                self.store.correct_snag(
                    snag_id,
                    {k: _first(form, k) for k in ("location", "responsible_party", "due_date", "reason")},
                )
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown snag action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(snag["contract_id"], f"snag_{action}", snag["number"])
        return redirect(back)

    def snagging_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "location",
                "description",
                "responsible_party",
                "raised_date",
                "due_date",
                "status",
                "ready_date",
                "reinspection_date",
                "reinspector",
                "reinspection_count",
            ]
        )
        for s in self.store.list_snags(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(s["number"]),
                    _safe_csv_cell(s["location"]),
                    _safe_csv_cell(s["description"]),
                    _safe_csv_cell(s["responsible_party"]),
                    s["notice_date"],
                    s["repair_deadline"],
                    s["status"],
                    s["ready_date"],
                    s["reinspection_date"],
                    _safe_csv_cell(s["reinspector"]),
                    s["reinspection_count"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=snagging-{contract_id}.csv"},
        )

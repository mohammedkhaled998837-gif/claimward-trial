"""Concrete cube / material QC test register screen."""

from __future__ import annotations

from typing import Any

from ..store_qc_tests import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import csv_open

_VERDICT_AR = {
    "pass": "ناجح — pass",
    "fail": "راسب — fail",
    "pending": "النتيجة لسه ما جتش — pending",
}


class QcTestsMixin(PageHost):
    def qc_tests_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        tests = self.store.list_qc_tests(contract_id)
        totals = self.store.qc_test_totals(contract_id)
        by_item = "، ".join(
            f"{esc(code)}: {v['standing']} (راسب {v['failed']})" for code, v in sorted(totals["by_item"].items())
        )
        failed = ""
        if totals["failed_refs"]:
            failed = "<p class='warn'>اختبارات راسبة واقفة — failed: " + esc(", ".join(totals["failed_refs"])) + "</p>"
        blocks = []
        for t in tests:
            forms = ""
            if t["status"] == "standing" and t["verdict"] == "pending":
                forms = f"""
<form method='post' action='/qc-tests/{t["id"]}/result'>
<input name='measured_value' placeholder='القيمة المقاسة — measured' required>
<input name='test_date' placeholder='تاريخ الاختبار YYYY-MM-DD' required>
<button>سجل النتيجة — Record result</button></form>"""
            if t["status"] == "standing":
                forms += f"""
<form method='post' action='/qc-tests/{t["id"]}/correct'>
<input name='measured_value' placeholder='قيمة مصححة — corrected measured' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/qc-tests/{t["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/qc-tests/{t["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            comparison = "على الأقل at least" if t["comparison"] == "at_least" else "على الأكثر at most"
            measured = (
                f"{esc(t['measured_value'])} {esc(t['unit'])}"
                f" (فرق margin {t['margin']:+}"
                + (
                    f"، {t['percent_of_required']}% من المطلوب of required)"
                    if t["percent_of_required"] is not None
                    else ")"
                )
                if t["measured_value"]
                else "لسه — not recorded yet"
            )
            blocks.append(f"""
<div class='card'><h2>{esc(t["reference"])} — {esc(t["material"])}</h2>
<p>الحكم Verdict: <strong>{_VERDICT_AR[t["verdict"]]}</strong>
{f" (ملغي — {esc(t['status'])})" if t["status"] != "standing" else ""}<br>
بند المقايسة BOQ item: {esc(t["boq_code"])} | المكان Location: {esc(t["location"])}<br>
المطلوب من المواصفات Required: {comparison} {esc(t["required_value"])} {esc(t["unit"])}<br>
المقاس Measured: {measured}<br>
العينة Sample: {esc(t["sample_date"])}
{f" | الاختبار Test: {esc(t['test_date'])}" if t["test_date"] else ""}</p>
{forms}
<p><small>{esc(t["history"])}</small></p></div>""")
        body = f"""
<h1>اختبارات الجودة — مكعبات خرسانة ومواد — QC tests</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/qc-tests.csv'>تصدير CSV — Export</a></p>
<p>المهندس بيسجل اختبارات الجودة الروتينية (مكعبات خرسانة، هبوط،
حديد، طوب) مربوطة ببند المقايسة، والقيمة المطلوبة ووحدتها بيكتبهم
من المواصفات بنفسه — البرنامج ما بيخترعش مقاومة ولا حد، والخانة
الفاضية بتترفض باسمها. المقارنة بتتختار صراحة: على الأقل لحد أدنى
زي مقاومة المكعبات، أو على الأكثر لحد أقصى زي الهبوط. المقاس
الفاضي يعني النتيجة لسه ما جتش والاختبار pending، ولما تتسجل
الحكم والفرق بيتحسبوا من القيم المكتوبة. دي اختبارات جودة روتينية،
مش تعليمات كشف عيوب GCC 37.1 اللي مدير المشروع بيصدرها.
(Routine QC tests linked to a BOQ item; the required value and unit
are written from the specification, the comparison is chosen
explicitly, a blank measured value is pending, and pass/fail with
the margin follows the written values.)</p>
<p>واقفة Standing: {totals["standing"]} | ناجحة Passed: {totals["passed"]} |
راسبة Failed: {totals["failed"]} | منتظرة Pending: {totals["pending"]} |
ملغية Cancelled: {totals["cancelled"]}<br>
حسب البند By BOQ item: {by_item or "—"}</p>
{failed}
{"".join(blocks) or "<p>لسه مفيش اختبارات جودة مسجلة.</p>"}
<div class='card'><h2>اختبار جديد — New QC test</h2>
<form method='post' action='/contracts/{contract_id}/qc-tests'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المادة Material *</label>
<input name='material' placeholder='مكعبات خرسانة — concrete cubes' required></div>
<div><label>بند المقايسة BOQ item *</label><input name='boq_code' required></div>
<div><label>المكان Location *</label><input name='location' required></div>
<div><label>تاريخ العينة Sample date *</label>
<input name='sample_date' placeholder='YYYY-MM-DD' required></div>
<div><label>تاريخ الاختبار Test date</label>
<input name='test_date' placeholder='YYYY-MM-DD'></div>
<div><label>المطلوب من المواصفات Required value *</label>
<input name='required_value' required></div>
<div><label>الوحدة Unit *</label><input name='unit' placeholder='MPa' required></div>
<div><label>المقارنة Comparison *</label>
<select name='comparison' required>
<option value=''>اختار — choose</option>
<option value='at_least'>على الأقل — at least (minimum)</option>
<option value='at_most'>على الأكثر — at most (maximum)</option></select></div>
<div><label>المقاس Measured (فاضي = النتيجة لسه)</label>
<input name='measured_value'></div>
</div><button>سجل الاختبار — Record test</button></form></div>"""
        return page("اختبارات الجودة", body)

    def create_qc_test(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_qc_test(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/qc-tests")
        self.store.audit(contract_id, "qc_test", f"{fields['reference']} {fields['boq_code']}")
        return redirect(f"/contracts/{contract_id}/qc-tests")

    def qc_test_action(self, test_id: int, form: Form, action: str) -> Response:
        test = self.store.get_qc_test(test_id)
        if not test:
            return error_page(["QC test not found"], status=404)
        back = f"/contracts/{test['contract_id']}/qc-tests"
        try:
            if action == "result":
                self.store.record_qc_result(
                    test_id,
                    {k: _first(form, k) for k in ("measured_value", "test_date")},
                )
            elif action == "correct":
                self.store.correct_qc_test(
                    test_id,
                    {k: _first(form, k) for k in ("measured_value", "reason")},
                )
            elif action == "cancel":
                self.store.set_qc_test_status(test_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_qc_test_status(test_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown QC test action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(test["contract_id"], f"qc_test_{action}", test["reference"])
        return redirect(back)

    def qc_tests_csv(self, contract_id: int) -> Response:
        out, writer, error = csv_open(self.store, contract_id)
        if error is not None:
            return error
        writer.writerow(
            [
                "reference",
                "material",
                "boq_item",
                "location",
                "sample_date",
                "test_date",
                "required_value",
                "unit",
                "comparison",
                "measured_value",
                "verdict",
                "margin",
                "percent_of_required",
                "status",
            ]
        )
        for t in self.store.list_qc_tests(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(t["reference"]),
                    _safe_csv_cell(t["material"]),
                    _safe_csv_cell(t["boq_code"]),
                    _safe_csv_cell(t["location"]),
                    t["sample_date"],
                    t["test_date"],
                    t["required_value"],
                    _safe_csv_cell(t["unit"]),
                    t["comparison"],
                    t["measured_value"],
                    t["verdict"],
                    "" if t["margin"] is None else str(t["margin"]),
                    "" if t["percent_of_required"] is None else str(t["percent_of_required"]),
                    t["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=qc-tests-{contract_id}.csv"},
        )

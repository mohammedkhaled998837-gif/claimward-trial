"""Defect-test instruction register page (SPD GCC 37.1)."""

from __future__ import annotations

from ..money import fmt
from ..store_defect_tests import defect_test_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect


class DefectTestsMixin(PageHost):
    def defect_tests_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        tests = self.store.list_defect_tests(contract_id)
        totals = self.store.defect_test_totals(contract_id)
        totals_html = "".join(
            f"<tr><td>{esc(currency)}</td>"
            f"<td class='num'>{fmt(bucket['contractor_borne'])}</td>"
            f"<td class='num'>{fmt(bucket['compensation_event'])}</td>"
            f"<td class='num'>{bucket['pending']}</td></tr>"
            for currency, bucket in sorted(totals.items())
        )
        blocks = []
        for test in tests:
            bearer, amount = defect_test_standing(test)
            if test["result"]:
                result_text = (
                    f"النتيجة Result: <strong>{esc(test['result'])}</strong> "
                    f"{esc(test['result_date'])} | تكلفة الاختبار Test cost: "
                    f"<span class='num'>{fmt(test['test_cost'])}</span> | "
                    f"العينات Samples: <span class='num'>{fmt(test['samples_cost'])}</span> | "
                    f"الإجمالي Total: <span class='num'>{fmt(amount)}</span> "
                    f"{esc(test['currency'])}"
                )
                result_form = f"""
<form method='post' action='/defect-tests/{test["id"]}/withdraw-result'>
<input name='reason' placeholder='سبب سحب النتيجة Reason' required>
<button class='secondary'>اسحب النتيجة بسبب — Withdraw result</button></form>"""
            else:
                result_text = "لسه مفيش نتيجة — no result yet (pending)"
                result_form = f"""
<form method='post' action='/defect-tests/{test["id"]}/result'>
<div class='grid'>
<div><label>النتيجة Result *</label>
<select name='result' required>
<option value=''>اختر — choose</option>
<option value='defect'>عيب موجود — defect found</option>
<option value='no_defect'>مفيش عيب — no defect</option>
</select></div>
<div><label>تاريخ النتيجة Result date *</label>
<input name='result_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>تكلفة الاختبار Test cost *</label>
<input name='test_cost' required></div>
<div><label>تكلفة العينات Samples cost * (اكتب 0 لو مفيش)</label>
<input name='samples_cost' required></div>
</div>
<button class='secondary'>سجل النتيجة — Record result</button></form>"""
            action_name = "cancel" if test["status"] == "standing" else "restore"
            action_label = (
                "الغِ الاختبار بسبب — Cancel test" if action_name == "cancel" else "استرجع الاختبار بسبب — Restore test"
            )
            blocks.append(f"""
<div class='card'><h2>اختبار Test {esc(test["reference"])}</h2>
<p>تاريخ تعليمات مدير المشروع Instruction date:
{esc(test["instruction_date"])} |
العملة Currency: {esc(test["currency"])} |
الحالة Status: <strong>{esc(test["status"])}</strong><br>
{esc(test["work_description"])}<br>
{result_text}<br>
مين يتحمل Who bears: <strong>{esc(bearer)}</strong></p>
{result_form}
<form method='post' action='/defect-tests/{test["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(test["history"])}</small></p></div>""")
        body = f"""
<h1>اختبارات كشف العيوب — Defect tests</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو مدير المشروع طلب اختبار مش منصوص عليه في المواصفات عشان
يتأكد إن شغل فيه عيب، والاختبار بيّن إن فيه عيب، المقاول يدفع
تكلفة الاختبار والعينات؛ ولو مفيش عيب، الاختبار يبقى حدث تعويض
Compensation Event (GCC 37.1). سجّل كل تعليمات اختبار ونتيجتها
وتكلفتها هنا؛ مين يتحمل بيتبع النتيجة المسجلة، والاختبار اللي
لسه مالوش نتيجة بيظهر pending وتكلفته مش متوزعة. المصدر: World
Bank SPD Small Works GCC 37.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Defect found: contractor pays test and samples; no defect: the
test is a Compensation Event.)</p>
<div class='card'><h2>الإجماليات — Totals by currency</h2>
<table><tr><th>العملة Currency</th>
<th>على المقاول Contractor-borne</th>
<th>حدث تعويض Compensation Event</th>
<th>لسه pending</th></tr>
{totals_html or "<tr><td colspan='4'>لسه مفيش اختبارات — no tests yet.</td></tr>"}
</table></div>
{"".join(blocks) or "<p>لسه مفيش تعليمات اختبار — no defect-test instructions yet.</p>"}
<div class='card'><h2>تعليمات اختبار جديدة — New test instruction</h2>
<form method='post' action='/contracts/{contract_id}/defect-tests'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ التعليمات Instruction date *</label>
<input name='instruction_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
</div>
<label>الشغل المطلوب فحصه Work to check *</label>
<textarea name='work_description' rows='3' required></textarea>
<button>سجل التعليمات — Record instruction</button></form></div>"""
        return page("اختبارات كشف العيوب", body)

    def create_defect_test(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ("reference", "instruction_date", "work_description", "currency")}
        try:
            self.store.create_defect_test(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/defect-tests")
        self.store.audit(contract_id, "defect_test", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/defect-tests")

    def defect_test_action(self, test_id: int, form: Form, action: str) -> Response:
        row = self.store.get_defect_test(test_id)
        if not row:
            return error_page(["defect test not found"], status=404)
        try:
            if action == "result":
                fields = {k: _first(form, k) for k in ("result", "result_date", "test_cost", "samples_cost")}
                self.store.record_defect_test_result(test_id, fields)
            elif action == "withdraw-result":
                self.store.withdraw_defect_test_result(test_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_defect_test_status(test_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown defect test action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/defect-tests")
        self.store.audit(row["contract_id"], f"defect_test_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/defect-tests")

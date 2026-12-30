"""Health and safety register page (SPD GCC 18.1-18.2)."""

from __future__ import annotations

from typing import Any

from ..store_health_safety import DUTIES, ENTRY_FIELDS, KINDS, health_safety_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class HealthSafetyMixin(PageHost):
    def health_safety_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "health-safety", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_health_safety(contract_id)
        totals = self.store.health_safety_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان الواجبات والبلاغات المفتوحة "
                "المتأخرة تتحكم عليها؛ من غيره مفيش حكم بالتأخير. "
                "(Choose an as_of date to judge overdue open duties and "
                "reports; without one no overdue judgement is made.)</p>"
            )
            overdue = "—"
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
            overdue = str(totals["overdue"])
        blocks = [self._health_safety_block(row) for row in rows]
        duty_options = "".join(f"<option value='{code}'>{esc(label)}</option>" for code, label in DUTIES.items())
        body = f"""
<h1>الصحة والسلامة — Health and safety</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول مسؤول عن سلامة كل الأنشطة في الموقع (GCC 18.1)،
وعليه واجبات الصحة والسلامة (أ)–(ل) في GCC 18.2: الالتزام
باللوائح والقوانين وبنود العقد، والعناية بمن لهم حق التواجد
في الموقع، وإخلاء الموقع من العوائق غير الضرورية، وتوفير
الأسوار والإضاءة والدخول الآمن والحراسة لحد شهادة الإتمام،
وتدريب العاملين وحفظ سجلات التدريب، وإشراك العاملين وتوفير
معدات الوقاية من غير تكلفة عليهم، ووضع إجراءات للإبلاغ عن
الأوضاع غير الآمنة والانسحاب من الخطر الجسيم الوشيك، وعدم
إلزام من انسحب بالعودة قبل إجراء علاجي ضروري وعدم الانتقام
منه، والتعاون لما غيره يشتغل في الموقع أو جنبه، ونظام مراجعة
منتظمة (كل ستة شهور على الأقل) لأداء الصحة والسلامة وبيئة
العمل. وبشرط GCC 16.2 المقاول بيقدم لمدير المشروع للاعتماد
دليل صحة وسلامة معمول للأعمال والموقع. سجّل كل واقعة بنوعها
مختار صراحة من غير افتراضي: دليل، أو واجب بحرفه، أو بلاغ
وضع غير آمن مع اختيار صريح هل الشخص انسحب ولا لأ.
المصدر: World Bank SPD Small Works GCC 18.1-18.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor is responsible for the safety of all
activities on the Site and shall carry out the GCC 18.2
(a)-(l) duties, submit a health and safety manual to the PM
for approval, and never require personnel who removed
themselves from serious danger to return before necessary
remedial action.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/health-safety'>
<label>تاريخ العرض As of</label>
<input name='as_of' placeholder='YYYY-MM-DD أو DD/MM/YYYY'>
<button class='secondary'>اعرض عند التاريخ — Judge at date</button></form>
<table><tr><th>واقفة Standing</th><th>أدلة Manuals</th>
<th>معتمدة Approved</th><th>مستنية اعتماد Awaiting approval</th>
<th>واجبات Duties</th><th>واجبات خلصت Done</th>
<th>واجبات مفتوحة Open</th><th>بلاغات غير آمن Unsafe reports</th>
<th>بلاغات مفتوحة Unsafe open</th><th>منسحبين لسه Workers away</th>
<th>رجعوا Returned</th><th>متأخر Overdue</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["manuals"]}</td>
<td class='num'>{totals["manuals_approved"]}</td>
<td class='num'>{totals["manuals_awaiting_approval"]}</td>
<td class='num'>{totals["duties"]}</td>
<td class='num'>{totals["duties_done"]}</td>
<td class='num'>{totals["duties_open"]}</td>
<td class='num'>{totals["unsafe_reports"]}</td>
<td class='num'>{totals["unsafe_open"]}</td>
<td class='num'>{totals["workers_away"]}</td>
<td class='num'>{totals["returned"]}</td>
<td class='num'>{overdue}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش وقائع — no entries yet.</p>"}
<div class='card'><h2>واقعة جديدة — New entry</h2>
<form method='post' action='/contracts/{contract_id}/health-safety'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='manual'>دليل صحة وسلامة — manual</option>
<option value='duty'>واجب GCC 18.2 — duty</option>
<option value='unsafe_report'>بلاغ وضع غير آمن — unsafe report</option>
</select></div>
<div><label>حرف الواجب Duty letter (duty only)</label>
<select name='duty_code'>
<option value=''>اختر — choose</option>
{duty_options}
</select></div>
<div><label>الشخص انسحب؟ Removed themselves (unsafe only)</label>
<select name='worker_removed'>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه انسحب — yes</option>
<option value='no'>لأ — no</option>
</select></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>تاريخ التسجيل/التقديم Recorded/submitted *</label>
<input name='recorded_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>ميعاد الاستحقاق Due date</label>
<input name='due_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>المسؤول Responsible person *</label>
<input name='responsible_person' required></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل الواقعة — Record entry</button></form></div>"""
        return page("الصحة والسلامة", body)

    def _health_safety_block(self, row: dict[str, Any]) -> str:
        forms = []
        if row["kind"] == "manual":
            if row["approval_date"]:
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/withdraw-approval'>
<input name='reason' placeholder='سبب سحب الاعتماد Reason' required>
<button class='secondary'>اسحب اعتماد الدليل بسبب — Withdraw approval</button></form>""")
            else:
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/approve-manual'>
<div class='grid'>
<div><label>تاريخ اعتماد مدير المشروع PM approval date *</label>
<input name='approval_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مرجع الاعتماد Approval reference *</label>
<input name='approval_reference' required></div>
</div>
<button class='secondary'>سجل اعتماد الدليل — Record manual approval</button></form>""")
        else:
            if row["returned_date"]:
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/withdraw-return'>
<input name='reason' placeholder='سبب سحب العودة Reason' required>
<button class='secondary'>اسحب العودة بسبب — Withdraw return</button></form>""")
            elif row["completed_date"]:
                if row["kind"] == "unsafe_report" and row["worker_removed"] == "yes":
                    forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/record-return'>
<div><label>تاريخ العودة للعمل Returned date *</label>
<input name='returned_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<button class='secondary'>سجل العودة بعد العلاج — Record return</button></form>""")
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/withdraw-completion'>
<input name='reason' placeholder='سبب سحب الإتمام/العلاج Reason' required>
<button class='secondary'>اسحب الإتمام بسبب — Withdraw completion</button></form>""")
            else:
                forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/complete'>
<div class='grid'>
<div><label>تاريخ الإتمام/الإجراء العلاجي Completed date *</label>
<input name='completed_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>بواسطة Completed by *</label><input name='completed_by' required></div>
</div>
<button class='secondary'>سجل الإتمام/العلاج — Record completion</button></form>""")
        if not (row["approval_date"] or row["completed_date"] or row["returned_date"]):
            forms.append(f"""
<form method='post' action='/health-safety/{row["id"]}/correct'>
<div class='grid'>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>المكان Place *</label>
<input name='place' value='{esc(row["place"])}' required></div>
<div><label>المسؤول Responsible *</label>
<input name='responsible_person' value='{esc(row["responsible_person"])}' required></div>
<div><label>الاستحقاق Due date</label>
<input name='due_date' value='{esc(row["due_date"] or "")}'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الواقعة — Correct entry</button></form>""")
        duty = f" | {esc(DUTIES[row['duty_code']])}" if row["duty_code"] else ""
        removed = f" | removed themselves: {esc(row['worker_removed'])}" if row["worker_removed"] else ""
        due = f" | due {esc(row['due_date'])}" if row["due_date"] else ""
        return f"""
<div class='card'><h2>واقعة Entry {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])}{duty}{removed} |
{esc(row["place"])} | recorded {esc(row["recorded_date"])}{due}<br>
{esc(row["description"])}<br>
المسؤول Responsible: {esc(row["responsible_person"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(health_safety_standing(row))}</strong></p>
{entry_card_tail("health-safety", row, forms, "الغِ الواقعة بسبب — Cancel entry", "استرجع الواقعة بسبب — Restore entry")}"""

    def create_health_safety(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_health_safety(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/health-safety")
        self.store.audit(contract_id, "health_safety", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/health-safety")

    def health_safety_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_health_safety(entry_id)
        if not row:
            return error_page(["health and safety entry not found"], status=404)
        try:
            if action == "approve-manual":
                fields = {k: _first(form, k) for k in ("approval_date", "approval_reference")}
                self.store.approve_health_safety_manual(entry_id, fields)
            elif action == "withdraw-approval":
                self.store.withdraw_health_safety_approval(entry_id, _first(form, "reason"))
            elif action == "complete":
                fields = {k: _first(form, k) for k in ("completed_date", "completed_by")}
                self.store.complete_health_safety(entry_id, fields)
            elif action == "withdraw-completion":
                self.store.withdraw_health_safety_completion(entry_id, _first(form, "reason"))
            elif action == "record-return":
                fields = {"returned_date": _first(form, "returned_date")}
                self.store.record_health_safety_return(entry_id, fields)
            elif action == "withdraw-return":
                self.store.withdraw_health_safety_return(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {
                    k: _first(form, k) for k in ("description", "place", "responsible_person", "due_date", "reason")
                }
                self.store.correct_health_safety(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_health_safety_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown health and safety action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/health-safety")
        self.store.audit(row["contract_id"], f"health_safety_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/health-safety")

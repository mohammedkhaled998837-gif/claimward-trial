"""Child labor engagement-check register page (SPD GCC 9.4.15)."""

from __future__ import annotations

from typing import Any

from ..store_child_labor import EMPLOYERS, ENTRY_FIELDS, HAZARDOUS_CATEGORIES, child_labor_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("monitoring_state", "monitoring_date", "monitoring_note", "reason")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class ChildLaborMixin(PageHost):
    def child_labor_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_child_labor(contract_id)
        totals = self.store.child_labor_totals(contract_id)
        blocks = [self._child_labor_block(row) for row in rows]
        body = f"""
<h1>فحص تشغيل الأطفال — Child labor checks</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول، شامل مقاولينه من الباطن، مايشغّلش طفل تحت 14 سنة
إلا لو القانون الوطني حدد سن أكبر وهو السن الأدنى، ومايشغّلش
طفل بين السن الأدنى و18 في شغل خطر أو يعطّل تعليمه أو يضر
صحته أو نموه، وبس بعد تقييم مخاطر مناسب بموافقة مدير المشروع
ومراقبة منتظمة منه للصحة وظروف الشغل وساعاته (GCC 9.4.15).
كل سجل فحص تشغيل واحد: صاحب الشغل مختار صراحة مقاول أو
مقاول من الباطن، والاسم والسن بسنين كاملة والسن الأدنى من
القانون الوطني ومرجع القانون زي ما اتكتب من غير قانون
بيتخترع (سن أدنى تحت 14 بيترفض مسمّيًا حد البند)، والشغل
والمكان وتاريخ الفحص. النتيجة مختارة صراحة: اتشغّل أو ما
اتشغّلش من غير افتراضي؛ التشغيل تحت السن الأدنى بيترفض
مسمّيًا GCC 9.4.15 ويتسجل ما اتشغّلش، وتشغيل اللي بين السن
الأدنى و18 في فئة خطرة (أ)-(و) من كلمات البند بيترفض، ومن
غير تقييم مخاطر اتعمل بتاريخه ومرجع موافقة مدير المشروع
بيترفض. المراقبة مختارة صراحة: اتراقب بتاريخ وملاحظة صحة
وظروف وساعات، أو لسه ما اتراقبش وبيتمسّى للقاصر المتشغّل.
المصدر: World Bank SPD Small Works GCC 9.4.15
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor, including its Subcontractors, shall not employ
or engage a child under the age of 14 unless the national law
specifies a higher minimum age; a child between the minimum age
and 18 shall not be engaged in hazardous work, and only after
an appropriate risk assessment with the Project Manager's
approval, subject to regular monitoring, GCC 9.4.15.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتشغّل Engaged</th>
<th>ما اتشغّلش Not engaged</th><th>قاصر متشغّل Engaged minors</th>
<th>بالغ متشغّل Engaged adults</th><th>اتراقب Monitored</th>
<th>قاصر لسه ما اتراقبش Minor not yet monitored</th>
<th>فئة خطرة Hazardous</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["engaged"]}</td>
<td class='num'>{totals["not_engaged"]}</td>
<td class='num'>{totals["engaged_minors"]}</td>
<td class='num'>{totals["engaged_adults"]}</td>
<td class='num'>{totals["monitored"]}</td>
<td class='num'>{totals["minor_not_monitored"]}</td>
<td class='num'>{totals["hazardous"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش فحوصات — no checks yet.</p>"}
<div class='card'><h2>فحص جديد — New check</h2>
<form method='post' action='/contracts/{contract_id}/child-labor'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>صاحب الشغل Employer *</label>
<select name='employer' required>
<option value=''>اختر — choose</option>{_options(EMPLOYERS)}
</select></div>
<div><label>الاسم Person name *</label><input name='person_name' required></div>
<div><label>السن بسنين كاملة Age in whole years *</label>
<input name='age_years' inputmode='numeric' required></div>
<div><label>السن الأدنى Minimum age *</label>
<input name='minimum_age' inputmode='numeric' required></div>
<div><label>القانون الوطني National law reference *</label>
<input name='national_law' required></div>
<div><label>الشغل Work *</label><input name='work' required></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>تاريخ الفحص Check date *</label>
<input name='check_date' type='date' required></div>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>
<option value='engaged'>اتشغّل — engaged</option>
<option value='not_engaged'>ما اتشغّلش — not engaged</option></select></div>
<div><label>الفئة الخطرة Hazardous category *</label>
<select name='hazardous_category' required>
<option value=''>اختر — choose</option>{_options(HAZARDOUS_CATEGORIES)}
</select></div>
<div><label>تقييم المخاطر Risk assessment *</label>
<select name='risk_assessment_state' required>
<option value=''>اختر — choose</option>
<option value='conducted'>اتعمل — conducted</option>
<option value='not_conducted'>ما اتعملش — not conducted</option></select></div>
<div><label>تاريخ التقييم Risk assessment date</label>
<input name='risk_assessment_date' type='date'></div>
<div><label>مرجع موافقة مدير المشروع PM approval reference</label>
<input name='pm_approval_reference'></div>
<div><label>المراقبة Monitoring *</label>
<select name='monitoring_state' required>
<option value=''>اختر — choose</option>
<option value='monitored'>اتراقب — monitored</option>
<option value='not_yet'>لسه ما اتراقبش — not yet monitored</option></select></div>
<div><label>تاريخ المراقبة Monitoring date</label>
<input name='monitoring_date' type='date'></div>
<div><label>ملاحظة المراقبة Monitoring note (health/conditions/hours)</label>
<input name='monitoring_note'></div>
</div>
<button>سجل الفحص — Record check</button></form></div>"""
        return page("فحص تشغيل الأطفال", body)

    def _child_labor_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>فحص Check {esc(row["reference"])} — {esc(row["person_name"])}</h2>
<p>صاحب الشغل Employer: {esc(EMPLOYERS[row["employer"]])} |
السن Age {row["age_years"]} | السن الأدنى Minimum {row["minimum_age"]} |
{esc(row["national_law"])}<br>
{esc(row["work"])} | {esc(row["place"])} |
فحص Checked {esc(row["check_date"])}<br>
الفئة الخطرة Hazardous: {esc(HAZARDOUS_CATEGORIES[row["hazardous_category"]])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(child_labor_standing(row))}</strong></p>
<form method='post' action='/child-labor/{row["id"]}/correct'>
<div class='grid'>
<div><label>المراقبة Monitoring *</label>
<select name='monitoring_state' required>
<option value=''>اختر — choose</option>
<option value='monitored'>اتراقب — monitored</option>
<option value='not_yet'>لسه ما اتراقبش — not yet monitored</option></select></div>
<div><label>تاريخ المراقبة Monitoring date</label>
<input name='monitoring_date' type='date'></div>
<div><label>ملاحظة المراقبة Monitoring note</label>
<input name='monitoring_note'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المراقبة — Correct monitoring</button></form>
<form method='post' action='/child-labor/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_child_labor(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_child_labor(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/child-labor")
        self.store.audit(contract_id, "child_labor", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/child-labor")

    def child_labor_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_child_labor(entry_id)
        if not row:
            return error_page(["child labor entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_child_labor(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_child_labor_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown child labor action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/child-labor")
        self.store.audit(row["contract_id"], f"child_labor_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/child-labor")

"""Forced labor register page (SPD GCC 9.4.14)."""

from __future__ import annotations

from typing import Any

from ..store_forced_labor import EMPLOYERS, ENTRY_FIELDS, INCIDENT_FORMS, forced_labor_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "review_state",
    "review_date",
    "review_outcome",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class ForcedLaborMixin(PageHost):
    def forced_labor_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_forced_labor(contract_id)
        totals = self.store.forced_labor_totals(contract_id)
        blocks = [self._forced_labor_block(row) for row in rows]
        body = f"""
<h1>العمالة القسرية — Forced labor</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول، شامل مقاولين الباطن، مايشغّلش عمالة قسرية: شغل مش
طوعي بيُفرض تحت تهديد القوة أو العقوبة، شامل العمالة المقيّدة
أو المرتبطة بدين. ومايتشغّلش حد كان ضحية اتجار بالأشخاص زي ما
البند بيعرّفه (GCC 9.4.14). كل سجل إجراء ضبط تشغيل واحد: صاحب
الشغل مختار صراحة (مقاول أو مقاول باطن) من غير افتراضي، ومجموعة
العمال والمكان وإجراء الضبط مكتوبين زي ما هم. حالة المراجعة
مختارة صراحة: اتراجعت بتاريخ ونتيجة، أو لسه ما اتراجعتش وبتتمسّى
كده ومفيش فترة مراجعة بتتخترع. وحالة الحادثة مختارة صراحة: مفيش،
أو حصلت بصورتها من كلمتي البند (عمالة قسرية أو اتجار) وتاريخها
ووصفها والإجراء المتاخد وبتتمسّى ضد البند.
المصدر: World Bank SPD Small Works GCC 9.4.14
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor, including its Subcontractors, shall not employ
or engage forced labor, and no persons shall be employed who
have been subject to trafficking, GCC 9.4.14.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتراجعت Reviewed</th>
<th>لسه ما اتراجعتش Not yet reviewed</th>
<th>حوادث Incidents</th><th>مفيش حادثة No incident</th>
<th>مقاول Contractor</th><th>مقاول باطن Subcontractor</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["reviewed"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["incidents"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["subcontractor"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش إجراءات ضبط — no controls yet.</p>"}
<div class='card'><h2>إجراء ضبط جديد — New control</h2>
<form method='post' action='/contracts/{contract_id}/forced-labor'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>صاحب الشغل Employer *</label>
<select name='employer' required>
<option value=''>اختر — choose</option>{_options(EMPLOYERS)}
</select></div>
<div><label>مجموعة العمال Work group *</label><input name='work_group' required></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>إجراء الضبط Control measure *</label>
<input name='control_measure' required></div>
<div><label>تاريخ السريان Effective date *</label>
<input name='effective_date' type='date' required></div>
<div><label>حالة المراجعة Review state *</label>
<select name='review_state' required>
<option value=''>اختر — choose</option>
<option value='reviewed'>اتراجعت — reviewed</option>
<option value='not_yet'>لسه ما اتراجعتش — not yet reviewed</option></select></div>
<div><label>تاريخ المراجعة Review date</label>
<input name='review_date' type='date'></div>
<div><label>نتيجة المراجعة Review outcome</label><input name='review_outcome'></div>
<div><label>حالة الحادثة Incident state *</label>
<select name='incident_state' required>
<option value=''>اختر — choose</option>
<option value='none'>مفيش — none</option>
<option value='occurred'>حصلت — occurred</option></select></div>
<div><label>صورة الحادثة Incident form</label>
<select name='incident_form'>
<option value=''>اختر — choose</option>{_options(INCIDENT_FORMS)}
</select></div>
<div><label>تاريخ الحادثة Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>وصف الحادثة Incident description</label><input name='incident_description'></div>
<div><label>الإجراء المتاخد Action taken</label><input name='incident_action'></div>
</div>
<button>سجل إجراء الضبط — Record control</button></form></div>"""
        return page("العمالة القسرية", body)

    def _forced_labor_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>ضبط Control {esc(row["reference"])} — {esc(row["work_group"])}</h2>
<p>صاحب الشغل Employer: {esc(EMPLOYERS[row["employer"]])} |
{esc(row["place"])}<br>
إجراء الضبط Control measure: {esc(row["control_measure"])}<br>
ساري من Effective: {esc(row["effective_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(forced_labor_standing(row))}</strong></p>
<form method='post' action='/forced-labor/{row["id"]}/correct'>
<div class='grid'>
<div><label>حالة المراجعة Review state *</label>
<select name='review_state' required>
<option value=''>اختر — choose</option>
<option value='reviewed'>اتراجعت — reviewed</option>
<option value='not_yet'>لسه ما اتراجعتش — not yet reviewed</option></select></div>
<div><label>تاريخ المراجعة Review date</label>
<input name='review_date' type='date'></div>
<div><label>نتيجة المراجعة Review outcome</label><input name='review_outcome'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة المراجعة — Correct review state</button></form>
<form method='post' action='/forced-labor/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_forced_labor(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_forced_labor(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/forced-labor")
        self.store.audit(contract_id, "forced_labor", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/forced-labor")

    def forced_labor_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_forced_labor(entry_id)
        if not row:
            return error_page(["forced labor entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_forced_labor(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_forced_labor_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown forced labor action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/forced-labor")
        self.store.audit(row["contract_id"], f"forced_labor_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/forced-labor")

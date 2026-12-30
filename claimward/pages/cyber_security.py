"""Cyber security measures register page (SPD GCC 66.1)."""

from __future__ import annotations

from typing import Any

from ..store_cyber_security import (
    CONTROL_AREAS,
    ENTRY_FIELDS,
    MEASURE_KINDS,
    PARTY_KINDS,
    STAGES,
    THREATS,
    cyber_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _select(name: str, label: str, choices: dict[str, str]) -> str:
    return (
        f"<div><label>{esc(label)} *</label>"
        f"<select name='{name}' required>"
        f"<option value=''>اختر — choose</option>{_options(choices)}"
        "</select></div>"
    )


class CyberSecurityMixin(PageHost):
    def cyber_security_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_cyber_security(contract_id)
        totals = self.store.cyber_security_totals(contract_id)
        blocks = [self._cyber_block(row) for row in rows]
        body = f"""
<h1>تدابير الأمن السيبراني — Cyber security measures</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>حسب الشروط الخاصة PCC، المقاول — بما فيه مقاولين الباطن
والموردين والمصنّعين بتوعه — ياخد كل التدابير الفنية والتنظيمية
اللازمة لحماية أنظمة تقنية المعلومات والبيانات المستخدمة في
العقد، ويبذل كل جهد معقول لتأسيس وصيانة وتنفيذ والالتزام
بضوابط وسياسات وإجراءات معقولة لتقنية المعلومات وأمن المعلومات
والأمن السيبراني وحماية البيانات، ومنها الإشراف وضوابط الوصول
والتشفير والحمايات التقنية والمادية وخطط استمرارية الأعمال
واسترداد الكوارث والأمن، المصممة للحماية من الاختراق والتدمير
والفقد والتوزيع والاستخدام والوصول غير المصرح والتعطيل
والاستيلاء والتعديل أو أي مساس أو إساءة تانية (GCC 66.1).
كل تدبير بيتسجل بطرفه ونوعه ومجال ضابطه ومرحلته وتاريخها
والتهديد ومرجع الـPCC، ومفيش حاجة بتتخمّن.
المصدر: World Bank SPD Small Works GCC 66.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Pursuant to the PCC, the Contractor including its
Subcontractors/suppliers/manufacturers shall take all technical
and organizational measures necessary to protect the information
technology systems and data used in connection with the Contract,
including oversight, access controls, encryption, technological
and physical safeguards and business continuity/disaster recovery
and security plans.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مقاول Contractor</th>
<th>مقاول باطن Subcontractor</th><th>مورد Supplier</th>
<th>مصنّع Manufacturer</th><th>فنية Technical</th>
<th>تنظيمية Organizational</th><th>مجالات مغطاة Areas covered</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["subcontractor"]}</td>
<td class='num'>{totals["supplier"]}</td>
<td class='num'>{totals["manufacturer"]}</td>
<td class='num'>{totals["technical"]}</td>
<td class='num'>{totals["organizational"]}</td>
<td class='num'>{totals["areas_covered"]} / {totals["areas_listed"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش تدابير — no cyber security measures yet.</p>"}
<div class='card'><h2>تدبير جديد — New measure</h2>
<form method='post' action='/contracts/{contract_id}/cyber-security'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
{_select("party_kind", "نوع الطرف Party kind", PARTY_KINDS)}
<div><label>اسم الطرف Party name *</label><input name='party_name' required></div>
<div><label>النظام أو البيانات System or data *</label>
<input name='system_or_data' required></div>
{_select("measure_kind", "نوع التدبير Measure kind", MEASURE_KINDS)}
{_select("control_area", "مجال الضابط Control area", CONTROL_AREAS)}
<div><label>اسم المجال التاني Other area name</label>
<input name='other_area_name'></div>
{_select("stage", "المرحلة Stage", STAGES)}
<div><label>تاريخ المرحلة Stage date *</label>
<input name='stage_date' type='date' required></div>
{_select("threat", "التهديد Threat", THREATS)}
<div><label>مرجع الشروط الخاصة PCC reference *</label>
<input name='pcc_reference' required></div>
<div><label>الوصف Description *</label><input name='description' required></div>
</div>
<button>سجل التدبير — Record measure</button></form></div>"""
        return page("تدابير الأمن السيبراني", body)

    def _cyber_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>تدبير Measure {esc(row["reference"])} — {esc(row["party_name"])}</h2>
<p>{esc(row["system_or_data"])} | {esc(row["description"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(cyber_standing(row))}</strong></p>
<form method='post' action='/cyber-security/{row["id"]}/correct'>
<div class='grid'>
{_select("stage", "المرحلة Stage", STAGES)}
<div><label>تاريخ المرحلة Stage date *</label>
<input name='stage_date' type='date' required></div>
<div><label>الوصف Description *</label><input name='description' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المرحلة — Correct stage</button></form>
<form method='post' action='/cyber-security/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_cyber_security(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_cyber_security(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/cyber-security")
        self.store.audit(contract_id, "cyber_security", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/cyber-security")

    def cyber_security_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_cyber_security(entry_id)
        if not row:
            return error_page(["cyber security entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("stage", "stage_date", "description", "reason")}
                self.store.correct_cyber_security(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_cyber_security_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown cyber security action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/cyber-security")
        self.store.audit(row["contract_id"], f"cyber_security_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/cyber-security")

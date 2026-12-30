"""SEA/SH Performance Declaration page (Appendix C)."""

from __future__ import annotations

from typing import Any

from ..store_seash_declaration import seash_declaration_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "subcontractor_name",
    "declaration_date",
    "contract_reference",
    "page_number",
    "declaration_kind",
    "award_evidence",
    "disqualification_from",
    "disqualification_to",
    "employer_name",
    "project_name",
    "contract_description",
    "evidence_summary",
    "contact_information",
    "signer_name",
    "signer_title",
    "date_signed",
    "countersignature",
    "countersigner_name",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _inputs() -> str:
    return """
<div><label>اسم مقاول الباطن Subcontractor name *</label>
<input name='subcontractor_name' required></div>
<div><label>التاريخ Date *</label><input name='declaration_date' required></div>
<div><label>مرجع العقد Contract reference *</label>
<input name='contract_reference' required></div>
<div><label>الصفحة Page *</label><input name='page_number' required></div>
<div><label>الإقرار Declaration *</label>
<select name='declaration_kind' required>
<option value=''>اختر — choose</option>
<option value='not_disqualified'>(a) مش خاضع لاستبعاد — not disqualified</option>
<option value='disqualified'>(b) خاضع لاستبعاد — disqualified</option>
<option value='disqualified_award_favour'>(c) كان مستبعد وحكم تحكيم لصالحه — award in favour</option>
<option value='disqualified_capacity_demonstrated'>(d) استبعد سنتين وأثبت قدرة والتزام — capacity demonstrated</option>
<option value='disqualified_evidence_attached'>(e) استبعد سنتين وأرفق دليل — evidence attached</option>
</select></div>
<div><label>دليل حكم التحكيم (c) Arbitral award evidence</label>
<input name='award_evidence'></div>
<div><label>فترة الاستبعاد من (d/e) Disqualification from</label>
<input name='disqualification_from'></div>
<div><label>فترة الاستبعاد إلى (d/e) Disqualification to</label>
<input name='disqualification_to'></div>
<div><label>اسم المالك (d/e) Employer name</label>
<input name='employer_name'></div>
<div><label>اسم المشروع (d/e) Project name</label>
<input name='project_name'></div>
<div><label>وصف العقد (d/e) Contract description</label>
<input name='contract_description'></div>
<div><label>ملخص الدليل (d/e) Evidence summary</label>
<input name='evidence_summary'></div>
<div><label>بيانات الاتصال (d/e) Contact information</label>
<input name='contact_information'></div>
<div><label>المخوّل بالتوقيع Authorized signer *</label>
<input name='signer_name' required></div>
<div><label>لقبه Title *</label><input name='signer_title' required></div>
<div><label>تاريخ التوقيع Date signed *</label>
<input name='date_signed' required></div>
<div><label>توقيع المقاول المقابل Countersignature *</label>
<select name='countersignature' required>
<option value=''>اختر — choose</option>
<option value='signed'>اتوقّع — signed</option>
<option value='not_signed'>لسه — not signed</option>
</select></div>
<div><label>اسم الموقّع المقابل Countersigner name</label>
<input name='countersigner_name'></div>"""


class SeashDeclarationMixin(PageHost):
    def seash_declarations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_seash_declarations(contract_id)
        totals = self.store.seash_declaration_totals(contract_id)
        blocks = [self._seash_declaration_block(row) for row in rows]
        body = f"""
<h1>إقرار أداء SEA/SH — SEA/SH Performance Declaration</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>جدول Appendix C بيملاه كل مقاول باطن مقترح من المقاول
ومش مسمّى في العقد: اسم مقاول الباطن والتاريخ ومرجع العقد
والصفحة، وبعدين إقرار واحد: (a) مش خاضع لاستبعاد من البنك
لعدم الالتزام بواجبات SEA/SH؛ (b) خاضع لاستبعاد؛ (c) كان
خاضع لاستبعاد وحكم تحكيم في قضية الاستبعاد صدر لصالحه
ودليل الحكم مرفق؛ (d) كان خاضع لاستبعاد سنتين وبعدها
أثبت قدرة والتزام كافيين؛ أو (e) كان خاضع لاستبعاد سنتين
وأرفق دليل محدد على القدرة والالتزام. في (d) و(e) النموذج
بيطلب فترة الاستبعاد واسم المالك واسم المشروع ووصف العقد
وملخص الدليل وبيانات الاتصال. المخوّل بالتوقيع ولقبه
وتاريخ التوقيع وتوقيع المقاول المقابل بيقفلوا النموذج
(Appendix C). كل سجل نموذج إقرار واحد زي ما اتكتب، ونوع
الإقرار صريح من غير افتراضي، وخانات نوع تاني بتترفض
بالاسم ضد البند.
المصدر: World Bank SPD Small Works Appendix C
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Appendix C table is filled in by each subcontractor
proposed by the Contractor that was not named in the
Contract, Appendix C.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مش مستبعد Not disqualified</th>
<th>عيلة الاستبعاد Disqualified family</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["not_disqualified"]}</td>
<td class='num'>{totals["disqualified_family"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش إقرارات — no SEA/SH declarations yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/seash-declarations'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
{_inputs()}
</div>
<button>سجل — Record SEA/SH declaration</button></form></div>"""
        return page("إقرار أداء SEA/SH", body)

    def _seash_declaration_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>مقاول الباطن Subcontractor: {esc(row["subcontractor_name"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(seash_declaration_standing(row))}</strong></p>
<form method='post' action='/seash-declarations/{row["id"]}/correct'>
<div class='grid'>
{_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct entry</button></form>
<form method='post' action='/seash-declarations/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_seash_declaration(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_seash_declaration(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/seash-declarations")
        self.store.audit(contract_id, "seash_declaration", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/seash-declarations")

    def seash_declaration_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_seash_declaration(entry_id)
        if not row:
            return error_page(["SEA/SH declaration entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_seash_declaration(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_seash_declaration_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown SEA/SH declaration action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/seash-declarations")
        self.store.audit(row["contract_id"], f"seash_declaration_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/seash-declarations")

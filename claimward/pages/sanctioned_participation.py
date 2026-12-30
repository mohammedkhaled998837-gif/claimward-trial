"""Sanctioned-party participation page (Appendix A 2.2(d) fn 1)."""

from __future__ import annotations

from typing import Any

from ..store_sanctioned_participation import ENTRY_FIELDS, sanctioned_participation_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _check_inputs() -> str:
    return """
<div><label>اسم الطرف Party name *</label>
<input name='party_name' required></div>
<div><label>المشاركة Participation *</label>
<select name='participation' required>
<option value=''>اختر — choose</option>
<option value='prequalification'>تقديم للتأهيل المسبق —
applying for pre-qualification</option>
<option value='expression_of_interest'>إبداء اهتمام باستشارة —
expressing interest in a consultancy</option>
<option value='bidding_direct'>عطاء مباشر — bidding directly</option>
<option value='bidding_nominated_subcontractor'>عطاء كمقاول باطن مرشح —
bidding as nominated sub-contractor</option>
<option value='bidding_nominated_consultant'>عطاء كاستشاري مرشح —
bidding as nominated consultant</option>
<option value='bidding_nominated_manufacturer'>عطاء كمصنّع مرشح —
bidding as nominated manufacturer</option>
<option value='bidding_nominated_supplier'>عطاء كمورّد مرشح —
bidding as nominated supplier</option>
<option value='bidding_nominated_service_provider'>عطاء كمقدم خدمة مرشح —
bidding as nominated service provider</option>
<option value='addendum_material_modification'>ملحق/تعديل بيغيّر العقد جوهريًا —
addendum/amendment introducing a material modification</option>
</select></div>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>
<option value='barred'>ممنوع — barred</option>
<option value='cleared'>مسموح — cleared</option>
</select></div>
<div><label>تفاصيل المنع زي ما اتكتبت Bar details as typed</label>
<input name='bar_details'></div>
<div><label>أساس السماح زي ما اتكتب Clearance basis as typed</label>
<input name='clearance_basis'></div>"""


class SanctionedParticipationMixin(PageHost):
    def sanctioned_participation_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_sanctioned_participation(contract_id)
        totals = self.store.sanctioned_participation_totals(contract_id)
        blocks = [self._sanctioned_participation_block(row) for row in rows]
        body = f"""
<h1>مشاركة الطرف المعاقَب — Sanctioned-party participation</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>عدم أهلية الطرف المعاقَب للإرساء بتشمل، من غير حصر:
(i) التقديم للتأهيل المسبق، وإبداء الاهتمام باستشارة،
والعطاء مباشرة أو كمقاول باطن أو استشاري أو مصنّع أو
مورّد أو مقدم خدمة مرشح، بخصوص العقد ده، و(ii) الدخول
في ملحق أو تعديل بيغيّر أي عقد موجود تغيير جوهري
(Appendix A 2.2(d) footnote 1). كل سجل فحص مشاركة واحد:
المرجع وتاريخ الفحص واسم الطرف زي ما اتكتبوا. المشاركة
والنتيجة صريحين من غير افتراضي؛ الممنوع بتفاصيل المنع
ومن غير أساس سماح، والمسموح بأساس السماح زي ما اتكتب
وبيتمسّى كده ضد البند ومن غير تفاصيل منع.
المصدر: World Bank SPD Small Works Appendix A 2.2(d)
footnote 1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(A sanctioned party's ineligibility to be awarded a
contract includes, without limitation, (i) applying for
pre-qualification, expressing interest in a consultancy,
and bidding, either directly or as a nominated
sub-contractor, nominated consultant, nominated
manufacturer or supplier, or nominated service provider,
and (ii) entering into an addendum or amendment
introducing a material modification to any existing
contract, Appendix A 2.2(d) footnote 1.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>ممنوع Barred</th>
<th>مسموح Cleared</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["barred"]}</td>
<td class='num'>{totals["cleared"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش فحوص مشاركة — no participation checks yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/sanctioned-participation'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ الفحص Checked on *</label>
<input name='checked_on' required></div>
{_check_inputs()}
</div>
<button>سجل — Record participation check</button></form></div>"""
        return page("مشاركة الطرف المعاقَب", body)

    def _sanctioned_participation_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>تاريخ الفحص Checked on: {esc(row["checked_on"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(sanctioned_participation_standing(row))}</strong></p>
<form method='post' action='/sanctioned-participation/{row["id"]}/correct'>
<div class='grid'>
{_check_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الفحص — Correct participation check</button></form>
<form method='post' action='/sanctioned-participation/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_sanctioned_participation(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_sanctioned_participation(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/sanctioned-participation")
        self.store.audit(contract_id, "sanctioned_participation", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/sanctioned-participation")

    def sanctioned_participation_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_sanctioned_participation(entry_id)
        if not row:
            return error_page(["sanctioned participation entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_sanctioned_participation(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_sanctioned_participation_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown sanctioned participation action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/sanctioned-participation")
        self.store.audit(row["contract_id"], f"sanctioned_participation_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/sanctioned-participation")

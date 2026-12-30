"""Landowner agreements register page (SPD Appendix B(d)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_landowner_agreements import ENTRY_FIELDS, landowner_agreement_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_AGREEMENT_FIELDS = ENTRY_FIELDS[3:]


def _agreement_inputs() -> str:
    return """
<div><label>حالة الاتفاق Agreement state</label>
<select name='agreement_state'>
<option value=''>اختر — choose</option>
<option value='agreement_made'>الاتفاق اتعمل — agreement made</option>
<option value='not_yet'>لسه ما اتعملش — not yet made</option>
</select></div>
<div><label>تاريخ الاتفاق Agreement date</label>
<input name='agreement_date' type='date'></div>
<div><label>تاريخ التقديم للمهندس المقيم Submitted to resident engineer</label>
<input name='submitted_date' type='date'></div>"""


class LandownerAgreementsMixin(PageHost):
    def landowner_agreements_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_landowner_agreements(contract_id)
        totals = self.store.landowner_agreement_totals(contract_id)
        blocks = [self._landowner_agreement_block(row) for row in rows]
        body = f"""
<h1>اتفاقيات ملاك الأرض — Landowner agreements</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتسرد المناطق اللي محتاجة اتفاقيات ملاك
أرض (مناطق الاقتراض والردم ومواقع المعسكر)، وتواريخ
الاتفاقيات، وتواريخ تقديمها للمهندس المقيم أو ما يعادله
(Appendix B(d)(ii)). كل سجل منطقة واحدة: المرجع والمنطقة
ونوعها بيتكتبوا زي ما هما ومفيش حاجة بتتخترع. حالة
الاتفاق صريحة من غير افتراضي: اتعمل بتاريخه وتاريخ تقديمه
للمهندس المقيم اختياري — الفاضي بيتمسّى لسه ما اتقدمش
ومفيش تاريخ بيتخترع، والتقديم قبل الاتفاق بيترفض؛ أو لسه
ما اتعملش من غير أي تواريخ وبيتمسّى اتفاق ملاك الأرض لسه
ما اتعملش والملحق ما قالش فترة فمفيش فترة بتتخترع.
المصدر: World Bank SPD Small Works Appendix B(d)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Areas with landowner agreements required — borrow and
spoil areas, camp sites — dates of agreements, dates
submitted to resident engineer, Appendix B(d)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتفاق اتعمل Agreement made</th>
<th>لسه Not yet</th><th>اتقدم Submitted</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["agreement_made"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["submitted"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش اتفاقيات ملاك أرض مسجلة — no landowner agreements recorded yet.</p>"}
<div class='card'><h2>سجل جديد — New entry</h2>
<form method='post' action='/contracts/{contract_id}/landowner-agreements'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المنطقة Area *</label><input name='area' required></div>
<div><label>نوع المنطقة Area kind *</label><input name='area_kind' required></div>
{_agreement_inputs()}
</div>
<button>سجل — Record entry</button></form></div>"""
        return page("اتفاقيات ملاك الأرض", body)

    def _landowner_agreement_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["area"])}</h2>
<p>الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(landowner_agreement_standing(row))}</strong></p>
<form method='post' action='/landowner-agreements/{row["id"]}/correct'>
<div class='grid'>
{_agreement_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة الاتفاق — Correct agreement state</button></form>
<form method='post' action='/landowner-agreements/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_landowner_agreement(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_landowner_agreement(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/landowner-agreements")
        self.store.audit(contract_id, "landowner_agreements", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/landowner-agreements")

    def landowner_agreement_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_landowner_agreement(entry_id)
        if not row:
            return error_page(["landowner agreement entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_AGREEMENT_FIELDS, "reason")}
                self.store.correct_landowner_agreement(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_landowner_agreement_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown landowner agreement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/landowner-agreements")
        self.store.audit(row["contract_id"], f"landowner_agreements_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/landowner-agreements")

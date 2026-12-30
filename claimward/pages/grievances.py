"""Contractor's Personnel grievance register page (SPD GCC 9.4.19)."""

from __future__ import annotations

from typing import Any

from ..store_grievances import ENTRY_FIELDS, MECHANISM_BASES, RAISED_BY, grievance_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class GrievancesMixin(PageHost):
    def grievances_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_grievances(contract_id)
        totals = self.store.grievance_totals(contract_id)
        blocks = [self._grievance_block(row) for row in rows]
        body = f"""
<h1>شكاوى العمال — Personnel grievances</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول لازم يكون عنده آلية شكاوى لعماله، ولمنظمات العمال
حيث ينطبق (GCC 9.4.17)، لرفع مخاوف مكان الشغل. الآلية تعالج
المخاوف بسرعة وبعملية مفهومة وشفافة تدي رد في وقته بلغة
يفهمها المعنيون، من غير أي انتقام، وبشكل مستقل وموضوعي.
العمال يتبلّغوا بالآلية وقت التعيين وبإجراءات حمايتهم من أي
رد فعل على استخدامها، والآلية ماتمنعش الوصول لوسائل قضائية
أو إدارية تانية، وممكن تستخدم آلية موجودة مكمّلة بترتيبات
خاصة بالعقد (GCC 9.4.19). الرد الغايب بيتمسّى مستني رد،
ومفيش عدد أيام بيتخترع لكلمة «بسرعة».
المصدر: World Bank SPD Small Works GCC 9.4.19
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall have a grievance mechanism for
Contractor's Personnel, and where relevant the workers'
organizations stated in GCC Sub-Clause 9.4.17, to raise
workplace concerns, addressed promptly with timely feedback in
a language they understand, without retribution.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مستنية رد Awaiting feedback</th>
<th>اترد عليها Feedback given</th><th>عمال Personnel</th>
<th>منظمة عمال Workers' organization</th>
<th>مش متبلّغين Not informed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["awaiting_feedback"]}</td>
<td class='num'>{totals["feedback_given"]}</td>
<td class='num'>{totals["contractor_personnel"]}</td>
<td class='num'>{totals["workers_organization"]}</td>
<td class='num'>{totals["not_informed"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش شكاوى — no grievances yet.</p>"}
<div class='card'><h2>شكوى جديدة — New grievance</h2>
<form method='post' action='/contracts/{contract_id}/grievances'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>اترفعت من Raised by *</label>
<select name='raised_by' required>
<option value=''>اختر — choose</option>{_options(RAISED_BY)}
</select></div>
<div><label>المخوف Concern *</label><input name='concern' required></div>
<div><label>تاريخ الرفع Raised date *</label>
<input name='raised_date' type='date' required></div>
<div><label>لغة الرد Feedback language *</label>
<input name='feedback_language' required></div>
<div><label>اتبلّغوا وقت التعيين Informed at engagement *</label>
<select name='informed_at_engagement' required>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه — yes</option>
<option value='no'>لأ — no</option></select></div>
<div><label>أساس الآلية Mechanism basis *</label>
<select name='mechanism_basis' required>
<option value=''>اختر — choose</option>{_options(MECHANISM_BASES)}
</select></div>
<div><label>حماية من رد الفعل Reprisal protection *</label>
<input name='reprisal_protection' required></div>
<div><label>تاريخ الرد Feedback date</label>
<input name='feedback_date' type='date'></div>
<div><label>النتيجة Outcome</label><input name='outcome'></div>
</div>
<button>سجل الشكوى — Record grievance</button></form></div>"""
        return page("شكاوى العمال", body)

    def _grievance_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>شكوى Grievance {esc(row["reference"])} — {esc(row["concern"])}</h2>
<p>اترفعت من Raised by: {esc(RAISED_BY[row["raised_by"]])} |
{esc(row["raised_date"])}<br>
أساس الآلية Basis: {esc(MECHANISM_BASES[row["mechanism_basis"]])}<br>
حماية من رد الفعل Reprisal protection: {esc(row["reprisal_protection"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(grievance_standing(row))}</strong></p>
<form method='post' action='/grievances/{row["id"]}/correct'>
<div class='grid'>
<div><label>تاريخ الرد Feedback date</label>
<input name='feedback_date' type='date'></div>
<div><label>النتيجة Outcome</label><input name='outcome'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الرد — Correct feedback</button></form>
<form method='post' action='/grievances/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_grievance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_grievance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/grievances")
        self.store.audit(contract_id, "grievance", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/grievances")

    def grievance_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_grievance(entry_id)
        if not row:
            return error_page(["grievance entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("feedback_date", "outcome", "reason")}
                self.store.correct_grievance(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_grievance_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown grievance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/grievances")
        self.store.audit(row["contract_id"], f"grievance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/grievances")

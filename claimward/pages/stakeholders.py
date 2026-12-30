"""Stakeholder engagement register page (SPD GCC 26.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_stakeholders import ENTRY_FIELDS, KINDS, REQUESTERS, STAKEHOLDERS, stakeholder_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class StakeholdersMixin(PageHost):
    def stakeholders_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "stakeholders", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_stakeholder_requests(contract_id)
        totals = self.store.stakeholder_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان اللي مستني ومتأخر يتحكم "
                "عليه؛ من غيره مواعيد الطلب والاستحقاق بتظهر بس. "
                "(Choose an as_of date to judge awaiting and overdue; "
                "without one, requested and due dates are named with "
                "no day-count judgement.)</p>"
            )
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
        blocks = [self._stakeholder_block(row, as_of) for row in rows]
        body = f"""
<h1>مشاركة أصحاب المصلحة — Stakeholder engagement</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بيقدم المعلومات المتعلقة بالعقد اللي المالك و/أو مدير
المشروع يطلبوها بشكل معقول عشان يعملوا مشاركات مع أصحاب
المصلحة، وهم الأفراد أو المجموعات المتأثرة أو المحتمل تتأثر
بالعقد واللي ممكن يكون لهم مصلحة فيه؛ والمقاول يقدر كمان يشارك
بنفسه مباشرة في المشاركات دي زي ما المالك و/أو مدير المشروع
يطلبوا بشكل معقول (GCC 26.1). سجّل كل طلب هنا بنوعه ومين طلبه
ومجموعة أصحاب المصلحة المختارين صراحة، وتاريخ الطلب وتاريخ
الاستحقاق زي ما هم مكتوبين في الطلب — البرنامج مش بيخترع
ميعاد — وبعدين الإتمام لما يحصل؛ الإتمام بعد الاستحقاق واقعة
متسجلة بتتمسى بأيام تأخيرها ومش بتترفض.
المصدر: World Bank SPD Small Works GCC 26.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Provide relevant contract-related information as the
Employer and/or Project Manager may reasonably request to
conduct stakeholder engagements, and participate directly
as reasonably requested.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/stakeholders'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>طلبات معلومات Information requests</th>
<th>مشاركات Participations</th><th>تمت Fulfilled</th>
<th>تمت متأخرة Fulfilled late</th><th>مستنية Awaiting</th>
<th>متأخرة Overdue</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["information_requests"]}</td>
<td class='num'>{totals["participations"]}</td>
<td class='num'>{totals["fulfilled"]}</td>
<td class='num'>{totals["fulfilled_late"]}</td>
<td class='num'>{totals["awaiting"]}</td>
<td class='num'>{totals["overdue"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش طلبات مشاركة — no stakeholder requests yet.</p>"}
<div class='card'><h2>طلب مشاركة جديد — New stakeholder request</h2>
<form method='post' action='/contracts/{contract_id}/stakeholders'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='information_request'>معلومات مطلوب تقديمها — information to provide</option>
<option value='participation'>مشاركة مباشرة — direct participation</option>
</select></div>
<div><label>مين طلب Requested by *</label>
<select name='requester' required>
<option value=''>اختر — choose</option>
<option value='employer'>المالك — Employer</option>
<option value='project_manager'>مدير المشروع — Project Manager</option>
</select></div>
<div><label>أصحاب المصلحة Stakeholder *</label>
<select name='stakeholder' required>
<option value=''>اختر — choose</option>
<option value='affected'>متأثر أو محتمل يتأثر — affected or likely affected</option>
<option value='interested'>ممكن يكون له مصلحة — may have an interest</option>
</select></div>
<div><label>الطرف Party *</label><input name='party' required></div>
<div><label>تاريخ الطلب Requested *</label>
<input name='requested_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>تاريخ الاستحقاق Due *</label>
<input name='due_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل الطلب — Record request</button></form></div>"""
        return page("مشاركة أصحاب المصلحة", body)

    def _stakeholder_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = stakeholder_standing(row, as_of)
        forms = []
        if row["fulfilled_date"]:
            fact = f"تمت Fulfilled: {esc(row['fulfilled_date'])}"
            forms.append(f"""
<form method='post' action='/stakeholders/{row["id"]}/withdraw-fulfilment'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب الإتمام بسبب — Withdraw fulfilment</button></form>""")
        else:
            fact = "لسه ما تمتش — not fulfilled yet"
            forms.append(f"""
<form method='post' action='/stakeholders/{row["id"]}/fulfil'>
<label>تاريخ الإتمام Fulfilled *</label>
<input name='fulfilled_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل الإتمام — Record fulfilment</button></form>""")
        forms.append(f"""
<form method='post' action='/stakeholders/{row["id"]}/correct'>
<div class='grid'>
<div><label>الطرف Party *</label><input name='party' value='{esc(row["party"])}' required></div>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الطرف والوصف — Correct party &amp; description</button></form>""")
        return f"""
<div class='card'><h2>طلب مشاركة Stakeholder request {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(REQUESTERS[row["requester"]])} |
{esc(STAKEHOLDERS[row["stakeholder"]])} | {esc(row["party"])}<br>
اتطلب Requested: {esc(row["requested_date"])} |
الاستحقاق Due: {esc(row["due_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوصف Description: {esc(row["description"])}<br>
{fact}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("stakeholders", row, forms, "الغِ الطلب بسبب — Cancel entry", "استرجع الطلب بسبب — Restore entry")}"""

    def create_stakeholder_request(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_stakeholder_request(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/stakeholders")
        self.store.audit(contract_id, "stakeholder_request", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/stakeholders")

    def stakeholder_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_stakeholder_request(entry_id)
        if not row:
            return error_page(["stakeholder entry not found"], status=404)
        try:
            if action == "fulfil":
                self.store.fulfil_stakeholder_request(entry_id, {"fulfilled_date": _first(form, "fulfilled_date")})
            elif action == "withdraw-fulfilment":
                self.store.withdraw_stakeholder_fulfilment(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("party", "description", "reason")}
                self.store.correct_stakeholder_request(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_stakeholder_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown stakeholder action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/stakeholders")
        self.store.audit(row["contract_id"], f"stakeholder_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/stakeholders")

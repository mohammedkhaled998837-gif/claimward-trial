"""Alcoholic liquor or drugs register page (SPD GCC 9.4.11)."""

from __future__ import annotations

from typing import Any

from ..store_alcohol_drugs import (
    ACTOR_GROUPS,
    ACTS,
    ENTRY_FIELDS,
    INCIDENT_STATES,
    REVIEW_STATES,
    SUBSTANCE_TYPES,
    alcohol_drugs_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class AlcoholDrugsMixin(PageHost):
    def alcohol_drugs_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_alcohol_drugs(contract_id)
        totals = self.store.alcohol_drugs_totals(contract_id)
        blocks = [self._control_block(row) for row in rows]
        body = f"""
<h1>المشروبات الكحولية والمخدرات — Alcoholic liquor or drugs</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول مايستوردش ولا يبيع ولا يدي ولا يقايض ولا يتصرف بأي
شكل تاني في أي مشروبات كحولية أو مخدرات، ولا يسمح لأفراد
المقاول بكده، إلا طبقًا لقوانين البلد. المادة والفعل ومجموعة
الفاعلين بيتختاروا صراحة من غير افتراضي، والمكان وإجراء المنع
ومرجع قوانين البلد بيتكتبوا زي ما هم ومفيش قانون بيتخترع.
حالة المراجعة صريحة و«لسه ما اتراجعتش» بتتمسّى من غير فترة
مراجعة مخترعة، والحادثة اللي حصلت بتتمسّى ضد GCC 9.4.11.
المصدر: World Bank SPD Small Works GCC 9.4.11
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall not, otherwise than in accordance with
the laws of the Country, import, sell, give, barter or
otherwise dispose of any alcoholic liquor or drugs, or permit
or allow the same by Contractor's Personnel, GCC 9.4.11.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>كحولية Alcoholic liquor</th>
<th>مخدرات Drugs</th><th>اتراجعت Reviewed</th>
<th>لسه Not yet reviewed</th><th>مفيش حادثة No incident</th>
<th>حصلت Incident occurred</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["alcoholic_liquor"]}</td>
<td class='num'>{totals["drugs"]}</td>
<td class='num'>{totals["reviewed"]}</td>
<td class='num'>{totals["not_yet_reviewed"]}</td>
<td class='num'>{totals["no_incident"]}</td>
<td class='num'>{totals["incident_occurred"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش إجراءات منع — no prohibition controls yet.</p>"}
<div class='card'><h2>إجراء منع جديد — New prohibition control</h2>
<form method='post' action='/contracts/{contract_id}/alcohol-drugs'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المادة Substance *</label>
<select name='substance_type' required>
<option value=''>اختر — choose</option>{_options(SUBSTANCE_TYPES)}
</select></div>
<div><label>الفعل Act *</label>
<select name='act' required>
<option value=''>اختر — choose</option>{_options(ACTS)}
</select></div>
<div><label>مجموعة الفاعلين Actor group *</label>
<select name='actor_group' required>
<option value=''>اختر — choose</option>{_options(ACTOR_GROUPS)}
</select></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>إجراء المنع Control measure *</label>
<input name='control_measure' required></div>
<div><label>مرجع قوانين البلد Laws-of-the-Country reference *</label>
<input name='law_reference' required></div>
<div><label>تاريخ السريان Effective date *</label>
<input name='effective_date' type='date' required></div>
<div><label>حالة المراجعة Review state *</label>
<select name='review_state' required>
<option value=''>اختر — choose</option>{_options(REVIEW_STATES)}
</select></div>
<div><label>تاريخ المراجعة Review date</label>
<input name='review_date' type='date'></div>
<div><label>نتيجة المراجعة Review outcome</label>
<input name='review_outcome'></div>
<div><label>حالة الحادثة Incident state *</label>
<select name='incident_state' required>
<option value=''>اختر — choose</option>{_options(INCIDENT_STATES)}
</select></div>
<div><label>تاريخ الحادثة Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>وصف الحادثة Incident description</label>
<input name='incident_description'></div>
<div><label>الإجراء المتخذ Action taken</label>
<input name='incident_action'></div>
</div>
<button>سجل — Record control</button></form></div>"""
        return page("المشروبات الكحولية والمخدرات", body)

    def _control_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["place"])}</h2>
<p>{esc(SUBSTANCE_TYPES.get(row["substance_type"], row["substance_type"]))} |
{esc(ACTS.get(row["act"], row["act"]))} |
{esc(ACTOR_GROUPS.get(row["actor_group"], row["actor_group"]))}<br>
إجراء المنع Control measure: {esc(row["control_measure"])}<br>
مرجع القانون Law reference: {esc(row["law_reference"])}<br>
من From: {esc(row["effective_date"])}<br>
المراجعة Review: {esc(REVIEW_STATES.get(row["review_state"], row["review_state"]))}
{esc(row["review_date"])} {esc(row["review_outcome"])}<br>
الحادثة Incident: {esc(INCIDENT_STATES.get(row["incident_state"], row["incident_state"]))}
{esc(row["incident_date"])} {esc(row["incident_description"])}
{esc(row["incident_action"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(alcohol_drugs_standing(row))}</strong></p>
<form method='post' action='/alcohol-drugs/{row["id"]}/correct'>
<div class='grid'>
<div><label>حالة المراجعة Review state *</label>
<select name='review_state' required>
<option value=''>اختر — choose</option>{_options(REVIEW_STATES)}
</select></div>
<div><label>تاريخ المراجعة Review date</label>
<input name='review_date' type='date'></div>
<div><label>نتيجة المراجعة Review outcome</label>
<input name='review_outcome'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المراجعة — Correct review state</button></form>
<form method='post' action='/alcohol-drugs/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_alcohol_drugs(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_alcohol_drugs(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/alcohol-drugs")
        self.store.audit(contract_id, "alcohol_drugs", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/alcohol-drugs")

    def alcohol_drugs_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_alcohol_drugs(entry_id)
        if not row:
            return error_page(["alcohol/drugs entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("review_state", "review_date", "review_outcome", "reason")}
                self.store.correct_alcohol_drugs(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_alcohol_drugs_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown alcohol/drugs action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/alcohol-drugs")
        self.store.audit(row["contract_id"], f"alcohol_drugs_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/alcohol-drugs")

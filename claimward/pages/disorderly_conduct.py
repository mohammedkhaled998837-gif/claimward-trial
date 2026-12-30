"""Disorderly conduct prevention register page (SPD GCC 9.4.5)."""

from __future__ import annotations

from typing import Any

from ..store_disorderly_conduct import CONDUCT_TYPES, ENTRY_FIELDS, disorderly_conduct_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import review_inputs

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "review_state",
    "review_date",
    "review_result",
    "incident_state",
    "incident_date",
    "incident_description",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class DisorderlyConductMixin(PageHost):
    def disorderly_conduct_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_disorderly_conduct(contract_id)
        totals = self.store.disorderly_conduct_totals(contract_id)
        blocks = [self._disorderly_conduct_block(row) for row in rows]
        body = f"""
<h1>منع السلوك غير المنضبط — Disorderly conduct prevention</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول لازم طول مدة العقد يبذل أقصى جهده لمنع أي سلوك
غير قانوني أو شغب أو غير منضبط من عماله أو بينهم
(GCC 9.4.5). كل سجل إجراء منع واحد: نوع السلوك مختار صراحة
من كلمات البند الثلاث من غير افتراضي، والإجراء ومجموعة
العمال والمكان والمسؤول وتاريخ بدء الإجراء. حالة المراجعة
مختارة صراحة: اتراجع بتاريخ ونتيجة، أو لسه ما اتراجعش
وبيتمسّى كده ومفيش فترة مراجعة بتتخترع لكلمة «طول الوقت».
حالة الحادثة مختارة صراحة: مفيش حادثة متسجلة، أو حصلت
بتاريخها ووصفها عشان الإجراء اللي فشل يتمسّى ما يتخبيش.
المصدر: World Bank SPD Small Works GCC 9.4.5
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall at all times during the progress of the
Contract use its best endeavors to prevent any unlawful,
riotous or disorderly conduct or behavior by or amongst the
Contractor's Personnel, GCC 9.4.5.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>غير قانوني Unlawful</th>
<th>شغب Riotous</th><th>غير منضبط Disorderly</th>
<th>اتراجعت Reviewed</th><th>لسه ما اتراجعتش Not yet reviewed</th>
<th>مفيش حادثة No incident</th><th>حصلت حادثة Incident occurred</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["unlawful"]}</td>
<td class='num'>{totals["riotous"]}</td>
<td class='num'>{totals["disorderly"]}</td>
<td class='num'>{totals["reviewed"]}</td>
<td class='num'>{totals["not_reviewed"]}</td>
<td class='num'>{totals["no_incident"]}</td>
<td class='num'>{totals["incident_occurred"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش إجراءات — no measures yet.</p>"}
<div class='card'><h2>إجراء منع جديد — New prevention measure</h2>
<form method='post' action='/contracts/{contract_id}/disorderly-conduct'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>نوع السلوك Conduct type *</label>
<select name='conduct_type' required>
<option value=''>اختر — choose</option>{_options(CONDUCT_TYPES)}
</select></div>
<div><label>الإجراء Measure *</label><input name='measure' required></div>
<div><label>مجموعة العمال Personnel group *</label>
<input name='personnel_group' required></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>المسؤول Responsible *</label><input name='responsible' required></div>
<div><label>تاريخ البدء Effective date *</label>
<input name='effective_date' type='date' required></div>
{review_inputs()}
<div><label>حالة الحادثة Incident state *</label>
<select name='incident_state' required>
<option value=''>اختر — choose</option>
<option value='none'>مفيش حادثة — no incident recorded</option>
<option value='occurred'>حصلت — incident occurred</option></select></div>
<div><label>تاريخ الحادثة Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>وصف الحادثة Incident description</label>
<input name='incident_description'></div>
</div>
<button>سجل الإجراء — Record measure</button></form></div>"""
        return page("منع السلوك غير المنضبط", body)

    def _disorderly_conduct_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>إجراء Measure {esc(row["reference"])} — {esc(row["measure"])}</h2>
<p>نوع السلوك Conduct: {esc(CONDUCT_TYPES[row["conduct_type"]])} |
{esc(row["personnel_group"])} | {esc(row["place"])}<br>
المسؤول Responsible: {esc(row["responsible"])} |
منذ Effective {esc(row["effective_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(disorderly_conduct_standing(row))}</strong></p>
<form method='post' action='/disorderly-conduct/{row["id"]}/correct'>
<div class='grid'>
{review_inputs()}
<div><label>حالة الحادثة Incident state *</label>
<select name='incident_state' required>
<option value=''>اختر — choose</option>
<option value='none'>مفيش حادثة — no incident recorded</option>
<option value='occurred'>حصلت — incident occurred</option></select></div>
<div><label>تاريخ الحادثة Incident date</label>
<input name='incident_date' type='date'></div>
<div><label>وصف الحادثة Incident description</label>
<input name='incident_description'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المراجعة والحادثة — Correct review and incident</button></form>
<form method='post' action='/disorderly-conduct/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_disorderly_conduct(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_disorderly_conduct(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/disorderly-conduct")
        self.store.audit(contract_id, "disorderly_conduct", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/disorderly-conduct")

    def disorderly_conduct_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_disorderly_conduct(entry_id)
        if not row:
            return error_page(["disorderly conduct entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_disorderly_conduct(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_disorderly_conduct_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown disorderly conduct action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/disorderly-conduct")
        self.store.audit(row["contract_id"], f"disorderly_conduct_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/disorderly-conduct")

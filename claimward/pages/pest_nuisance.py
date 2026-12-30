"""Insect and pest nuisance register page (SPD GCC 9.4.10)."""

from __future__ import annotations

from typing import Any

from ..store_pest_nuisance import ENTRY_FIELDS, NUISANCE_TYPES, pest_nuisance_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import review_inputs

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "review_state",
    "review_date",
    "review_result",
    "insecticide_state",
    "insecticide_name",
    "insecticide_date",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class PestNuisanceMixin(PageHost):
    def pest_nuisance_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_pest_nuisance(contract_id)
        totals = self.store.pest_nuisance_totals(contract_id)
        blocks = [self._pest_nuisance_block(row) for row in rows]
        body = f"""
<h1>إجراءات الحشرات والآفات — Insect and pest nuisance</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول لازم طول الوقت ياخد الاحتياطات اللازمة لحماية
عماله في الموقع من إزعاج الحشرات والآفات وتقليل الخطر على
صحتهم، ويلتزم بلوائح سلطات الصحة المحلية شامل استخدام
مبيد حشري مناسب (GCC 9.4.10). كل سجل احتياط واحد: نوع
الإزعاج مختار صراحة حشرات أو آفات من غير افتراضي،
والاحتياط ومجموعة العمال والمكان والمسؤول ولائحة الصحة
المحلية زي ما اتكتبت من غير لائحة بتتخترع، وتاريخ بدء
الاحتياط. حالة المراجعة مختارة صراحة: اتراجع بتاريخ
ونتيجة، أو لسه ما اتراجعش وبيتمسّى كده ومفيش فترة مراجعة
بتتخترع لكلمة «طول الوقت». حالة المبيد مختارة صراحة:
اتستخدم باسمه زي ما هو مكتوب على العبوة وتاريخه، أو ما
اتستخدمش وبيتمسّى ضد البند ما يتخبيش.
المصدر: World Bank SPD Small Works GCC 9.4.10
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall at all times take the necessary
precautions to protect the Contractor's Personnel employed on
the Site from insect and pest nuisance, and to reduce the
danger to their health, and shall comply with all the
regulations of the local health authorities, including use of
appropriate insecticide, GCC 9.4.10.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>حشرات Insect</th>
<th>آفات Pest</th><th>اتراجعت Reviewed</th>
<th>لسه ما اتراجعتش Not yet reviewed</th>
<th>مبيد اتستخدم Insecticide used</th>
<th>مبيد ما اتستخدمش Insecticide not used</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["insect"]}</td>
<td class='num'>{totals["pest"]}</td>
<td class='num'>{totals["reviewed"]}</td>
<td class='num'>{totals["not_reviewed"]}</td>
<td class='num'>{totals["insecticide_used"]}</td>
<td class='num'>{totals["insecticide_not_used"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش احتياطات — no precautions yet.</p>"}
<div class='card'><h2>احتياط جديد — New precaution</h2>
<form method='post' action='/contracts/{contract_id}/pest-nuisance'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>نوع الإزعاج Nuisance type *</label>
<select name='nuisance_type' required>
<option value=''>اختر — choose</option>{_options(NUISANCE_TYPES)}
</select></div>
<div><label>الاحتياط Precaution *</label><input name='precaution' required></div>
<div><label>مجموعة العمال Personnel group *</label>
<input name='personnel_group' required></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>المسؤول Responsible *</label><input name='responsible' required></div>
<div><label>لائحة الصحة المحلية Local health regulation *</label>
<input name='health_regulation' required></div>
<div><label>تاريخ البدء Effective date *</label>
<input name='effective_date' type='date' required></div>
{review_inputs()}
<div><label>حالة المبيد Insecticide state *</label>
<select name='insecticide_state' required>
<option value=''>اختر — choose</option>
<option value='used'>اتستخدم — insecticide used</option>
<option value='not_used'>ما اتستخدمش — insecticide not used</option></select></div>
<div><label>اسم المبيد Insecticide name as labelled</label>
<input name='insecticide_name'></div>
<div><label>تاريخ الاستخدام Insecticide date</label>
<input name='insecticide_date' type='date'></div>
</div>
<button>سجل الاحتياط — Record precaution</button></form></div>"""
        return page("إجراءات الحشرات والآفات", body)

    def _pest_nuisance_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>احتياط Precaution {esc(row["reference"])} — {esc(row["precaution"])}</h2>
<p>نوع الإزعاج Nuisance: {esc(NUISANCE_TYPES[row["nuisance_type"]])} |
{esc(row["personnel_group"])} | {esc(row["place"])}<br>
المسؤول Responsible: {esc(row["responsible"])} |
لائحة الصحة Health regulation: {esc(row["health_regulation"])} |
منذ Effective {esc(row["effective_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(pest_nuisance_standing(row))}</strong></p>
<form method='post' action='/pest-nuisance/{row["id"]}/correct'>
<div class='grid'>
{review_inputs()}
<div><label>حالة المبيد Insecticide state *</label>
<select name='insecticide_state' required>
<option value=''>اختر — choose</option>
<option value='used'>اتستخدم — insecticide used</option>
<option value='not_used'>ما اتستخدمش — insecticide not used</option></select></div>
<div><label>اسم المبيد Insecticide name as labelled</label>
<input name='insecticide_name'></div>
<div><label>تاريخ الاستخدام Insecticide date</label>
<input name='insecticide_date' type='date'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المراجعة والمبيد — Correct review and insecticide</button></form>
<form method='post' action='/pest-nuisance/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_pest_nuisance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_pest_nuisance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/pest-nuisance")
        self.store.audit(contract_id, "pest_nuisance", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/pest-nuisance")

    def pest_nuisance_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_pest_nuisance(entry_id)
        if not row:
            return error_page(["pest nuisance entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_pest_nuisance(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_pest_nuisance_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown pest nuisance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/pest-nuisance")
        self.store.audit(row["contract_id"], f"pest_nuisance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/pest-nuisance")

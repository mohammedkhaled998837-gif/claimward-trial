"""Training of Contractor's Personnel page (SPD GCC 9.4.20)."""

from __future__ import annotations

from typing import Any

from ..store_personnel_training import (
    AUDIENCES,
    BASES,
    ENTRY_FIELDS,
    TRAINING_KINDS,
    personnel_training_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("provided_date", "attendees", "reason")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class PersonnelTrainingMixin(PageHost):
    def personnel_training_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_personnel_training(contract_id)
        totals = self.store.personnel_training_totals(contract_id)
        blocks = [self._personnel_training_block(row) for row in rows]
        body = f"""
<h1>تدريب أفراد المقاول — Training of Contractor's Personnel</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يقدّم تدريب مناسب للأفراد المعنيين على الجوانب
البيئية والاجتماعية للعقد، شامل توعية مناسبة بحظر SEA وSH،
وتدريب الصحة والسلامة المشار إليه في GCC 18.2؛ وزي ما هو
منصوص في المواصفات أو بتعليمات مدير المشروع يتيح فرص للأفراد
المعنيين يتدربوا على الجوانب البيئية والاجتماعية بواسطة أفراد
صاحب العمل؛ ويقدّم تدريب على SEA وSH شامل منعها لأي فرد له
دور إشراف على أفراد تانيين (GCC 9.4.20). النوع والجمهور
بيتختاروا صراحة ومفيش افتراضي، وتدريب المشرفين لجمهور مش
مشرف بيترفض، وأساس تدريب أفراد صاحب العمل ومرجعه مطلوبين
وبيترفضوا لغيره، وتاريخ التقديم وعدد الحاضرين مع بعض أو
الاتنين غايبين (awaiting provision). المصدر: World Bank SPD
Small Works GCC 9.4.20
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتقدّم Provided</th>
<th>مستني Awaiting</th><th>حاضرين Attendees</th>
<th>جوانب بيئية/اجتماعية ES aspects</th>
<th>SEA/SH للمشرفين</th><th>أفراد صاحب العمل Employer personnel</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["awaiting"]}</td>
<td class='num'>{totals["attendees"]}</td>
<td class='num'>{totals["es_aspects"]}</td>
<td class='num'>{totals["sea_sh_supervisors"]}</td>
<td class='num'>{totals["employer_personnel"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات تدريب — no personnel training entries yet.</p>"}
<div class='card'><h2>تدريب جديد — New training entry</h2>
<form method='post' action='/contracts/{contract_id}/personnel-training'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>نوع التدريب Training kind *</label>
<select name='training_kind' required><option value=''>— اختر Choose —</option>
{_options(TRAINING_KINDS)}</select></div>
<div><label>الجمهور Audience *</label>
<select name='audience' required><option value=''>— اختر Choose —</option>
{_options(AUDIENCES)}</select></div>
<div><label>الموضوع Topic *</label><input name='topic' required></div>
<div><label>المدرّب Trainer *</label><input name='trainer' required></div>
<div><label>تاريخ مجدول Scheduled date *</label>
<input name='scheduled_date' placeholder='YYYY-MM-DD' required></div>
<div><label>الأساس (تدريب أفراد صاحب العمل بس) Basis</label>
<select name='basis'><option value=''>—</option>{_options(BASES)}</select></div>
<div><label>مرجع الأساس Basis reference</label><input name='basis_reference'></div>
<div><label>تاريخ التقديم Provided date</label>
<input name='provided_date' placeholder='YYYY-MM-DD'></div>
<div><label>عدد الحاضرين Attendees</label><input name='attendees'></div>
</div>
<button>سجل — Record training</button></form></div>"""
        return page("تدريب أفراد المقاول", body)

    def _personnel_training_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        basis = (
            f" | الأساس Basis: {esc(BASES.get(row['basis'], row['basis']))} {esc(row['basis_reference'])}"
            if row["basis"]
            else ""
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["topic"])}</h2>
<p>{esc(TRAINING_KINDS.get(row["training_kind"], row["training_kind"]))}<br>
الجمهور Audience: {esc(AUDIENCES.get(row["audience"], row["audience"]))} |
المدرّب Trainer: {esc(row["trainer"])} | مجدول Scheduled {esc(row["scheduled_date"])}{basis}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(personnel_training_standing(row))}</strong></p>
<form method='post' action='/personnel-training/{row["id"]}/correct'>
<div class='grid'>
<div><label>تاريخ التقديم Provided date</label>
<input name='provided_date' placeholder='YYYY-MM-DD'></div>
<div><label>عدد الحاضرين Attendees</label><input name='attendees'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح التقديم — Correct provision</button></form>
<form method='post' action='/personnel-training/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_personnel_training(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_personnel_training(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/personnel-training")
        self.store.audit(contract_id, "personnel_training", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/personnel-training")

    def personnel_training_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_personnel_training(entry_id)
        if not row:
            return error_page(["personnel training entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_personnel_training(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_personnel_training_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown personnel training action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/personnel-training")
        self.store.audit(row["contract_id"], f"personnel_training_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/personnel-training")

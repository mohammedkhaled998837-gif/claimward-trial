"""Foreign personnel register page (SPD GCC 9.4.3)."""

from __future__ import annotations

from typing import Any

from ..store_foreign_personnel import (
    ASSISTANCE_STATES,
    DOCUMENT_STATES,
    foreign_personnel_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_DOCUMENT_FIELDS = tuple(
    f"{prefix}_{suffix}"
    for prefix in ("visa", "permit")
    for suffix in ("state", "number", "issued", "expiry", "applied")
)
_FIELDS = (
    "reference",
    "person_name",
    "home_country",
    "role",
    "necessity",
    "law_reference",
    "start_date",
    "end_date",
    *_DOCUMENT_FIELDS,
    "assistance_state",
    "assistance_requested",
    "assistance_given",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _document_inputs(prefix: str, arabic: str, english: str) -> str:
    return f"""
<div><label>حالة {arabic} {english} state *</label>
<select name='{prefix}_state' required>
<option value=''>اختر — choose</option>{_options(DOCUMENT_STATES)}
</select></div>
<div><label>رقم {arabic} {english} number</label>
<input name='{prefix}_number'></div>
<div><label>تاريخ إصدار {arabic} {english} issued</label>
<input name='{prefix}_issued' type='date'></div>
<div><label>تاريخ انتهاء {arabic} {english} expiry</label>
<input name='{prefix}_expiry' type='date'></div>
<div><label>تاريخ التقديم على {arabic} {english} applied</label>
<input name='{prefix}_applied' type='date'></div>"""


def _assistance_inputs() -> str:
    return f"""
<div><label>مساعدة صاحب العمل Employer assistance *</label>
<select name='assistance_state' required>
<option value=''>اختر — choose</option>{_options(ASSISTANCE_STATES)}
</select></div>
<div><label>تاريخ طلب المساعدة Assistance requested</label>
<input name='assistance_requested' type='date'></div>
<div><label>تاريخ تقديم المساعدة Assistance given</label>
<input name='assistance_given' type='date'></div>"""


class ForeignPersonnelMixin(PageHost):
    def foreign_personnel_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = str(query.get("as_of") or "").strip()
        rows = self.store.list_foreign_personnel(contract_id)
        totals = self.store.foreign_personnel_totals(contract_id)
        blocks = [self._foreign_block(row, as_of) for row in rows]
        body = f"""
<h1>العمالة الأجنبية — Foreign personnel</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يقدر يجيب للبلد أفراد أجانب لازمين لتنفيذ الأعمال
بالقدر اللي القوانين المعمول بها تسمح به، ويضمن إنهم معاهم
تأشيرات الإقامة وتصاريح العمل المطلوبة. وصاحب العمل، لو المقاول
طلب، يبذل أقصى جهده في الوقت المناسب وبسرعة للمساعدة في الحصول
على أي إذن مطلوب لجلب أفراد المقاول. ليه الشخص لازم ومرجع
القانون بيتكتبوا زي ما هم ومفيش قانون بيتخترع، وحالة التأشيرة
والتصريح بتتختار صراحة من غير افتراضي، وانتهاء أي مستند
بيتحكم عليه بس بتاريخ as-of مختار.
المصدر: World Bank SPD Small Works GCC 9.4.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor may bring into the Country foreign personnel who
are necessary for the execution of the Works to the extent allowed
by the applicable Laws, and shall ensure residence visas and work
permits are provided, GCC 9.4.3.)</p>
<form method='get' action='/contracts/{contract_id}/foreign-personnel'>
<label>احكم على الانتهاء بتاريخ As-of date</label>
<input name='as_of' type='date' value='{esc(as_of)}'>
<button class='secondary'>اعرض — Show</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>تأشيرة صدرت Visa issued</th>
<th>تأشيرة لسه Visa not yet</th><th>تصريح صدر Permit issued</th>
<th>تصريح اتقدم عليه Permit applied</th>
<th>تصريح لسه Permit not yet</th>
<th>الاتنين موجودين Both in place</th>
<th>مساعدة اتطلبت Assistance requested</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["visa_issued"]}</td>
<td class='num'>{totals["visa_not_yet"]}</td>
<td class='num'>{totals["permit_issued"]}</td>
<td class='num'>{totals["permit_applied"]}</td>
<td class='num'>{totals["permit_not_yet"]}</td>
<td class='num'>{totals["both_in_place"]}</td>
<td class='num'>{totals["assistance_requested"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش عمالة أجنبية — no foreign personnel yet.</p>"}
<div class='card'><h2>شخص جديد — New foreign person</h2>
<form method='post' action='/contracts/{contract_id}/foreign-personnel'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>اسم الشخص Person name *</label><input name='person_name' required></div>
<div><label>بلد الأصل Home country *</label><input name='home_country' required></div>
<div><label>الدور Role *</label><input name='role' required></div>
<div><label>ليه لازم لتنفيذ الأعمال Why necessary *</label>
<input name='necessity' required></div>
<div><label>مرجع القانون المعمول به Applicable-law reference *</label>
<input name='law_reference' required></div>
<div><label>تاريخ البدء Start date *</label>
<input name='start_date' type='date' required></div>
<div><label>تاريخ الانتهاء End date</label>
<input name='end_date' type='date'></div>
{_document_inputs("visa", "تأشيرة الإقامة", "Residence visa")}
{_document_inputs("permit", "تصريح العمل", "Work permit")}
{_assistance_inputs()}
</div>
<button>سجل — Record person</button></form></div>"""
        return page("العمالة الأجنبية", body)

    def _foreign_block(self, row: dict[str, Any], as_of: str) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["person_name"])}</h2>
<p>{esc(row["home_country"])} | {esc(row["role"])}<br>
لازم عشان Necessary: {esc(row["necessity"])}<br>
القانون Law: {esc(row["law_reference"])}<br>
من From: {esc(row["start_date"])} | إلى To:
{esc(row["end_date"] or "-")}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(foreign_personnel_standing(row, as_of))}</strong></p>
<form method='post' action='/foreign-personnel/{row["id"]}/correct'>
<div class='grid'>
{_document_inputs("visa", "تأشيرة الإقامة", "Residence visa")}
{_document_inputs("permit", "تصريح العمل", "Work permit")}
{_assistance_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المستندات — Correct documents</button></form>
<form method='post' action='/foreign-personnel/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_foreign_personnel(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_foreign_personnel(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/foreign-personnel")
        self.store.audit(contract_id, "foreign_personnel", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/foreign-personnel")

    def foreign_personnel_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_foreign_personnel(entry_id)
        if not row:
            return error_page(["foreign personnel entry not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in (
                        *_DOCUMENT_FIELDS,
                        "assistance_state",
                        "assistance_requested",
                        "assistance_given",
                        "reason",
                    )
                }
                self.store.correct_foreign_personnel(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_foreign_personnel_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown foreign personnel action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/foreign-personnel")
        self.store.audit(row["contract_id"], f"foreign_personnel_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/foreign-personnel")

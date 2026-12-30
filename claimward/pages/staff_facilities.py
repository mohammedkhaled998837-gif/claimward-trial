"""Facilities for staff and labor page (SPD GCC 9.4.6)."""

from __future__ import annotations

from typing import Any

from ..store_staff_facilities import (
    BASES,
    BENEFICIARIES,
    ENTRY_FIELDS,
    FACILITY_KINDS,
    NEEDS_TYPES,
    staff_facility_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("provided_date", "last_checked_date", "reason")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class StaffFacilitiesMixin(PageHost):
    def staff_facilities_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_staff_facilities(contract_id)
        totals = self.store.staff_facilities_totals(contract_id)
        blocks = [self._staff_facility_block(row) for row in rows]
        body = f"""
<h1>مرافق العمال — Facilities for staff and labor</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>إلا لو المواصفات قالت غير كده، المقاول يوفّر ويصون كل مرافق
الإقامة والرفاهية اللازمة لأفراد المقاول؛ ولو المواصفات نصّت،
يدي وصول أو يوفّر خدمات تراعي الاحتياجات البدنية والاجتماعية
والثقافية لأفراد المقاول، ويوفّر مرافق مماثلة لأفراد صاحب
العمل لو المواصفات نصّت (GCC 9.4.6). النوع والمستفيد والأساس
بيتختاروا صراحة ومفيش افتراضي، ومرافق أفراد صاحب العمل
وخدمات الاحتياجات محتاجة أساس المواصفات ومرجعه، ونوع
الاحتياج مطلوب لخدمة الاحتياجات وبيترفض لغيرها، وتاريخ
التوفير غيابه يعني awaiting provision. المصدر: World Bank SPD
Small Works GCC 9.4.6
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتوفّرت Provided</th>
<th>مستنية Awaiting</th><th>أفراد المقاول Contractor</th>
<th>أفراد صاحب العمل Employer</th><th>إقامة Accommodation</th>
<th>رفاهية Welfare</th><th>خدمة احتياجات Needs service</th>
<th>سعة المتوفّر Provided capacity</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["awaiting"]}</td>
<td class='num'>{totals["contractor_personnel"]}</td>
<td class='num'>{totals["employer_personnel"]}</td>
<td class='num'>{totals["accommodation"]}</td>
<td class='num'>{totals["welfare"]}</td>
<td class='num'>{totals["needs_service"]}</td>
<td class='num'>{totals["provided_capacity"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش مرافق — no staff facility entries yet.</p>"}
<div class='card'><h2>مرفق جديد — New facility entry</h2>
<form method='post' action='/contracts/{contract_id}/staff-facilities'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>نوع المرفق Facility kind *</label>
<select name='facility_kind' required><option value=''>— اختر Choose —</option>
{_options(FACILITY_KINDS)}</select></div>
<div><label>المستفيد Beneficiary *</label>
<select name='beneficiary' required><option value=''>— اختر Choose —</option>
{_options(BENEFICIARIES)}</select></div>
<div><label>الوصف Description *</label><input name='description' required></div>
<div><label>المكان Place *</label><input name='place' required></div>
<div><label>السعة Capacity (personnel) *</label><input name='capacity' required></div>
<div><label>الأساس Basis *</label>
<select name='basis' required><option value=''>— اختر Choose —</option>
{_options(BASES)}</select></div>
<div><label>مرجع المواصفات Specification reference</label><input name='spec_reference'></div>
<div><label>نوع الاحتياج Needs type</label>
<select name='needs_type'><option value=''>—</option>{_options(NEEDS_TYPES)}</select></div>
<div><label>تاريخ التوفير Provided date</label>
<input name='provided_date' placeholder='YYYY-MM-DD'></div>
<div><label>آخر فحص صيانة Last maintenance check</label>
<input name='last_checked_date' placeholder='YYYY-MM-DD'></div>
</div>
<button>سجل — Record facility</button></form></div>"""
        return page("مرافق العمال", body)

    def _staff_facility_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        spec = f" | مرجع المواصفات Specification: {esc(row['spec_reference'])}" if row["spec_reference"] else ""
        needs = (
            f" | الاحتياج Needs: {esc(NEEDS_TYPES.get(row['needs_type'], row['needs_type']))}"
            if row["needs_type"]
            else ""
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["description"])}</h2>
<p>{esc(FACILITY_KINDS.get(row["facility_kind"], row["facility_kind"]))}<br>
المستفيد Beneficiary: {esc(BENEFICIARIES.get(row["beneficiary"], row["beneficiary"]))} |
المكان Place: {esc(row["place"])} | السعة Capacity {esc(row["capacity"])}<br>
الأساس Basis: {esc(BASES.get(row["basis"], row["basis"]))}{spec}{needs}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(staff_facility_standing(row))}</strong></p>
<form method='post' action='/staff-facilities/{row["id"]}/correct'>
<div class='grid'>
<div><label>تاريخ التوفير Provided date</label>
<input name='provided_date' placeholder='YYYY-MM-DD'></div>
<div><label>آخر فحص صيانة Last maintenance check</label>
<input name='last_checked_date' placeholder='YYYY-MM-DD'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح التوفير — Correct provision</button></form>
<form method='post' action='/staff-facilities/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_staff_facility(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_staff_facility(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/staff-facilities")
        self.store.audit(contract_id, "staff_facility", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/staff-facilities")

    def staff_facility_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_staff_facility(entry_id)
        if not row:
            return error_page(["staff facility entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_staff_facility(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_staff_facility_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown staff facility action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/staff-facilities")
        self.store.audit(row["contract_id"], f"staff_facility_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/staff-facilities")

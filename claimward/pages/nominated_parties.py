"""Nominated-party basis page (Appendix A footnote 2)."""

from __future__ import annotations

from typing import Any

from ..store_nominated_parties import nominated_party_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "recorded_on",
    "party",
    "party_kind",
    "basis",
    "included_in",
    "experience_details",
    "qualification_requirement",
    "appointment_details",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _entry_inputs() -> str:
    return """
<div><label>تاريخ التسجيل Recorded on *</label>
<input name='recorded_on' required></div>
<div><label>الطرف Party *</label>
<input name='party' required></div>
<div><label>نوع الطرف Party kind *</label>
<select name='party_kind' required>
<option value=''>اختر — choose</option>
<option value='subcontractor'>مقاول باطن — sub-contractor</option>
<option value='consultant'>استشاري — consultant</option>
<option value='manufacturer'>مصنّع — manufacturer</option>
<option value='supplier'>مورّد — supplier</option>
<option value='service_provider'>مقدم خدمة — service provider</option>
</select></div>
<div><label>أساس الترشيح Basis *</label>
<select name='basis' required>
<option value=''>اختر — choose</option>
<option value='bidder_included'>مقدم العرض ضمّنه — included by the bidder</option>
<option value='borrower_appointed'>المقترض عيّنه — appointed by the Borrower</option>
</select></div>
<div><label>اتضمّن في Included in</label>
<select name='included_in'>
<option value=''>اختر — choose</option>
<option value='prequalification_application'>طلب التأهيل المسبق — pre-qualification application</option>
<option value='bid'>العرض — bid</option>
</select></div>
<div><label>الخبرة والمعرفة المحددة والحاسمة Specific and critical experience and know-how</label>
<input name='experience_details'></div>
<div><label>متطلب التأهيل Qualification requirement</label>
<input name='qualification_requirement'></div>
<div><label>تفاصيل التعيين Appointment details</label>
<input name='appointment_details'></div>"""


class NominatedPartiesMixin(PageHost):
    def nominated_parties_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_nominated_parties(contract_id)
        totals = self.store.nominated_party_totals(contract_id)
        blocks = [self._nominated_party_block(row) for row in rows]
        body = f"""
<h1>أساس الطرف المرشّح — Nominated party basis</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مقاول الباطن أو الاستشاري أو المصنّع أو المورّد أو
مقدم الخدمة المرشّح (الأسماء بتختلف حسب مستند العطاء)
هو اللي (أ) مقدم العرض ضمّنه في طلب التأهيل المسبق أو
العرض لأنه بيجيب خبرة ومعرفة محددة وحاسمة تخلّي مقدم
العرض يلبّي متطلبات التأهيل للعطاء المعين، أو (ب)
المقترض عيّنه (Appendix A footnote 2). كل سجل طرف
مرشّح واحد: المرجع والتاريخ والطرف بيتكتبوا زي ما
هما. نوع الطرف والأساس صريحين من غير افتراضي، وخانات
الأساس التاني بتترفض.
المصدر: World Bank SPD Small Works Appendix A footnote 2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(A nominated sub-contractor, consultant, manufacturer or
supplier, or service provider is one which has been
included by the bidder in its pre-qualification
application or bid because it brings specific and
critical experience and know-how that allow the bidder
to meet the qualification requirements for the
particular bid, or appointed by the Borrower, Appendix A
footnote 2.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مقدم العرض ضمّنه Bidder-included</th>
<th>المقترض عيّنه Borrower-appointed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["bidder_included"]}</td>
<td class='num'>{totals["borrower_appointed"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش أطراف مرشّحة — no nominated parties yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/nominated-parties'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
{_entry_inputs()}
</div>
<button>سجل — Record nominated party</button></form></div>"""
        return page("أساس الطرف المرشّح — Nominated party basis", body)

    def _nominated_party_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>تاريخ التسجيل Recorded on: {esc(row["recorded_on"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(nominated_party_standing(row))}</strong></p>
<form method='post' action='/nominated-parties/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct nominated party</button></form>
<form method='post' action='/nominated-parties/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_nominated_party(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_nominated_party(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/nominated-parties")
        self.store.audit(contract_id, "nominated_parties", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/nominated-parties")

    def nominated_parties_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_nominated_party(entry_id)
        if not row:
            return error_page(["nominated party entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_nominated_party(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_nominated_party_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown nominated party action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/nominated-parties")
        self.store.audit(row["contract_id"], f"nominated_parties_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/nominated-parties")

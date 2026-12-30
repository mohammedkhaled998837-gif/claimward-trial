"""Area permits and consents register page (SPD Appendix B(d)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_area_permits import ENTRY_FIELDS, area_permit_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_ISSUED_FIELDS = ENTRY_FIELDS[5:]


def _issued_inputs() -> str:
    return """
<div><label>حالة الإصدار Issued state *</label>
<select name='issued_state' required>
<option value=''>اختر — choose</option>
<option value='issued'>صدر التصريح — permit issued</option>
<option value='not_issued'>لسه ما صدرش — not issued</option>
</select></div>
<div><label>تاريخ الإصدار Issued date</label>
<input name='issued_date' type='date'></div>
<div><label>تاريخ التقديم للمهندس المقيم Submitted to resident engineer</label>
<input name='submitted_date' type='date'></div>
<div><label>إجراءات المتابعة Actions to follow up</label>
<input name='follow_up'></div>"""


class AreaPermitsMixin(PageHost):
    def area_permits_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_area_permits(contract_id)
        totals = self.store.area_permit_totals(contract_id)
        blocks = [self._area_permit_block(row) for row in rows]
        body = f"""
<h1>تصاريح وموافقات المناطق — Area permits and consents</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>تقارير التقدم بتعدد المناطق والمنشآت اللي محتاجة تصاريح
(المحاجر ومصانع الأسفلت والخرسانة)، وتواريخ التقديم والإصدار
(وإجراءات المتابعة لو ما صدرش)، وتواريخ التقديم للمهندس
المقيم، وحالة المنطقة (Appendix B(d)(ii)). كل سجل تصريح منطقة
واحدة: المنطقة والتصريح المطلوب وتاريخ التقديم وحالة المنطقة
بيتكتبوا زي ما هما ومفيش حاجة بتتخترع. حالة الإصدار صريحة من
غير افتراضي: صدر بتاريخ إصداره اللي مش قبل التقديم وتاريخ
تقديمه للمهندس المقيم لو اتقدم، ولو الخانة فاضية بيتمسّى لسه
ما اتقدمش ومفيش تاريخ بيتخترع؛ أو لسه ما صدرش بإجراءات
المتابعة ومن غير أي تواريخ إصدار أو تقديم.
المصدر: World Bank SPD Small Works Appendix B(d)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports list areas/facilities with permits required,
dates of application, dates issued — actions to follow up if
not issued — dates submitted to the resident engineer and the
status of the area, Appendix B(d)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>صدرت Issued</th>
<th>لسه ما صدرتش Not issued</th><th>اتقدمت Submitted</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["issued"]}</td>
<td class='num'>{totals["not_issued"]}</td>
<td class='num'>{totals["submitted"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش تصاريح مناطق مسجلة — no area permits recorded yet.</p>"}
<div class='card'><h2>تصريح جديد — New area permit</h2>
<form method='post' action='/contracts/{contract_id}/area-permits'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المنطقة أو المنشأة Area/facility *</label>
<input name='area' required></div>
<div><label>التصريح المطلوب Permit required *</label>
<input name='permit_required' required></div>
<div><label>تاريخ التقديم Application date *</label>
<input name='application_date' type='date' required></div>
<div><label>حالة المنطقة Area status *</label>
<input name='area_status' required></div>
{_issued_inputs()}
</div>
<button>سجل — Record area permit</button></form></div>"""
        return page("تصاريح وموافقات المناطق", body)

    def _area_permit_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["area"])}</h2>
<p>التصريح Permit: {esc(row["permit_required"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(area_permit_standing(row))}</strong></p>
<form method='post' action='/area-permits/{row["id"]}/correct'>
<div class='grid'>
{_issued_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة الإصدار — Correct issued state</button></form>
<form method='post' action='/area-permits/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_area_permit(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_area_permit(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/area-permits")
        self.store.audit(contract_id, "area_permits", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/area-permits")

    def area_permit_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_area_permit(entry_id)
        if not row:
            return error_page(["area permit entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_ISSUED_FIELDS, "reason")}
                self.store.correct_area_permit(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_area_permit_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown area permit action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/area-permits")
        self.store.audit(row["contract_id"], f"area_permits_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/area-permits")

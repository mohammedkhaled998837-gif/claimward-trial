"""Incident & allegation notification register page (SPD GCC 30.5)."""

from __future__ import annotations

from typing import Any

from ..store_incident_notifications import (
    CATEGORIES,
    ENTRY_FIELDS,
    KINDS,
    PLACES,
    SEA_TYPES,
    notification_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _date_inputs() -> str:
    return """
<div><label>تاريخ إبلاغ مدير المشروع PM informed date</label>
<input name='notified_date' type='date'></div>
<div><label>ميعاد التفاصيل الكاملة المتفق عليه Full details agreed due</label>
<input name='full_details_due' type='date'></div>
<div><label>تاريخ تقديم التفاصيل الكاملة Full details supplied date</label>
<input name='full_details_date' type='date'></div>"""


class IncidentNotificationsMixin(PageHost):
    def incident_notifications_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = str(query.get("as_of") or "").strip()
        rows = self.store.list_incident_notifications(contract_id)
        totals = self.store.incident_notification_totals(contract_id)
        blocks = [self._notification_block(row, as_of) for row in rows]
        body = f"""
<h1>إخطارات الحوادث والادعاءات — Incident &amp; allegation notifications</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>غير تقارير التقدم، المقاول يبلّغ مدير المشروع فورًا بأي ادعاء
أو حادثة أو حادث في الموقع له أو ممكن يكون له أثر سلبي كبير على
البيئة أو المجتمعات المتأثرة أو الجمهور أو أفراد صاحب العمل أو
مدير المشروع أو المقاول، ومنه الوفاة أو الإصابة الخطيرة والضرر
بالممتلكات الخاصة وحوادث الأمن السيبراني وادعاءات SEA/SH، وكمان
اللي في مقر مقاول باطن أو مورّد. التفاصيل الكاملة في المدة
المتفق عليها مع مدير المشروع. «فورًا» من غير عدد أيام مخترع:
التأخير بيظهر كحقيقة، والتأخر عن التفاصيل بيتحكم عليه بس بتاريخ
as-of مختار. بيانات SEA/SH سرية.
المصدر: World Bank SPD Small Works GCC 30.5
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall inform the Project Manager immediately of
any allegation, incident or accident in the Site which has or is
likely to have a significant adverse effect...)</p>
<form method='get' action='/contracts/{contract_id}/incident-notifications'>
<label>احكم على التأخر بتاريخ As-of date</label>
<input name='as_of' type='date' value='{esc(as_of)}'>
<button class='secondary'>اعرض — Show</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>ادعاء Allegation</th>
<th>حادثة Incident</th><th>حادث Accident</th>
<th>اتبلّغ Notified</th><th>لسه ما اتبلّغش Not yet notified</th>
<th>تفاصيل كاملة اتقدمت Full details supplied</th>
<th>تفاصيل مستنية Full details awaiting</th><th>SEA/SH</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["allegation"]}</td>
<td class='num'>{totals["incident"]}</td>
<td class='num'>{totals["accident"]}</td>
<td class='num'>{totals["notified"]}</td>
<td class='num'>{totals["not_notified"]}</td>
<td class='num'>{totals["full_details_supplied"]}</td>
<td class='num'>{totals["full_details_awaiting"]}</td>
<td class='num'>{totals["sea_sh"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش إخطارات — no notifications yet.</p>"}
<div class='card'><h2>إخطار جديد — New notification</h2>
<form method='post' action='/contracts/{contract_id}/incident-notifications'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>{_options(KINDS)}
</select></div>
<div><label>الفئة Category *</label>
<select name='category' required>
<option value=''>اختر — choose</option>{_options(CATEGORIES)}
</select></div>
<div><label>اسم الأثر التاني Other effect name</label>
<input name='other_category'></div>
<div><label>المكان Place *</label>
<select name='place' required>
<option value=''>اختر — choose</option>{_options(PLACES)}
</select></div>
<div><label>صاحب المقر Premises party</label>
<input name='premises_party'></div>
<div><label>الوصف Description *</label><input name='description' required></div>
<div><label>تاريخ الحدوث Occurred date *</label>
<input name='occurred_date' type='date' required></div>
<div><label>تاريخ العلم Awareness date *</label>
<input name='aware_date' type='date' required></div>
{_date_inputs()}
<div><label>نوع ادعاء SEA/SH type</label>
<select name='sea_type'>
<option value=''>اختر — choose</option>{_options(SEA_TYPES)}
</select></div>
<div><label>النوع Gender (SEA/SH)</label><input name='sea_gender'></div>
<div><label>العمر Age (SEA/SH)</label><input name='sea_age'></div>
</div>
<button>سجل — Record notification</button></form></div>"""
        return page("إخطارات الحوادث والادعاءات", body)

    def _notification_block(self, row: dict[str, Any], as_of: str) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        sea = ""
        if row["category"] == "sea_sh":
            sea = (
                f"<br>SEA/SH (confidential): {esc(SEA_TYPES[row['sea_type']])} | "
                f"{esc(row['sea_gender'])} | age {esc(row['sea_age'])}"
            )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(KINDS[row["kind"]])}</h2>
<p>{esc(CATEGORIES[row["category"]])} {esc(row["other_category"])} |
{esc(PLACES[row["place"]])} {esc(row["premises_party"])}<br>
{esc(row["description"])}<br>
حدث Occurred: {esc(row["occurred_date"])} | علم Aware:
{esc(row["aware_date"])} | اتبلّغ Notified:
{esc(row["notified_date"] or "not yet notified")}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(notification_standing(row, as_of))}</strong>{sea}</p>
<form method='post' action='/incident-notifications/{row["id"]}/correct'>
<div class='grid'>
{_date_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح التواريخ — Correct dates</button></form>
<form method='post' action='/incident-notifications/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_incident_notification(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_incident_notification(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/incident-notifications")
        self.store.audit(contract_id, "incident_notification", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/incident-notifications")

    def incident_notification_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_incident_notification(entry_id)
        if not row:
            return error_page(["incident notification entry not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k) for k in ("notified_date", "full_details_due", "full_details_date", "reason")
                }
                self.store.correct_incident_notification(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_incident_notification_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown incident notification action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/incident-notifications")
        self.store.audit(row["contract_id"], f"incident_notification_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/incident-notifications")

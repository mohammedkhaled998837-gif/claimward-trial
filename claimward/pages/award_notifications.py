"""Notification of Intention to Award page (Section X)."""

from __future__ import annotations

from typing import Any

from ..store_award_notifications import award_notifications_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "transmitted_on",
    "recipient_bidder",
    "successful_bidder",
    "transmission_method",
    "recipient_standing",
    "unsuccessful_reason",
    "response_kind",
    "response_on",
    "response_detail",
    "no_response_basis",
)
_CORRECT_FIELDS = (
    "recipient_bidder",
    "successful_bidder",
    "transmission_method",
    "recipient_standing",
    "unsuccessful_reason",
    "response_kind",
    "response_on",
    "response_detail",
    "no_response_basis",
)


def _entry_inputs() -> str:
    return """
<div><label>المستلم Recipient Bidder *</label>
<input name='recipient_bidder' required></div>
<div><label>المقدم الناجح Successful Bidder *</label>
<input name='successful_bidder' required></div>
<div><label>طريقة الإرسال Transmission method *</label>
<select name='transmission_method' required>
<option value=''>اختر — choose</option>
<option value='email'>بريد إلكتروني — email</option>
<option value='fax'>فاكس — fax</option>
</select></div>
<div><label>وضع المستلم Recipient standing *</label>
<select name='recipient_standing' required>
<option value=''>اختر — choose</option>
<option value='successful'>ناجح — successful</option>
<option value='unsuccessful'>غير ناجح — unsuccessful</option>
</select></div>
<div><label>سبب عدم النجاح Unsuccessful reason</label>
<input name='unsuccessful_reason'></div>
<div><label>الرد Response *</label>
<select name='response_kind' required>
<option value=''>اختر — choose</option>
<option value='no_response'>مفيش رد — no response</option>
<option value='debriefing_requested'>طلب توضيح — debriefing requested</option>
<option value='complaint_submitted'>شكوى شراء — procurement-related complaint</option>
</select></div>
<div><label>تاريخ الرد Response on</label>
<input name='response_on'></div>
<div><label>تفاصيل الرد Response detail</label>
<input name='response_detail'></div>
<div><label>أساس عدم الرد No-response basis</label>
<input name='no_response_basis'></div>"""


class AwardNotificationsMixin(PageHost):
    def award_notifications_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_award_notifications(contract_id)
        totals = self.store.award_notifications_totals(contract_id)
        blocks = [self._award_notifications_block(row) for row in rows]
        body = f"""
<h1>إخطار نية الترسية — Notification of Intention to Award</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>إخطار نية الترسية بيتبعت لكل مقدم عرض قدم عرضًا (إلا لو
استلم قبل كده إخطار استبعاد في مرحلة وسيطة)، وبيتبعت لكل
المقدمين في نفس الوقت بالإيميل أو الفاكس في تاريخ مكتوب،
وإرساله بيبدأ فترة التوقف Standstill Period. الإخطار بيسمّي
المقدم الناجح وسبب أو أسباب عدم نجاح عرض المستلم. أثناء
فترة التوقف المستلم يقدر يطلب توضيح debriefing و/أو يقدم
شكوى متعلقة بالشراء بتطعن في قرار الترسية. كل سجل إخطار
واحد لمقدم واحد: المرجع وتاريخ الإرسال والمستلم والمقدم
الناجح بيتكتبوا زي ما هما، ومفيش تاريخ فترة توقف أو موعد
نهائي بيتحسب أو بيتخترع. طريقة الإرسال ووضع المستلم والرد
صريحين من غير افتراضي: ناجح من غير سبب عدم نجاح، أو غير
ناجح بسبب مكتوب؛ ومفيش رد بأساسه ومن غير تاريخ/تفاصيل رد،
أو طلب توضيح/شكوى بتاريخه وتفاصيله ومن غير أساس عدم رد،
والخانات المتقاطعة بتترفض.
المصدر: World Bank SPD Small Works Section X Contract Forms,
Notification of Intention to Award
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Notification of Intention to Award is transmitted to
all Bidders simultaneously; its transmission begins the
Standstill Period, during which a debriefing may be
requested and/or a Procurement-related Complaint submitted.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>ناجح Successful</th>
<th>غير ناجح Unsuccessful</th><th>طلب توضيح Debriefing</th>
<th>شكوى Complaint</th><th>مفيش رد No response</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["successful"]}</td>
<td class='num'>{totals["unsuccessful"]}</td>
<td class='num'>{totals["debriefing_requested"]}</td>
<td class='num'>{totals["complaint_submitted"]}</td>
<td class='num'>{totals["no_response"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات إخطار نية ترسية — no award notification records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/award-notifications'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ الإرسال Transmitted on *</label>
<input name='transmitted_on' required></div>
{_entry_inputs()}
</div>
<button>سجل — Record award notification</button></form></div>"""
        return page("إخطار نية الترسية", body)

    def _award_notifications_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>تاريخ الإرسال Transmitted on: {esc(row["transmitted_on"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(award_notifications_standing(row))}</strong></p>
<form method='post' action='/award-notifications/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct award notification</button></form>
<form method='post' action='/award-notifications/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_award_notifications(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_award_notifications(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/award-notifications")
        self.store.audit(contract_id, "award_notifications", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/award-notifications")

    def award_notifications_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_award_notifications(entry_id)
        if not row:
            return error_page(["award notification entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_award_notifications(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_award_notifications_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown award notification action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/award-notifications")
        self.store.audit(row["contract_id"], f"award_notifications_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/award-notifications")

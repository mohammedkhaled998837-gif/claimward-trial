"""Appointment of the Adjudicator register page (SPD GCC 23.1-23.2)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ("reference", "occasion", "occasion_date")
_OCCASION_LABELS = {
    "initial": "تعيين أول مع خطاب القبول — initial, at the Letter of Acceptance",
    "replacement_resigned": "بديل بعد استقالة — replacement, resigned",
    "replacement_died": "بديل بعد وفاة — replacement, died",
    "replacement_not_functioning": "بديل باتفاق الطرفين إنه مش شغال — replacement, not functioning",
}


class AdjudicatorMixin(PageHost):
    def adjudicator_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "adjudicator")
        if error is not None:
            return error
        rows = self.store.list_adjudicator_appointments(contract_id)
        counts = self.store.adjudicator_counts(contract_id, as_of)
        overdue = (
            f"authority past its 14 days {counts['authority_overdue']} as of {as_of.isoformat()}"
            if as_of is not None
            else "authority not judged (choose an as-of date)"
        )
        blocks = [self._appointment_block(r, as_of) for r in rows]
        occasion_options = "".join(
            f"<option value='{value}'>{esc(label)}</option>" for value, label in _OCCASION_LABELS.items()
        )
        body = f"""
<h1>تعيين المحكّم — Appointment of the Adjudicator</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المحكّم بيتعيّن باتفاق المالك والمقاول مع إصدار خطاب القبول، ولو
المالك ما وافقش في خطاب القبول يطلب من سلطة التعيين المسمّاة في
الشروط الخاصة PCC تعيّنه خلال 14 يوم من استلام الطلب (GCC 23.1).
لو المحكّم استقال أو مات أو الطرفين اتفقوا إنه مش شغال، يتعيّن
بديل باتفاقهم، ولو اختلفوا خلال 30 يوم سلطة التعيين تعيّنه بطلب
أي طرف خلال 14 يوم (GCC 23.2).
المصدر: SPD Small Works Sep 2025 GCC 23.1–23.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
المناسبة وطريقة التعيين اختيار صريح — مفيش اختيار متعلّم من
الأول — وميعاد الـ14 يوم بيتحسب من تاريخ استلام الطلب المسجل.</p>
<p>المناسبات Occasions: standing {counts["standing"]} |
appointed jointly {counts["appointed_jointly"]} |
by authority {counts["appointed_by_authority"]} |
awaiting appointment {counts["awaiting_appointment"]} |
awaiting authority {counts["awaiting_authority"]} |
{overdue} | appointed late {counts["appointed_late"]}</p>
<form method='get' action='/contracts/{contract_id}/adjudicator'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش مناسبات تعيين مسجلة — no appointment occasions recorded yet.</p>"}
<div class='card'><h2>مناسبة تعيين جديدة — New appointment occasion</h2>
<form method='post' action='/contracts/{contract_id}/adjudicator'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المناسبة Occasion *</label>
<select name='occasion' required><option value=''>— اختر Choose —</option>
{occasion_options}</select></div>
<div><label>تاريخ المناسبة Occasion date *</label>
<input name='occasion_date' placeholder='YYYY-MM-DD' required></div>
</div><button>سجل المناسبة — Record occasion</button></form></div>"""
        return page("تعيين المحكّم", body)

    def _appointment_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        occasion_date = date.fromisoformat(r["occasion_date"])
        if r["adjudicator_name"]:
            if r["appointed_by"] == "jointly":
                state = f"اتعيّن appointed {esc(r['adjudicator_name'])} jointly {esc(r['appointed_date'])}"
                if r["occasion"] != "initial":
                    window_end = occasion_date + timedelta(days=30)
                    if date.fromisoformat(r["appointed_date"]) > window_end:
                        state += f" — after the 30-day joint window ending {window_end.isoformat()}"
            else:
                deadline = date.fromisoformat(r["request_received_date"]) + timedelta(days=14)
                late = (date.fromisoformat(r["appointed_date"]) - deadline).days
                state = (
                    f"اتعيّن appointed {esc(r['adjudicator_name'])} by"
                    f" {esc(r['appointing_authority'])} {esc(r['appointed_date'])}"
                )
                state += (
                    f" — {late} day(s) late after the 14-day deadline {deadline.isoformat()}"
                    if late > 0
                    else f" — within 14 days of the request (deadline {deadline.isoformat()})"
                )
        elif r["request_received_date"]:
            deadline = date.fromisoformat(r["request_received_date"]) + timedelta(days=14)
            if as_of is not None and deadline < as_of:
                past = (as_of - deadline).days
                state = (
                    f"مستني سلطة التعيين awaiting appointment —"
                    f" {esc(r['appointing_authority'])} is {past} day(s) past"
                    f" its 14 days (deadline {deadline.isoformat()})"
                    f" as of {as_of.isoformat()}"
                )
            elif as_of is not None:
                state = (
                    f"مستني سلطة التعيين awaiting appointment —"
                    f" {esc(r['appointing_authority'])} to appoint by"
                    f" {deadline.isoformat()} as of {as_of.isoformat()}"
                )
            else:
                state = (
                    f"مستني سلطة التعيين awaiting appointment —"
                    f" {esc(r['appointing_authority'])} to appoint by"
                    f" {deadline.isoformat()} (choose an as-of date to judge it)"
                )
        else:
            state = "مستني التعيين awaiting appointment"
            if r["occasion"] != "initial":
                window_end = occasion_date + timedelta(days=30)
                state += f" — 30-day joint window to {window_end.isoformat()}"
        action = "cancel" if standing else "restore"
        label = "الغِ المناسبة بسبب — Cancel occasion" if standing else "استرجع المناسبة بسبب — Restore occasion"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
المناسبة Occasion: {esc(_OCCASION_LABELS.get(r["occasion"], r["occasion"]))}
| تاريخها Occasion date: {esc(r["occasion_date"])}<br>
{state}</p>
<form method='post' action='/adjudicator/{r["id"]}/request'>
<input name='appointing_authority' placeholder='سلطة التعيين في الـPCC — Appointing Authority' required>
<input name='request_received_date' placeholder='تاريخ استلام الطلب Request received YYYY-MM-DD' required>
<button class='secondary'>سجل الطلب — Record request</button></form>
<form method='post' action='/adjudicator/{r["id"]}/withdraw-request'>
<input name='reason' placeholder='سبب سحب الطلب — withdrawal reason' required>
<button class='secondary'>اسحب الطلب — Withdraw request</button></form>
<form method='post' action='/adjudicator/{r["id"]}/appoint'>
<input name='adjudicator_name' placeholder='اسم المحكّم Adjudicator name' required>
<select name='appointed_by' required><option value=''>— اختر Choose —</option>
<option value='jointly'>باتفاق الطرفين — jointly</option>
<option value='appointing_authority'>بسلطة التعيين — by the Appointing Authority</option></select>
<input name='appointed_date' placeholder='تاريخ التعيين Appointed YYYY-MM-DD' required>
<button class='secondary'>سجل التعيين — Record appointment</button></form>
<form method='post' action='/adjudicator/{r["id"]}/withdraw-appointment'>
<input name='reason' placeholder='سبب سحب التعيين — withdrawal reason' required>
<button class='secondary'>اسحب التعيين — Withdraw appointment</button></form>
<form method='post' action='/adjudicator/{r["id"]}/correct'>
<input name='adjudicator_name' value='{esc(r["adjudicator_name"] or "")}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح الاسم — Correct name</button></form>
<form method='post' action='/adjudicator/{r["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_adjudicator_appointment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_adjudicator_appointment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/adjudicator")
        self.store.audit(contract_id, "adjudicator_appointment", fields["reference"])
        return redirect(f"/contracts/{contract_id}/adjudicator")

    def adjudicator_action(self, appointment_id: int, form: Form, action: str) -> Response:
        row = self.store.get_adjudicator_appointment(appointment_id)
        if not row:
            return error_page(["adjudicator appointment not found"], status=404)
        try:
            if action == "request":
                fields = {k: _first(form, k) for k in ("appointing_authority", "request_received_date")}
                self.store.record_adjudicator_request(appointment_id, fields)
            elif action == "withdraw-request":
                self.store.withdraw_adjudicator_request(appointment_id, {"reason": _first(form, "reason")})
            elif action == "appoint":
                fields = {k: _first(form, k) for k in ("adjudicator_name", "appointed_by", "appointed_date")}
                self.store.record_adjudicator_appointment(appointment_id, fields)
            elif action == "withdraw-appointment":
                self.store.withdraw_adjudicator_appointment(appointment_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("adjudicator_name", "reason")}
                self.store.correct_adjudicator_appointment(appointment_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown adjudicator action {action}"], status=404)
                self.store.set_adjudicator_appointment_status(appointment_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/adjudicator")
        self.store.audit(row["contract_id"], f"adjudicator_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/adjudicator")

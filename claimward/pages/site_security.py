"""Security of the site page (SPD GCC 29.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ("reference", "kind", "subject", "event_date", "description", "purpose")
_KIND_LABELS = {
    "security_plan": "خطة إدارة الأمن — security management plan",
    "authorized_notice": "إخطار أشخاص مصرّح لهم — authorized-personnel notice",
    "security_personnel": "فرد أمن — security personnel",
    "unauthorized_incident": "حادث شخص غير مصرّح — unauthorized-person incident",
    "use_of_force": "حادث استخدام قوة — use-of-force incident",
}


class SiteSecurityMixin(PageHost):
    def site_security_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "site-security")
        if error is not None:
            return error
        rows = self.store.list_site_security_records(contract_id)
        counts = self.store.site_security_counts(contract_id, as_of)
        blocks = [self._record_block(r, as_of) for r in rows]
        kind_options = "".join(
            f"<option value='{value}'>{esc(label)}</option>" for value, label in _KIND_LABELS.items()
        )
        body = f"""
<h1>أمن الموقع — Security of the site</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول مسؤول عن أمن الموقع ومنع غير المصرّح لهم من دخوله؛
المصرّح لهم هم أفراد المقاول وصاحب العمل ومن يحددهم إخطار من
صاحب العمل أو مدير المشروع. خطة إدارة الأمن بتتقدم لعدم ممانعة
مدير المشروع، وأفراد الأمن عليهم فحص خلفية وتدريب على استخدام
القوة والسلوك المناسب، ومفيش استخدام قوة إلا لغرض وقائي أو
دفاعي وبما يتناسب مع التهديد (GCC 29.1).
المصدر: SPD Small Works Sep 2025 GCC 29.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
النوع وغرض استخدام القوة اختيار صريح — مفيش اختيار متعلّم
من الأول — وفرد الأمن الناقصه فحص أو تدريب بيتمسّى.</p>
<p>السجلات Records: standing {counts["standing"]} |
plans {counts["plans"]} |
awaiting PM No-objection {counts["awaiting_no_objection"]} |
no-objection {counts["no_objection"]} | objected {counts["objected"]} |
authorized notices {counts["authorized_notices"]} |
security personnel {counts["security_personnel"]} |
missing background check {counts["missing_check"]} |
missing training {counts["missing_training"]} |
unauthorized incidents {counts["unauthorized_incidents"]} |
use of force {counts["use_of_force"]} |
force not preventive/defensive {counts["force_not_preventive_defensive"]}</p>
<form method='get' action='/contracts/{contract_id}/site-security'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش سجلات — no records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/site-security'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required><option value=''>— اختر Choose —</option>
{kind_options}</select></div>
<div><label>الموضوع/الشخص Subject *</label><input name='subject' required></div>
<div><label>التاريخ Date *</label>
<input name='event_date' placeholder='YYYY-MM-DD' required></div>
<div><label>الوصف Description *</label><input name='description' required></div>
<div><label>غرض القوة Force purpose (use of force only)</label>
<select name='purpose'><option value=''>— اختر Choose —</option>
<option value='preventive'>وقائي — preventive</option>
<option value='defensive'>دفاعي — defensive</option>
<option value='other'>غير كده — other</option></select></div>
</div><button>سجل — Record</button></form></div>"""
        return page("أمن الموقع", body)

    def _record_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        if r["kind"] == "security_plan":
            if r["decision"] == "no_objection":
                state = f"عدم ممانعة مدير المشروع PM No-objection {esc(r['decision_date'])}"
            elif r["decision"] == "objection":
                state = f"اعتراض مدير المشروع PM objection {esc(r['decision_date'])}"
            elif as_of is not None:
                waiting = (as_of - date.fromisoformat(r["event_date"])).days
                state = (
                    f"مستني عدم ممانعة مدير المشروع awaiting PM No-objection"
                    f" — {waiting} day(s) waiting as of {as_of.isoformat()}"
                )
            else:
                state = (
                    "مستني عدم ممانعة مدير المشروع awaiting PM No-objection (choose an as-of date to count the wait)"
                )
        elif r["kind"] == "security_personnel":
            missing = []
            if not r["check_date"]:
                missing.append("missing background check")
            if not r["training_date"]:
                missing.append("missing training")
            state = (
                "فحص خلفية background check "
                + (esc(r["check_date"]) if r["check_date"] else "—")
                + " | تدريب training "
                + (esc(r["training_date"]) if r["training_date"] else "—")
                + (f" | {' و '.join(missing)}" if missing else " | مكتمل complete")
            )
        elif r["kind"] == "use_of_force":
            if r["purpose"] == "other":
                state = "استخدام قوة مش وقائي/دفاعي — force not preventive/defensive (GCC 29.1)"
            else:
                state = f"استخدام قوة {esc(r['purpose'])} — preventive/defensive purpose recorded"
        elif r["kind"] == "authorized_notice":
            state = "أشخاص مصرّح لهم بإخطار — authorized by notice (GCC 29.1)"
        else:
            state = "شخص غير مصرّح — unauthorized person incident (GCC 29.1)"
        action = "cancel" if standing else "restore"
        label = "الغِ السجل بسبب — Cancel record" if standing else "استرجع السجل بسبب — Restore record"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
النوع Kind: {esc(_KIND_LABELS.get(r["kind"], r["kind"]))}
| الموضوع Subject: {esc(r["subject"])}
| التاريخ Date: {esc(r["event_date"])}<br>
الوصف Description: {esc(r["description"])}<br>
{state}</p>
<form method='post' action='/site-security/{r["id"]}/decision'>
<select name='decision' required><option value=''>— اختر Choose —</option>
<option value='no_objection'>عدم ممانعة — No-objection</option>
<option value='objection'>اعتراض — objection</option></select>
<input name='decision_date' placeholder='تاريخ القرار Decision YYYY-MM-DD' required>
<button class='secondary'>سجل قرار مدير المشروع — Record PM decision</button></form>
<form method='post' action='/site-security/{r["id"]}/withdraw-decision'>
<input name='reason' placeholder='سبب سحب القرار — withdrawal reason' required>
<button class='secondary'>اسحب القرار — Withdraw decision</button></form>
<form method='post' action='/site-security/{r["id"]}/check'>
<input name='fact_date' placeholder='تاريخ فحص الخلفية Background check YYYY-MM-DD' required>
<button class='secondary'>سجل فحص الخلفية — Record background check</button></form>
<form method='post' action='/site-security/{r["id"]}/withdraw-check'>
<input name='reason' placeholder='سبب سحب الفحص — withdrawal reason' required>
<button class='secondary'>اسحب الفحص — Withdraw check</button></form>
<form method='post' action='/site-security/{r["id"]}/training'>
<input name='fact_date' placeholder='تاريخ التدريب Training YYYY-MM-DD' required>
<button class='secondary'>سجل التدريب — Record training</button></form>
<form method='post' action='/site-security/{r["id"]}/withdraw-training'>
<input name='reason' placeholder='سبب سحب التدريب — withdrawal reason' required>
<button class='secondary'>اسحب التدريب — Withdraw training</button></form>
<form method='post' action='/site-security/{r["id"]}/correct'>
<input name='description' value='{esc(r["description"])}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح الوصف — Correct description</button></form>
<form method='post' action='/site-security/{r["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_site_security_record(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_site_security_record(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-security")
        self.store.audit(contract_id, "site_security_record", fields["reference"])
        return redirect(f"/contracts/{contract_id}/site-security")

    def site_security_action(self, record_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_security_record(record_id)
        if not row:
            return error_page(["site security record not found"], status=404)
        try:
            if action == "decision":
                fields = {k: _first(form, k) for k in ("decision", "decision_date")}
                self.store.record_site_security_decision(record_id, fields)
            elif action == "withdraw-decision":
                self.store.withdraw_site_security_decision(record_id, {"reason": _first(form, "reason")})
            elif action in ("check", "training"):
                self.store.record_site_security_fact(record_id, action, {"fact_date": _first(form, "fact_date")})
            elif action in ("withdraw-check", "withdraw-training"):
                self.store.withdraw_site_security_fact(
                    record_id, action.removeprefix("withdraw-"), {"reason": _first(form, "reason")}
                )
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_site_security_record(record_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown site security action {action}"], status=404)
                self.store.set_site_security_record_status(record_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-security")
        self.store.audit(row["contract_id"], f"site_security_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-security")

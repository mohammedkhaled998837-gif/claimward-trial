"""Early warning register page (SPD GCC 35)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..money import fmt
from ..store_early_warnings import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_EFFECT_AR = {
    "quality": "جودة الشغل — quality of the work",
    "price": "زيادة سعر العقد — increase the Contract Price",
    "delay": "تأخير تنفيذ الأعمال — delay the Works",
    "other_named": "أثر آخر مسمى في الوصف — other named effect",
}
_FIELDS = ENTRY_FIELDS


class EarlyWarningsMixin(PageHost):
    def early_warnings_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "early-warnings")
        if error is not None:
            return error
        rows = self.store.list_early_warnings(contract_id)
        exposure = self.store.early_warning_exposure(contract_id)
        if exposure:
            exposure_lines = "<br>".join(
                f"التعرض المقدر الواقف standing estimated price exposure {esc(currency)}: <strong>{fmt(total)}</strong>"
                for currency, total in sorted(exposure.items())
            )
        else:
            exposure_lines = (
                "التعرض المقدر الواقف standing estimated price exposure: مفيش تقدير واقف — no standing estimate yet"
            )
        blocks = [self._early_warning_block(w, as_of) for w in rows]
        effect_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _EFFECT_AR.items())
        body = f"""
<h1>الإنذار المبكر — Early warning</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول ينذر مدير المشروع في أقرب فرصة بأحداث مستقبلية محتملة
ممكن تأثر على جودة الشغل أو تزود سعر العقد أو تأخر تنفيذ الأعمال.
ومدير المشروع ممكن يطلب تقدير الأثر المتوقع على سعر العقد وتاريخ
الإتمام، ويتقدم في أقرب وقت ممكن عمليًا (GCC 35.1). وبعدها تعاون
على مقترحات تجنب الأثر أو تقليله وتنفيذ تعليمات مدير المشروع
الناتجة (GCC 35.2). المصدر: SPD Small Works Sep 2025 GCC 35
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
مفيش أثر افتراضي: اختر الأثر المتوقع وسجّل كل حاجة زي ما حصلت،
واكتب 0 في التقدير لو مفيش أثر سعري أو تأخير متوقع.</p>
<p>{exposure_lines}</p>
<form method='get' action='/contracts/{contract_id}/early-warnings'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش إنذارات مسجلة — no early warnings recorded yet.</p>"}
<div class='card'><h2>إنذار جديد — New early warning</h2>
<form method='post' action='/contracts/{contract_id}/early-warnings'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الأثر المتوقع Expected effect *</label>
<select name='effect_kind' required><option value=''>— اختر — choose —</option>{effect_options}</select></div>
<div><label>تاريخ الإنذار Date warned *</label>
<input name='warned_date' placeholder='YYYY-MM-DD' required></div>
<div><label>طلب التقدير Estimate requested (لو اتطلب)</label>
<input name='estimate_requested_date' placeholder='YYYY-MM-DD'></div>
<div><label>الوصف Description *</label><input name='description' required></div>
</div><button>سجل الإنذار — Record warning</button></form></div>"""
        return page("الإنذار المبكر", body)

    def _early_warning_block(self, w: dict[str, Any], as_of: date | None) -> str:
        standing = w["status"] == "standing"
        notes = []
        if w["estimate_requested_date"] and not w["estimate_date"]:
            if as_of is not None:
                waited = (as_of - date.fromisoformat(w["estimate_requested_date"])).days
                notes.append(
                    f"مستني التقدير من {esc(w['estimate_requested_date'])} —"
                    f" awaiting estimate {waited} days as of {as_of.isoformat()}"
                )
            else:
                notes.append(
                    f"مستني التقدير من {esc(w['estimate_requested_date'])} —"
                    " awaiting estimate (choose an as-of date to count the wait)"
                )
        estimate = "لسه مفيش تقدير — no estimate recorded"
        if w["estimate_date"]:
            estimate = (
                f"التقدير Estimate {esc(w['estimate_date'])}: أثر سعري price"
                f" effect <strong>{fmt(w['estimate_price_effect'])}"
                f" {esc(w['estimate_currency'])}</strong>، تأخير delay"
                f" {esc(w['estimate_delay_days'])} يوم day(s)"
            )
        instruction = "لسه مفيش تعليمات — no PM instruction recorded"
        if w["instruction_reference"]:
            instruction = (
                f"تعليمات مدير المشروع PM instruction {esc(w['instruction_reference'])} {esc(w['instruction_date'])}"
            )
        action = "cancel" if standing else "restore"
        label = "الغِ الإنذار بسبب — Cancel warning" if standing else "استرجع الإنذار بسبب — Restore warning"
        return f"""
<div class='card'><h2>{esc(w["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
{esc(_EFFECT_AR.get(w["effect_kind"], w["effect_kind"]))} |
تاريخ الإنذار Warned: {esc(w["warned_date"])}<br>
{esc(w["description"])}<br>
{estimate}<br>{instruction}<br>
{"<br>".join(notes)}</p>
<form method='post' action='/early-warnings/{w["id"]}/estimate'>
<input name='estimate_date' placeholder='تاريخ التقدير Estimate date YYYY-MM-DD' required>
<input name='estimate_price_effect' placeholder='الأثر السعري Price effect (0 لو مفيش)' required>
<input name='estimate_currency' placeholder='العملة Currency' required>
<input name='estimate_delay_days' placeholder='التأخير بالأيام Delay days (0 لو مفيش)' required>
<button class='secondary'>سجل التقدير — Record estimate</button></form>
<form method='post' action='/early-warnings/{w["id"]}/withdraw-estimate'>
<input name='reason' placeholder='سبب سحب التقدير — withdrawal reason' required>
<button class='secondary'>اسحب التقدير — Withdraw estimate</button></form>
<form method='post' action='/early-warnings/{w["id"]}/instruction'>
<input name='instruction_reference' placeholder='مرجع التعليمات Instruction reference' required>
<input name='instruction_date' placeholder='تاريخ التعليمات Instruction date YYYY-MM-DD' required>
<button class='secondary'>سجل التعليمات — Record instruction</button></form>
<form method='post' action='/early-warnings/{w["id"]}/withdraw-instruction'>
<input name='reason' placeholder='سبب سحب التعليمات — withdrawal reason' required>
<button class='secondary'>اسحب التعليمات — Withdraw instruction</button></form>
<form method='post' action='/early-warnings/{w["id"]}/correct'>
<input name='description' value='{esc(w["description"])}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح الوصف — Correct description</button></form>
<form method='post' action='/early-warnings/{w["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(w["history"])}</small></p></div>"""

    def create_early_warning(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_early_warning(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/early-warnings")
        self.store.audit(contract_id, "early_warning", fields["reference"])
        return redirect(f"/contracts/{contract_id}/early-warnings")

    def early_warning_action(self, warning_id: int, form: Form, action: str) -> Response:
        row = self.store.get_early_warning(warning_id)
        if not row:
            return error_page(["early warning not found"], status=404)
        try:
            if action == "estimate":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "estimate_date",
                        "estimate_price_effect",
                        "estimate_currency",
                        "estimate_delay_days",
                    )
                }
                self.store.record_early_warning_estimate(warning_id, fields)
            elif action == "withdraw-estimate":
                self.store.withdraw_early_warning_estimate(warning_id, {"reason": _first(form, "reason")})
            elif action == "instruction":
                fields = {k: _first(form, k) for k in ("instruction_reference", "instruction_date")}
                self.store.record_early_warning_instruction(warning_id, fields)
            elif action == "withdraw-instruction":
                self.store.withdraw_early_warning_instruction(warning_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_early_warning(warning_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown early warning action {action}"], status=404)
                self.store.set_early_warning_status(warning_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/early-warnings")
        self.store.audit(row["contract_id"], f"early_warning_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/early-warnings")

"""Site access, PM instructions & Bank audit page (GCC 21.1, 22.1-22.3)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_site_access import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ENTRY_FIELDS
_KIND_LABELS = {
    "site_access": "دخول موقع — site access (GCC 21.1)",
    "pm_instruction": "تعليمات مدير المشروع — PM instruction (GCC 22.1)",
    "bank_audit": "تفتيش/تدقيق البنك — Bank inspection & audit (GCC 22.3)",
}
_OUTCOME_LABELS = {
    "access_given": "الدخول اتسمح بيه — access given",
    "access_refused": "الدخول اترفض — access refused",
    "instruction_carried_out": "التعليمات اتنفذت — instruction carried out",
    "not_carried_out_unlawful": "ما اتنفذتش لأنها مخالفة للقانون — not carried out, unlawful",
    "records_provided": "السجلات اتقدمت — records provided",
    "records_refused": "السجلات اترفضت — records refused",
}
_OUTCOMES = {
    "site_access": ("access_given", "access_refused"),
    "pm_instruction": ("instruction_carried_out", "not_carried_out_unlawful"),
    "bank_audit": ("records_provided", "records_refused"),
}


class SiteAccessMixin(PageHost):
    def site_access_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "site-access")
        if error is not None:
            return error
        rows = self.store.list_site_access_events(contract_id)
        counts = self.store.site_access_counts(contract_id, as_of)
        overdue = (
            f"overdue {counts['overdue']} as of {as_of.isoformat()}"
            if as_of is not None
            else "overdue not judged (choose an as-of date)"
        )
        blocks = [self._event_block(r, as_of) for r in rows]
        kind_options = "".join(
            f"<option value='{value}'>{esc(label)}</option>" for value, label in _KIND_LABELS.items()
        )
        body = f"""
<h1>دخول الموقع والتعليمات والتدقيق — Site access, instructions &amp; audit</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يسمح لمدير المشروع ولأي شخص مأذون منه (منهم موظفو البنك
ومستشاروه وأصحاب المصلحة وأطراف تالتة) بدخول الموقع وأي مكان الشغل
بيتعمل فيه أو هيتعمل فيه، بما فيه التدقيق البيئي والاجتماعي
(GCC 21.1). المقاول ينفذ كل تعليمات مدير المشروع اللي بتتوافق مع
القوانين المعمول بيها في مكان الموقع (GCC 22.1)، ويحتفظ بحسابات
وسجلات دقيقة ومنظمة بتوضح تغييرات الوقت والتكاليف (GCC 22.2)،
ويسمح للبنك أو من يعيّنه بتفتيش الموقع والحسابات والسجلات
والمستندات وتدقيقها (GCC 22.3).
المصدر: SPD Small Works Sep 2025 GCC 21.1, 22.1–22.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
النوع والنتيجة اختيار صريح — مفيش اختيار متعلّم من الأول —
وتاريخ الاستحقاق بيتكتب زي ما هو في الطلب أو التعليمات.</p>
<p>الأحداث Events: standing {counts["standing"]} |
completed {counts["completed"]} | awaiting {counts["awaiting"]} |
late {counts["late"]} | {overdue} |
access given {counts["access_given"]} |
instruction carried out {counts["instruction_carried_out"]} |
not carried out (unlawful) {counts["unlawful_not_carried_out"]} |
records provided {counts["records_provided"]} |
refused {counts["refused"]}</p>
<form method='get' action='/contracts/{contract_id}/site-access'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش أحداث مسجلة — no events recorded yet.</p>"}
<div class='card'><h2>حدث جديد — New event</h2>
<form method='post' action='/contracts/{contract_id}/site-access'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required><option value=''>— اختر Choose —</option>
{kind_options}</select></div>
<div><label>مين Party *</label><input name='party_name' required></div>
<div><label>الغرض Purpose *</label><input name='purpose' required></div>
<div><label>تاريخ الحدث Event date *</label>
<input name='event_date' placeholder='YYYY-MM-DD' required></div>
<div><label>تاريخ الاستحقاق Due date *</label>
<input name='due_date' placeholder='YYYY-MM-DD' required></div>
</div><button>سجل الحدث — Record event</button></form></div>"""
        return page("دخول الموقع والتعليمات والتدقيق", body)

    def _event_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        if r["outcome"]:
            late = (date.fromisoformat(r["completed_date"]) - date.fromisoformat(r["due_date"])).days
            state = f"{esc(_OUTCOME_LABELS.get(r['outcome'], r['outcome']))} {esc(r['completed_date'])}"
            if late > 0:
                state += f" — {late} day(s) late after the due date {esc(r['due_date'])}"
        elif as_of is not None and date.fromisoformat(r["due_date"]) < as_of:
            past = (as_of - date.fromisoformat(r["due_date"])).days
            state = f"مستني awaiting — {past} day(s) overdue as of {as_of.isoformat()}"
        elif as_of is not None:
            state = f"مستني awaiting — due {esc(r['due_date'])} as of {as_of.isoformat()}"
        else:
            state = f"مستني awaiting — due {esc(r['due_date'])} (choose an as-of date to judge it)"
        outcome_options = "".join(
            f"<option value='{value}'>{esc(_OUTCOME_LABELS[value])}</option>" for value in _OUTCOMES[r["kind"]]
        )
        action = "cancel" if standing else "restore"
        label = "الغِ الحدث بسبب — Cancel event" if standing else "استرجع الحدث بسبب — Restore event"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
النوع Kind: {esc(_KIND_LABELS.get(r["kind"], r["kind"]))}
| مين Party: {esc(r["party_name"])}<br>
الغرض Purpose: {esc(r["purpose"])}<br>
تاريخ الحدث Event: {esc(r["event_date"])} | الاستحقاق Due: {esc(r["due_date"])}<br>
{state}</p>
<form method='post' action='/site-access/{r["id"]}/complete'>
<select name='outcome' required><option value=''>— اختر Choose —</option>
{outcome_options}</select>
<input name='completed_date' placeholder='تاريخ الإتمام Completed YYYY-MM-DD' required>
<button class='secondary'>سجل الإتمام — Record completion</button></form>
<form method='post' action='/site-access/{r["id"]}/withdraw-completion'>
<input name='reason' placeholder='سبب سحب الإتمام — withdrawal reason' required>
<button class='secondary'>اسحب الإتمام — Withdraw completion</button></form>
<form method='post' action='/site-access/{r["id"]}/correct'>
<input name='party_name' value='{esc(r["party_name"])}' required>
<input name='purpose' value='{esc(r["purpose"])}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح — Correct</button></form>
<form method='post' action='/site-access/{r["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_site_access_event(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_site_access_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-access")
        self.store.audit(contract_id, "site_access_event", fields["reference"])
        return redirect(f"/contracts/{contract_id}/site-access")

    def site_access_action(self, event_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_access_event(event_id)
        if not row:
            return error_page(["site access event not found"], status=404)
        try:
            if action == "complete":
                fields = {k: _first(form, k) for k in ("outcome", "completed_date")}
                self.store.complete_site_access_event(event_id, fields)
            elif action == "withdraw-completion":
                self.store.withdraw_site_access_completion(event_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("party_name", "purpose", "reason")}
                self.store.correct_site_access_event(event_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown site access action {action}"], status=404)
                self.store.set_site_access_event_status(event_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-access")
        self.store.audit(row["contract_id"], f"site_access_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-access")

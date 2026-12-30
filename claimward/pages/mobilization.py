"""Mobilization approval & C-ESMP review page (SPD GCC 16.2)."""

from __future__ import annotations

from datetime import date
from typing import Any

from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ("reference", "kind", "submitted_date", "description")
_KIND_LABELS = {
    "mobilization": "تعبئة للموقع — mobilization measures",
    "additional_msip": "خطة MSIP إضافية — additional MSIP",
    "cesmp_update": "تحديث C-ESMP بعد مراجعة — C-ESMP review update",
}


class MobilizationMixin(PageHost):
    def mobilization_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "mobilization")
        if error is not None:
            return error
        rows = self.store.list_mobilization_submissions(contract_id)
        counts = self.store.mobilization_counts(contract_id, as_of)
        due = self.store.cesmp_review_due(contract_id)
        if due is None:
            review = "next C-ESMP review not computed (no approved C-ESMP update recorded)"
        elif as_of is not None and due < as_of:
            review = (
                f"next C-ESMP review due {due.isoformat()} —"
                f" {(as_of - due).days} day(s) overdue as of {as_of.isoformat()}"
            )
        elif as_of is not None:
            review = f"next C-ESMP review due {due.isoformat()} as of {as_of.isoformat()}"
        else:
            review = f"next C-ESMP review due {due.isoformat()} (choose an as-of date to judge it)"
        blocks = [self._submission_block(r, as_of) for r in rows]
        kind_options = "".join(
            f"<option value='{value}'>{esc(label)}</option>" for value, label in _KIND_LABELS.items()
        )
        body = f"""
<h1>اعتماد التعبئة ومراجعة C-ESMP — Mobilization approval &amp; C-ESMP review</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول ما يعبّيش للموقع إلا باعتماد مدير المشروع للتدابير
المقترحة لمعالجة المخاطر البيئية والاجتماعية، بتطبيق خطط MSIP
ومدونة السلوك من العرض على الأقل. أي MSIP إضافية لازمة للشغل
الجارى بتتقدم لاعتماد مدير المشروع، وكلها مع بعض بتكوّن خطة
C-ESMP اللي المقاول يراجعها دوريًا بما لا يقل عن كل ست شهور
ويحدّثها ويقدم المحدّثة لاعتماد مدير المشروع (GCC 16.2).
المصدر: SPD Small Works Sep 2025 GCC 16.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
النوع وقرار مدير المشروع اختيار صريح — مفيش اختيار متعلّم من
الأول — وتاريخ التعبئة ما يتسجلش إلا على تقديم تعبئة معتمد
ومش قبل تاريخ الاعتماد، وميعاد المراجعة الجاية ست شهور
تقويمية من آخر اعتماد تحديث C-ESMP واقف.</p>
<p>التقديمات Submissions: standing {counts["standing"]} |
awaiting PM approval {counts["awaiting_approval"]} |
approved {counts["approved"]} | rejected {counts["rejected"]} |
mobilized {counts["mobilized"]} | {review}</p>
<form method='get' action='/contracts/{contract_id}/mobilization'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش تقديمات مسجلة — no submissions recorded yet.</p>"}
<div class='card'><h2>تقديم جديد — New submission</h2>
<form method='post' action='/contracts/{contract_id}/mobilization'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required><option value=''>— اختر Choose —</option>
{kind_options}</select></div>
<div><label>تاريخ التقديم Submitted *</label>
<input name='submitted_date' placeholder='YYYY-MM-DD' required></div>
<div><label>الوصف Description *</label><input name='description' required></div>
</div><button>سجل التقديم — Record submission</button></form></div>"""
        return page("اعتماد التعبئة ومراجعة C-ESMP", body)

    def _submission_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        if r["mobilized_date"]:
            state = f"اتعبّى mobilized {esc(r['mobilized_date'])} after PM approval {esc(r['decision_date'])}"
        elif r["decision"] == "approved":
            state = f"معتمد approved by the PM {esc(r['decision_date'])}"
        elif r["decision"] == "rejected":
            state = f"مرفوض rejected by the PM {esc(r['decision_date'])} — shall not mobilize on it"
        elif as_of is not None:
            waiting = (as_of - date.fromisoformat(r["submitted_date"])).days
            state = (
                f"مستني اعتماد مدير المشروع awaiting PM approval — {waiting} day(s) waiting as of {as_of.isoformat()}"
            )
        else:
            state = "مستني اعتماد مدير المشروع awaiting PM approval (choose an as-of date to count the wait)"
        action = "cancel" if standing else "restore"
        label = "الغِ التقديم بسبب — Cancel submission" if standing else "استرجع التقديم بسبب — Restore submission"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
النوع Kind: {esc(_KIND_LABELS.get(r["kind"], r["kind"]))}
| اتقدم Submitted: {esc(r["submitted_date"])}<br>
الوصف Description: {esc(r["description"])}<br>
{state}</p>
<form method='post' action='/mobilization/{r["id"]}/decision'>
<select name='decision' required><option value=''>— اختر Choose —</option>
<option value='approved'>اعتماد — approved</option>
<option value='rejected'>رفض — rejected</option></select>
<input name='decision_date' placeholder='تاريخ القرار Decision YYYY-MM-DD' required>
<button class='secondary'>سجل قرار مدير المشروع — Record PM decision</button></form>
<form method='post' action='/mobilization/{r["id"]}/withdraw-decision'>
<input name='reason' placeholder='سبب سحب القرار — withdrawal reason' required>
<button class='secondary'>اسحب القرار — Withdraw decision</button></form>
<form method='post' action='/mobilization/{r["id"]}/mobilized'>
<input name='mobilized_date' placeholder='تاريخ التعبئة Mobilized YYYY-MM-DD' required>
<button class='secondary'>سجل التعبئة — Record mobilization</button></form>
<form method='post' action='/mobilization/{r["id"]}/withdraw-mobilized'>
<input name='reason' placeholder='سبب سحب التعبئة — withdrawal reason' required>
<button class='secondary'>اسحب التعبئة — Withdraw mobilization</button></form>
<form method='post' action='/mobilization/{r["id"]}/correct'>
<input name='description' value='{esc(r["description"])}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح الوصف — Correct description</button></form>
<form method='post' action='/mobilization/{r["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_mobilization_submission(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_mobilization_submission(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/mobilization")
        self.store.audit(contract_id, "mobilization_submission", fields["reference"])
        return redirect(f"/contracts/{contract_id}/mobilization")

    def mobilization_action(self, submission_id: int, form: Form, action: str) -> Response:
        row = self.store.get_mobilization_submission(submission_id)
        if not row:
            return error_page(["mobilization submission not found"], status=404)
        try:
            if action == "decision":
                fields = {k: _first(form, k) for k in ("decision", "decision_date")}
                self.store.record_mobilization_decision(submission_id, fields)
            elif action == "withdraw-decision":
                self.store.withdraw_mobilization_decision(submission_id, {"reason": _first(form, "reason")})
            elif action == "mobilized":
                self.store.record_mobilized(submission_id, {"mobilized_date": _first(form, "mobilized_date")})
            elif action == "withdraw-mobilized":
                self.store.withdraw_mobilized(submission_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_mobilization_submission(submission_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown mobilization action {action}"], status=404)
                self.store.set_mobilization_submission_status(submission_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/mobilization")
        self.store.audit(row["contract_id"], f"mobilization_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/mobilization")

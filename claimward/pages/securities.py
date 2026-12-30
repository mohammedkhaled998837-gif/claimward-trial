"""Performance security register page (SPD GCC 54.1)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from ..money import fmt
from ..store_securities import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_KIND_AR = {
    "performance": "ضمان حسن تنفيذ — Performance security",
    "es_performance": "ضمان أداء بيئي واجتماعي — ES performance security",
}
_FORM_AR = {
    "bank_guarantee": "خطاب ضمان بنكي — Bank guarantee",
    "performance_bond": "سند أداء — Performance bond",
    "other_named": "صورة أخرى مسماة — Other named form",
}
_FIELDS = ENTRY_FIELDS


class SecuritiesMixin(PageHost):
    def securities_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "securities")
        if error is not None:
            return error
        rows = self.store.list_securities(contract_id)
        cert_date = self.store.completion_certificate_date(contract_id)
        totals: dict[tuple[str, str], Decimal] = {}
        for s in rows:
            if s["status"] == "standing":
                key = (s["kind"], s["currency"])
                totals[key] = totals.get(key, Decimal("0")) + Decimal(s["amount"])
        if totals:
            total_lines = "<br>".join(
                f"إجمالي الواقف standing total {esc(_KIND_AR.get(kind, kind))} {esc(currency)}:"
                f" <strong>{fmt(total)}</strong>"
                for (kind, currency), total in sorted(totals.items())
            )
        else:
            total_lines = "إجمالي الواقف standing total: مفيش ضمان واقف — none standing"
        blocks = [self._security_block(contract_id, s, cert_date, as_of) for s in rows]
        kind_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _KIND_AR.items())
        form_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _FORM_AR.items())
        cert_note = (
            f"تاريخ شهادة الإتمام المسجل على المستخلص الختامي المعتمد: {esc(cert_date)}"
            if cert_date
            else "completion certificate date is not recorded on a certified final"
            " claim yet, so the GCC 54.1 required validity end is not computed"
            " and nothing is assumed — تاريخ شهادة الإتمام مش مسجل لسه"
        )
        body = f"""
<h1>ضمان حسن التنفيذ — Performance security</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>ضمان حسن التنفيذ (وضمان الأداء البيئي والاجتماعي لو الشروط الخاصة
طلبته) بيتقدم لصاحب العمل في موعد أقصاه التاريخ المحدد في خطاب
القبول، بالمبلغ المحدد في الشروط الخاصة، من بنك أو ضامن مقبول عند
صاحب العمل، وبعملات سعر العقد. خطاب الضمان البنكي يفضل ساري لحد
28 يوم من شهادة الإتمام، وسند الأداء لحد سنة منها (GCC 54.1).
المصدر: SPD Small Works Sep 2025 GCC 54.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
مفيش نوع أو صورة أو عملة افتراضية: اختر وسجّل كل حاجة زي ما صدرت.</p>
<p>{cert_note}</p>
<p>{total_lines}</p>
<form method='get' action='/contracts/{contract_id}/securities'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش ضمانات مسجلة — no securities recorded yet.</p>"}
<div class='card'><h2>ضمان جديد — New security</h2>
<form method='post' action='/contracts/{contract_id}/securities'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required><option value=''>— اختر — choose —</option>{kind_options}</select></div>
<div><label>الصورة Form *</label>
<select name='form_kind' required><option value=''>— اختر — choose —</option>{form_options}</select></div>
<div><label>الجهة المصدرة Issuer (bank or surety) *</label><input name='issuer' required></div>
<div><label>المبلغ Amount *</label><input name='amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>تاريخ الإصدار Issue date *</label>
<input name='issue_date' placeholder='YYYY-MM-DD' required></div>
<div><label>تاريخ الانتهاء Expiry date *</label>
<input name='expiry_date' placeholder='YYYY-MM-DD' required></div>
<div><label>تاريخ التقديم Date provided *</label>
<input name='provided_date' placeholder='YYYY-MM-DD' required></div>
<div><label>ميعاد خطاب القبول Letter of Acceptance deadline *</label>
<input name='loa_deadline_date' placeholder='YYYY-MM-DD' required></div>
</div><button>سجل الضمان — Record security</button></form></div>"""
        return page("ضمان حسن التنفيذ", body)

    def _security_block(self, contract_id: int, s: dict[str, Any], cert_date: str, as_of: date | None) -> str:
        standing = s["status"] == "standing"
        notes = []
        provided = date.fromisoformat(s["provided_date"])
        loa = date.fromisoformat(s["loa_deadline_date"])
        if provided > loa:
            notes.append(
                f"اتقدم متأخر {(provided - loa).days} يوم عن ميعاد خطاب القبول —"
                f" provided late by {(provided - loa).days} day(s) after the"
                f" Letter of Acceptance deadline {esc(s['loa_deadline_date'])}"
            )
        required_until = self.store.security_required_valid_until(contract_id, s["form_kind"])
        if required_until:
            expiry = date.fromisoformat(s["expiry_date"])
            required = date.fromisoformat(required_until)
            if expiry < required:
                notes.append(
                    f"بينتهي قبل السريان المطلوب — expiry {esc(s['expiry_date'])} is"
                    f" {(required - expiry).days} days short of the GCC 54.1 required"
                    f" validity until {esc(required_until)}"
                )
            else:
                notes.append(f"ساري لحد السريان المطلوب — covers the required validity until {esc(required_until)}")
        elif cert_date and s["form_kind"] == "other_named":
            notes.append(
                "صورة أخرى مسماة: مفيش مدة سريان محسوبة في GCC 54.1 ليها —"
                " other named form, no GCC 54.1 validity period computed"
            )
        if as_of is not None and standing and date.fromisoformat(s["expiry_date"]) < as_of:
            notes.append(f"منتهي بتاريخ {as_of.isoformat()} — expired as of {as_of.isoformat()}")
        action = "cancel" if standing else "restore"
        label = "الغِ الضمان بسبب — Cancel security" if standing else "استرجع الضمان بسبب — Restore security"
        return f"""
<div class='card'><h2>{esc(s["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
{esc(_KIND_AR.get(s["kind"], s["kind"]))} | {esc(_FORM_AR.get(s["form_kind"], s["form_kind"]))}<br>
الجهة Issuer: {esc(s["issuer"])} | المبلغ Amount:
<strong>{fmt(Decimal(s["amount"]))} {esc(s["currency"])}</strong><br>
إصدار Issue: {esc(s["issue_date"])} | انتهاء Expiry: {esc(s["expiry_date"])} |
تقديم Provided: {esc(s["provided_date"])} |
ميعاد خطاب القبول LoA deadline: {esc(s["loa_deadline_date"])}<br>
{"<br>".join(notes)}</p>
<form method='post' action='/securities/{s["id"]}/correct'>
<input name='issuer' value='{esc(s["issuer"])}' required>
<input name='amount' value='{esc(s["amount"])}' required>
<input name='expiry_date' value='{esc(s["expiry_date"])}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح — Correct</button></form>
<form method='post' action='/securities/{s["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(s["history"])}</small></p></div>"""

    def create_security(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_security(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/securities")
        self.store.audit(contract_id, "security", fields["reference"])
        return redirect(f"/contracts/{contract_id}/securities")

    def security_action(self, security_id: int, form: Form, action: str) -> Response:
        row = self.store.get_security(security_id)
        if not row:
            return error_page(["security not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("issuer", "amount", "expiry_date", "reason")}
                self.store.correct_security(security_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown security action {action}"], status=404)
                self.store.set_security_status(security_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/securities")
        self.store.audit(row["contract_id"], f"security_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/securities")

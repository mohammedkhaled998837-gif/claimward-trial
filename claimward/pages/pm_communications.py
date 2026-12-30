"""PM decisions, delegation & communications page (GCC 4.1, 5.1, 6.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_pm_communications import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ENTRY_FIELDS
_KIND_LABELS = {
    "pm_decision": "قرار مدير المشروع — PM decision (GCC 4.1)",
    "delegation": "تفويض — delegation (GCC 5.1)",
    "revocation": "إلغاء تفويض — revocation of delegation (GCC 5.1)",
    "notice": "إخطار — notice (GCC 6.1)",
}
_WRITTEN_LABELS = {
    "written": "مكتوب — in writing",
    "not_written": "مش مكتوب — not in writing",
}
_DECIDED_LABELS = {
    "project_manager": "مدير المشروع — Project Manager",
    "delegate": "المفوَّض — delegate",
}
_PCC_LABELS = {
    "pcc_allows_or_silent": "PCC ساكتة أو بتسمح — PCC allows or is silent",
    "pcc_prohibits": "PCC بتمنع التفويض — PCC prohibits delegation",
}
_ADJUDICATOR_LABELS = {
    "not_adjudicator": "مش المحكّم — not the Adjudicator",
    "is_adjudicator": "هو المحكّم — is the Adjudicator",
}


def _options(labels: dict[str, str]) -> str:
    return "".join(f"<option value='{value}'>{esc(label)}</option>" for value, label in labels.items())


class PmCommunicationsMixin(PageHost):
    def pm_communications_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "pm-communications")
        if error is not None:
            return error
        rows = self.store.list_pm_communications(contract_id)
        counts = self.store.pm_communication_counts(contract_id, as_of)
        awaiting = (
            f"awaiting delivery {counts['awaiting_delivery']}"
            f" (longest {counts['awaiting_days_max']} day(s) as of {as_of.isoformat()})"
            if as_of is not None
            else f"awaiting delivery {counts['awaiting_delivery']} (choose an as-of date to judge the wait)"
        )
        blocks = [self._entry_block(r, as_of) for r in rows]
        body = f"""
<h1>قرارات وتفويض ومراسلات مدير المشروع — PM decisions, delegation &amp; communications</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مدير المشروع بيقرر في الأمور التعاقدية بين صاحب العمل والمقاول
نيابة عن صاحب العمل، إلا لو منصوص على غير كده صراحة (GCC 4.1).
ويقدر يفوّض أي واجبات أو مسؤوليات لناس تانية — ما عدا المحكّم —
بعد إخطار المقاول، ويقدر يلغي أي تفويض بعد إخطار المقاول، ما لم
تنص الشروط الخاصة PCC على غير كده (GCC 5.1). والمراسلات المشار
ليها في الشروط ما بتكونش نافذة إلا لو مكتوبة، والإخطار ما بيكونش
نافذ إلا لما يتسلم (GCC 6.1).
المصدر: SPD Small Works Sep 2025 GCC 4.1, 5.1, 6.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
النوع والمكتوب ومين قرر وموقف PCC وكون المفوَّض هو المحكّم اختيارات
صريحة — مفيش اختيار متعلّم من الأول. قرار المفوَّض لازم يسمّي
تفويض كان نافذ يوم إرسال القرار ولسه ما اتلغاش بإلغاء متسلم.</p>
<p>السجل Register: standing {counts["standing"]} |
effective {counts["effective"]} | {awaiting} |
not written, not effective {counts["not_written_not_effective"]} |
delegations active {counts["delegations_active"]} |
delegations revoked {counts["delegations_revoked"]} |
decisions by delegate {counts["decisions_by_delegate"]}</p>
<form method='get' action='/contracts/{contract_id}/pm-communications'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش قيود مسجلة — no entries recorded yet.</p>"}
<div class='card'><h2>قيد جديد — New entry</h2>
<form method='post' action='/contracts/{contract_id}/pm-communications'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required><option value=''>— اختر Choose —</option>
{_options(_KIND_LABELS)}</select></div>
<div><label>مين Party *</label><input name='party_name' required></div>
<div><label>الموضوع Subject *</label><input name='subject' required></div>
<div><label>مكتوب؟ In writing? *</label>
<select name='written' required><option value=''>— اختر Choose —</option>
{_options(_WRITTEN_LABELS)}</select></div>
<div><label>تاريخ الإرسال Sent date *</label>
<input name='sent_date' placeholder='YYYY-MM-DD' required></div>
<div><label>مين قرر؟ Decided by (قرار بس — decisions only)</label>
<select name='decided_by'><option value=''>— اختر Choose —</option>
{_options(_DECIDED_LABELS)}</select></div>
<div><label>مرجع التفويض Delegation reference (قرار مفوَّض بس)</label>
<input name='delegation_reference'></div>
<div><label>بيلغي تفويض Revokes delegation (إلغاء بس)</label>
<input name='revokes_reference'></div>
<div><label>موقف PCC (تفويض بس — delegations only)</label>
<select name='pcc_position'><option value=''>— اختر Choose —</option>
{_options(_PCC_LABELS)}</select></div>
<div><label>المفوَّض هو المحكّم؟ Delegate is the Adjudicator? (تفويض بس)</label>
<select name='delegate_is_adjudicator'><option value=''>— اختر Choose —</option>
{_options(_ADJUDICATOR_LABELS)}</select></div>
</div><button>سجل القيد — Record entry</button></form></div>"""
        return page("قرارات وتفويض ومراسلات مدير المشروع", body)

    def _entry_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        if r["written"] != "written":
            state = "مش مكتوب — not written — not effective (GCC 6.1)"
        elif r["delivered_date"]:
            state = f"اتسلم delivered {esc(r['delivered_date'])} — effective {esc(r['delivered_date'])}"
        elif as_of is not None:
            waiting = (as_of - date.fromisoformat(r["sent_date"])).days
            state = f"مستني التسليم awaiting delivery — {waiting} day(s) as of {as_of.isoformat()}"
        else:
            state = "مستني التسليم awaiting delivery (choose an as-of date to judge the wait)"
        extra = ""
        if r["kind"] == "pm_decision":
            extra = f"<br>مين قرر Decided by: {esc(_DECIDED_LABELS.get(r['decided_by'], r['decided_by']))}"
            if r["delegation_reference"]:
                extra += f" | التفويض Delegation: {esc(r['delegation_reference'])}"
        elif r["kind"] == "delegation":
            extra = (
                f"<br>PCC: {esc(_PCC_LABELS.get(r['pcc_position'], r['pcc_position']))}"
                f" | {esc(_ADJUDICATOR_LABELS.get(r['delegate_is_adjudicator'], r['delegate_is_adjudicator']))}"
            )
        elif r["kind"] == "revocation":
            extra = f"<br>بيلغي Revokes: {esc(r['revokes_reference'])}"
        action = "cancel" if standing else "restore"
        label = "الغِ القيد بسبب — Cancel entry" if standing else "استرجع القيد بسبب — Restore entry"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
النوع Kind: {esc(_KIND_LABELS.get(r["kind"], r["kind"]))}
| مين Party: {esc(r["party_name"])}<br>
الموضوع Subject: {esc(r["subject"])}<br>
{esc(_WRITTEN_LABELS.get(r["written"], r["written"]))}
| الإرسال Sent: {esc(r["sent_date"])}{extra}<br>
{state}</p>
<form method='post' action='/pm-communications/{r["id"]}/deliver'>
<input name='delivered_date' placeholder='تاريخ التسليم Delivered YYYY-MM-DD' required>
<button class='secondary'>سجل التسليم — Record delivery</button></form>
<form method='post' action='/pm-communications/{r["id"]}/withdraw-delivery'>
<input name='reason' placeholder='سبب سحب التسليم — withdrawal reason' required>
<button class='secondary'>اسحب التسليم — Withdraw delivery</button></form>
<form method='post' action='/pm-communications/{r["id"]}/correct'>
<input name='party_name' value='{esc(r["party_name"])}' required>
<input name='subject' value='{esc(r["subject"])}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح — Correct</button></form>
<form method='post' action='/pm-communications/{r["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_pm_communication(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_pm_communication(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/pm-communications")
        self.store.audit(contract_id, "pm_communication", fields["reference"])
        return redirect(f"/contracts/{contract_id}/pm-communications")

    def pm_communication_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_pm_communication(entry_id)
        if not row:
            return error_page(["entry not found"], status=404)
        try:
            if action == "deliver":
                self.store.deliver_pm_communication(entry_id, {"delivered_date": _first(form, "delivered_date")})
            elif action == "withdraw-delivery":
                self.store.withdraw_pm_communication_delivery(entry_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("party_name", "subject", "reason")}
                self.store.correct_pm_communication(entry_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown entry action {action}"], status=404)
                self.store.set_pm_communication_status(entry_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/pm-communications")
        self.store.audit(row["contract_id"], f"pm_communication_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/pm-communications")

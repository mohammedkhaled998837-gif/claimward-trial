"""Beneficial ownership disclosure page (SPD Section X)."""

from __future__ import annotations

from typing import Any

from ..store_beneficial_ownership import _COLUMNS, beneficial_ownership_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = _COLUMNS
_FIELDS = ("reference", *_METRIC_FIELDS)


def _yes_no(name: str, label: str) -> str:
    return f"""
<div><label>{label}</label>
<select name='{name}'>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه — yes</option>
<option value='no'>لأ — no</option>
</select></div>"""


def _metric_inputs() -> str:
    return f"""
<div><label>مقدم العطاء / عضو التحالف Bidder / JV member *</label>
<input name='bidder' required></div>
<div><label>تاريخ التقديم Submitted on *</label>
<input name='submitted_on' required></div>
<div><label>الاختيار Option *</label>
<select name='option' required>
<option value=''>اختر — choose</option>
<option value='owners_provided'>(i) بيانات مالك مستفيد — owners provided</option>
<option value='no_beneficial_owner'>(ii) مفيش مالك مستفيد — no beneficial owner</option>
<option value='unable_to_identify'>(iii) مش قادرين نحدد — unable to identify</option>
</select></div>
<div><label>هوية المالك المستفيد Owner identity (الاسم كامل، الجنسية، بلد الإقامة)</label>
<input name='owner_identity'></div>
{_yes_no("shares_25", "25%+ من الأسهم Shares 25%+")}
{_yes_no("voting_25", "25%+ من حقوق التصويت Voting rights 25%+")}
{_yes_no("board_appoint", "حق تعيين أغلبية المجلس Board majority appointment")}
<div><label>أساس إعلان عدم الوجود Declaration basis</label>
<input name='declaration_basis'></div>
<div><label>شرح عدم القدرة على التحديد Unable explanation</label>
<input name='unable_explanation'></div>
<div><label>اسم الموقّع المخوّل Signer name *</label>
<input name='signer_name' required></div>
<div><label>لقب الموقّع Signer title *</label>
<input name='signer_title' required></div>
<div><label>تاريخ التوقيع Date signed *</label>
<input name='date_signed' required></div>"""


class BeneficialOwnershipMixin(PageHost):
    def beneficial_ownership_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_beneficial_ownership(contract_id)
        totals = self.store.beneficial_ownership_totals(contract_id)
        blocks = [self._beneficial_ownership_block(row) for row in rows]
        body = f"""
<h1>إفصاح الملكية المستفيدة — Beneficial ownership disclosure</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>نموذج إفصاح الملكية المستفيدة بيملاه مقدم العطاء
الناجح، ونموذج منفصل لكل عضو تحالف، والمعلومات حديثة
بتاريخ التقديم. المالك المستفيد شخص طبيعي بيملك أو
بيتحكم في مقدم العطاء بتحقيق شرط أو أكتر: حيازة 25%
أو أكتر من الأسهم مباشرة أو غير مباشرة، أو 25% أو
أكتر من حقوق التصويت، أو حق تعيين أغلبية مجلس
الإدارة أو ما يعادله (Section X). كل سجل نموذج واحد:
المرجع ومقدم العطاء وتاريخ التقديم والموقّع ولقبه
وتاريخ التوقيع بيتكتبوا زي ما هما. الاختيار صريح من
غير افتراضي: (i) بيانات مالك بهويته وإجابة أيوه/لأ
لكل شرط وبشرط واحد على الأقل أيوه، أو (ii) إعلان مفيش
مالك مستفيد بأساسه ومن غير خانات مالك، أو (iii) إعلان
عدم القدرة على التحديد بشرحه ومن غير خانات مالك،
والخانات المتقاطعة بتترفض.
المصدر: World Bank SPD Small Works Section X Beneficial
Ownership Disclosure Form
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The form is completed by the successful Bidder, a
separate form for each JV member, current as of
submission; a Beneficial Owner meets the 25% shares,
25% voting rights, or board-majority appointment
condition, Section X.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>بيانات مالك Owners provided</th>
<th>مفيش مالك No beneficial owner</th>
<th>مش قادرين نحدد Unable to identify</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["owners_provided"]}</td>
<td class='num'>{totals["no_beneficial_owner"]}</td>
<td class='num'>{totals["unable_to_identify"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش نماذج إفصاح — no disclosure forms yet.</p>"}
<div class='card'><h2>نموذج جديد — New form</h2>
<form method='post' action='/contracts/{contract_id}/beneficial-ownership'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record disclosure</button></form></div>"""
        return page("إفصاح الملكية المستفيدة", body)

    def _beneficial_ownership_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["submitted_on"])}</h2>
<p>مقدم العطاء Bidder: {esc(row["bidder"])}،
الاختيار Option: {esc(row["option"])}،
الموقّع Signer: {esc(row["signer_name"])} ({esc(row["signer_title"])})،
تاريخ التوقيع Date signed: {esc(row["date_signed"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(beneficial_ownership_standing(row))}</strong></p>
<form method='post' action='/beneficial-ownership/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct record</button></form>
<form method='post' action='/beneficial-ownership/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_beneficial_ownership(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_beneficial_ownership(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/beneficial-ownership")
        self.store.audit(contract_id, "beneficial_ownership", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/beneficial-ownership")

    def beneficial_ownership_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_beneficial_ownership(entry_id)
        if not row:
            return error_page(["beneficial ownership entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_beneficial_ownership(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_beneficial_ownership_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown beneficial ownership action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/beneficial-ownership")
        self.store.audit(row["contract_id"], f"beneficial_ownership_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/beneficial-ownership")

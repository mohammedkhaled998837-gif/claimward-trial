"""Retention guarantee substitution register page (SPD GCC 50.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_retention_substitutions import ENTRY_FIELDS, retention_substitutions_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[4:]


def _state_inputs() -> str:
    return """
<div><label>حالة الاستبدال Substitution state *</label>
<select name='substitution_state' required>
<option value=''>اختر — choose</option>
<option value='substituted'>اتستبدل بضمان — substituted</option>
<option value='not_yet'>لسه — not yet</option>
</select></div>
<div><label>مرجع الضمان Guarantee reference</label>
<input name='guarantee_reference'></div>
<div><label>البنك Bank</label><input name='bank'></div>
<div><label>مبلغ الضمان Guarantee amount</label>
<input name='guarantee_amount'></div>
<div><label>تاريخ الضمان Guarantee date</label>
<input name='guarantee_date' type='date'></div>"""


class RetentionSubstitutionsMixin(PageHost):
    def retention_substitutions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_retention_substitutions(contract_id)
        totals = self.store.retention_substitutions_totals(contract_id)
        blocks = [self._retention_substitutions_block(row) for row in rows]

        def money(by_currency: dict[str, Decimal]) -> str:
            return "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}" for currency, amount in sorted(by_currency.items())
            )

        body = f"""
<h1>استبدال المحتجز بضمان — Retention guarantee substitution</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يقدر يستبدل مبلغ الاحتجاز بضمان بنكي عند الطلب
(on demand). كل سجل مبلغ احتجاز واحد: المبلغ Decimal بعملة
مسماة ومفيش مبلغ أو عملة بيتخترعوا. حالة الاستبدال صريحة
من غير افتراضي: اتستبدل بمرجع الضمان والبنك زي ما اتكتبوا
ومبلغ الضمان وتاريخه اللي مش قبل تاريخ السجل، ولو الضمان
أقل من المحتجز الباقي غير المغطى بيتمسّى ولو أكبر الزيادة
بتتمسّى، والبند ما قالش مبلغ مساوي فمفيش رفض؛ أو لسه من
غير خانات ضمان وبيتمسّى المحتجز لسه محتجَز ويقدر يستبدل
ضد البند ومفيش فترة بتتخترع. الإجماليات لكل عملة لوحدها
ومابتتخلطش.
المصدر: World Bank SPD Small Works GCC 50.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor may substitute retention money with an
"on demand" Bank guarantee, GCC 50.2.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>اتستبدل Substituted</th>
<th>لسه Not yet</th>
<th>المحتجز لكل عملة Retention by currency</th>
<th>الضمان لكل عملة Guarantee by currency</th>
<th>لسه محتجَز لكل عملة Still held by currency</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["substituted"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td>{money(totals["retention_by_currency"]) or "—"}</td>
<td>{money(totals["guarantee_by_currency"]) or "—"}</td>
<td>{money(totals["not_yet_by_currency"]) or "—"}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات — no retention substitutions yet.</p>"}
<div class='card'><h2>سجل جديد — New entry</h2>
<form method='post' action='/contracts/{contract_id}/retention-substitutions'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مبلغ الاحتجاز Retention amount *</label>
<input name='retention_amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>تاريخ السجل Record date *</label>
<input name='record_date' type='date' required></div>
{_state_inputs()}
</div>
<button>سجل — Record entry</button></form></div>"""
        return page("استبدال المحتجز بضمان", body)

    def _retention_substitutions_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        retention = f"{row['currency']} {format(Decimal(row['retention_amount']), 'f')}"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>المحتجز Retention: {esc(retention)}<br>
اتسجل Recorded: {esc(row["record_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(retention_substitutions_standing(row))}</strong></p>
<form method='post' action='/retention-substitutions/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح حالة الاستبدال — Correct substitution state</button></form>
<form method='post' action='/retention-substitutions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_retention_substitutions(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_retention_substitutions(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/retention-substitutions")
        self.store.audit(contract_id, "retention_substitutions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/retention-substitutions")

    def retention_substitutions_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_retention_substitutions(entry_id)
        if not row:
            return error_page(["retention substitution entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_retention_substitutions(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_retention_substitutions_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown retention substitution action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/retention-substitutions")
        self.store.audit(row["contract_id"], f"retention_substitutions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/retention-substitutions")

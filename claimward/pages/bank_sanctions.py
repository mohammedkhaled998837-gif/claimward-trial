"""Bank sanctions/ineligibility page (Appendix A 2.2(d))."""

from __future__ import annotations

from typing import Any

from ..store_bank_sanctions import ENTRY_FIELDS, bank_sanction_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import practice_select

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _sanction_inputs() -> str:
    return (
        """
<div><label>اسم الطرف Party name *</label>
<input name='party_name' required></div>
<div><label>نوع الطرف Party kind *</label>
<select name='party_kind' required>
<option value=''>اختر — choose</option>
<option value='firm'>شركة — firm</option>
<option value='individual'>فرد — individual</option>
</select></div>
"""
        + practice_select()
        + "\n"
        + """<div><label>المدة Period *</label>
<select name='period_kind' required>
<option value=''>اختر — choose</option>
<option value='indefinite'>لأجل غير مسمى — indefinite</option>
<option value='stated'>مدة مذكورة — stated period</option>
</select></div>
<div><label>المدة المذكورة زي ما اتكتبت Stated period as typed</label>
<input name='stated_period'></div>
<div><label>نطاق عدم الأهلية Ineligibility scope *</label>
<select name='scope' required>
<option value=''>اختر — choose</option>
<option value='award_benefit'>إرساء/استفادة من عقد ممول من البنك —
award/benefit from a Bank-financed contract</option>
<option value='nominated_role'>مقاول باطن/استشاري/مصنّع/مورّد/مقدم خدمة مرشح —
nominated sub-contractor/consultant/manufacturer/supplier/service provider</option>
<option value='loan_proceeds_participation'>حصيلة قرض/مشاركة في مشروع ممول —
loan proceeds / project participation</option>
</select></div>"""
    )


class BankSanctionsMixin(PageHost):
    def bank_sanctions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_bank_sanctions(contract_id)
        totals = self.store.bank_sanctions_totals(contract_id)
        blocks = [self._bank_sanction_block(row) for row in rows]
        body = f"""
<h1>عقوبات البنك وعدم الأهلية — Bank sanctions and ineligibility</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>البنك يقدر يعاقب شركة أو فرد، لأجل غير مسمى أو لمدة
مذكورة، بما فيها إعلان عدم الأهلية علنًا: (i) للإرساء أو
الاستفادة من عقد ممول من البنك، (ii) كمقاول باطن أو
استشاري أو مصنّع أو مورّد أو مقدم خدمة مرشح لشركة مؤهلة،
(iii) لتلقي حصيلة قرض أو المشاركة في إعداد أو تنفيذ مشروع
ممول من البنك (Appendix A 2.2(d)). الممارسات معرفة في
Appendix A 2.2(a): فساد واحتيال وتواطؤ وإكراه وعرقلة.
كل سجل إعلان عقوبة واحد: المرجع وتاريخ الإعلان واسم الطرف
زي ما اتكتبوا. نوع الطرف والممارسة والمدة والنطاق صريحين
من غير افتراضي؛ المدة المذكورة بمدتها زي ما اتكتبت
وبيتمسّى كده ضد البند، ولأجل غير مسمى من غير نص مدة.
المصدر: World Bank SPD Small Works Appendix A 2.2(d)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Bank may sanction a firm or individual, indefinitely
or for a stated period, including publicly declaring
ineligible (i) to be awarded or otherwise benefit from a
Bank-financed contract, (ii) to be a nominated
sub-contractor, consultant, manufacturer or supplier, or
service provider of an otherwise eligible firm, and (iii)
to receive loan proceeds or otherwise participate in a
Bank-financed project, Appendix A 2.2(d).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>لأجل غير مسمى Indefinite</th>
<th>مدة مذكورة Stated period</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["indefinite"]}</td>
<td class='num'>{totals["stated"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات عقوبات — no bank sanction records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/bank-sanctions'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ الإعلان Declared on *</label>
<input name='declared_on' required></div>
{_sanction_inputs()}
</div>
<button>سجل — Record bank sanction</button></form></div>"""
        return page("عقوبات البنك وعدم الأهلية", body)

    def _bank_sanction_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>تاريخ الإعلان Declared on: {esc(row["declared_on"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(bank_sanction_standing(row))}</strong></p>
<form method='post' action='/bank-sanctions/{row["id"]}/correct'>
<div class='grid'>
{_sanction_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح العقوبة — Correct bank sanction</button></form>
<form method='post' action='/bank-sanctions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_bank_sanction(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_bank_sanction(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bank-sanctions")
        self.store.audit(contract_id, "bank_sanctions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/bank-sanctions")

    def bank_sanctions_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_bank_sanction(entry_id)
        if not row:
            return error_page(["bank sanction entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_bank_sanction(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_bank_sanction_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown bank sanction action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/bank-sanctions")
        self.store.audit(row["contract_id"], f"bank_sanctions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/bank-sanctions")

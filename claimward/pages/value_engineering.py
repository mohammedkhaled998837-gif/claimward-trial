"""Value engineering proposals page (SPD GCC 42.7)."""

from __future__ import annotations

from typing import Any

from ..store_value_engineering import BENEFITS, DECISIONS, ENTRY_FIELDS, payable_amount, proposal_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


class ValueEngineeringMixin(PageHost):
    def value_engineering_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_value_engineering(contract_id)
        totals = self.store.value_engineering_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{amounts['reduction']}</td>"
            f"<td class='num'>{amounts['increase']}</td>"
            f"<td class='num'>{amounts['lifecycle_reduction']}</td>"
            f"<td class='num'>{amounts['payable']}</td></tr>"
            for currency, amounts in sorted(totals["by_currency"].items())
        )
        blocks = [self._value_engineering_block(row) for row in rows]
        body = f"""
<h1>هندسة القيمة — Value engineering</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يقدر يجهّز على حسابه مقترح هندسة قيمة في أي وقت،
ولازم يشمل على الأقل: التغيير المقترح والفرق عن متطلبات العقد،
وتحليل تكلفة ومنفعة كامل شامل تقدير تكاليف دورة الحياة، وأثره
على الأداء أو الوظيفة، والشغل المقترح وبرنامج تنفيذه ومعلومات
بيئية واجتماعية كافية. وصاحب العمل يقدر يقبله لو بيسرّع الإتمام
أو بيقلل سعر العقد أو تكاليف دورة الحياة أو بيحسّن الجودة أو
الكفاءة أو السلامة أو الاستدامة أو بيحقق منافع تانية من غير
مساس بالوظيفة. ولو اتوافق عليه وقلّل سعر العقد، اللي بيتدفع
للمقاول هو نسبة PCC من التخفيض؛ ولو زوّد سعر العقد وقلّل
تكاليف دورة الحياة، بيتدفع له الزيادة كاملة (GCC 42.7).
المنفعة والقرار ونتيجة السعر بيتختاروا صراحة من غير افتراضي،
ونسبة PCC بتتكتب من PCC ومفيش نسبة بتتخترع. المصدر:
World Bank SPD Small Works GCC 42.7
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor may prepare, at its own cost, a value engineering
proposal at any time, including at a minimum the proposed change
and difference, a full cost/benefit analysis including life cycle
cost, any effect on performance or functionality, and the proposed
work, its program and sufficient ES information. The Employer may
accept it for the GCC 42.7 benefits; an approved reduction pays
the PCC percentage of the reduction, and an approved increase
with reduced life cycle costs pays the full increase.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<p>واقفة Standing: <strong>{totals["standing"]}</strong> |
مقبولة Accepted: <strong>{totals["per_decision"]["accepted"]}</strong> |
مستنية قرار Pending: <strong>{totals["per_decision"]["pending"]}</strong> |
مرفوضة Rejected: <strong>{totals["per_decision"]["rejected"]}</strong></p>
<table><tr><th>العملة Currency</th>
<th>تخفيض السعر Price reduction</th>
<th>زيادة السعر Price increase</th>
<th>تخفيض دورة الحياة Life cycle reduction</th>
<th>المستحق للمقاول Payable to Contractor (GCC 42.7)</th></tr>
{currency_rows}</table>
<p>العملات مابتتخلطش — currencies are never mixed.</p></div>
{"".join(blocks) or "<p>لسه مفيش مقترحات هندسة قيمة — no value engineering proposals recorded yet.</p>"}
<div class='card'><h2>مقترح جديد — New proposal</h2>
<form method='post' action='/contracts/{contract_id}/value-engineering'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ المقترح Proposal date *</label>
<input name='proposal_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>المنفعة Benefit *</label>
<select name='benefit' required>
<option value=''>اختر — choose</option>
<option value='accelerates_completion'>يسرّع الإتمام — Accelerates completion (42.7)</option>
<option value='reduces_price_or_lifecycle'>يقلل السعر أو دورة الحياة — Reduces price or life cycle costs (42.7)</option>
<option value='improves_quality_safety'>يحسّن الجودة/الكفاءة/السلامة/الاستدامة — Improves quality, efficiency, safety or sustainability (42.7)</option>
<option value='other'>منفعة أخرى — Other benefit (42.7)</option>
</select></div>
<div><label>اسم المنفعة الأخرى Other benefit name</label>
<input name='benefit_other_name'></div>
<div><label>قرار صاحب العمل Employer decision *</label>
<select name='decision' required>
<option value=''>اختر — choose</option>
<option value='pending'>مستني قرار — Pending</option>
<option value='accepted'>مقبول — Accepted</option>
<option value='rejected'>مرفوض — Rejected</option>
</select></div>
<div><label>مرجع القرار Decision reference</label>
<input name='decision_reference'></div>
<div><label>تاريخ القرار Decision date</label>
<input name='decision_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>نتيجة سعر العقد Contract Price outcome</label>
<select name='price_outcome'>
<option value=''>اختر — choose</option>
<option value='reduction'>تخفيض — Reduction (42.7)</option>
<option value='increase'>زيادة مع تخفيض دورة حياة — Increase, life cycle reduced (42.7)</option>
<option value='no_change'>مفيش تغيير — No change</option>
</select></div>
<div><label>العملة Currency</label><input name='currency'></div>
<div><label>مبلغ التخفيض/الزيادة Reduction/increase amount</label>
<input name='price_amount'></div>
<div><label>نسبة PCC من التخفيض PCC percentage of reduction</label>
<input name='pcc_percentage'></div>
<div><label>تخفيض تكاليف دورة الحياة Life cycle cost reduction</label>
<input name='lifecycle_reduction'></div>
</div>
<label>التغيير المقترح Proposed change (42.7 a) *</label>
<textarea name='proposed_change' rows='2' required></textarea>
<label>الفرق عن متطلبات العقد Difference to contract requirements (42.7 a) *</label>
<textarea name='difference' rows='2' required></textarea>
<label>تحليل التكلفة والمنفعة Full cost/benefit analysis (42.7 b) *</label>
<textarea name='cost_benefit' rows='2' required></textarea>
<label>تقدير تكاليف دورة الحياة Life cycle cost estimate (42.7 b) *</label>
<textarea name='lifecycle_estimate' rows='2' required></textarea>
<label>الأثر على الأداء/الوظيفة Effect on performance/functionality (42.7 c) *</label>
<textarea name='performance_effect' rows='2' required></textarea>
<label>الشغل المقترح Proposed work (42.7 d) *</label>
<textarea name='proposed_work' rows='2' required></textarea>
<label>برنامج التنفيذ Program for execution (42.7 d) *</label>
<textarea name='execution_program' rows='2' required></textarea>
<label>المعلومات البيئية والاجتماعية ES information (42.7 d) *</label>
<textarea name='es_information' rows='2' required></textarea>
<button>سجل — Record</button></form></div>"""
        return page("هندسة القيمة", body)

    def _value_engineering_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ القيد بسبب — Cancel entry" if action_name == "cancel" else "استرجع القيد بسبب — Restore entry"
        )
        correct_form = ""
        if row["price_outcome"] == "reduction":
            correct_form = f"""
<form method='post' action='/value-engineering/{row["id"]}/correct'>
<div class='grid'>
<div><label>نسبة PCC PCC percentage *</label>
<input name='pcc_percentage' value='{esc(row["pcc_percentage"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح نسبة PCC — Correct PCC percentage</button></form>"""
        return f"""
<div class='card'><h2>مقترح Proposal {esc(row["reference"])}</h2>
<p>المنفعة Benefit: <strong>{esc(BENEFITS[row["benefit"]])}</strong>
{esc(row["benefit_other_name"])}<br>
المقترح Proposal: {esc(row["proposal_date"])} |
القرار Decision: <strong>{esc(DECISIONS[row["decision"]])}</strong>
{esc(row["decision_reference"])} {esc(row["decision_date"] or "")} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
المستحق للمقاول Payable: <strong>{payable_amount(row)}
{esc(row["currency"])}</strong><br>
{esc(proposal_standing(row))}<br>
التغيير Change: {esc(row["proposed_change"])}<br>
الفرق Difference: {esc(row["difference"])}<br>
التكلفة والمنفعة Cost/benefit: {esc(row["cost_benefit"])}<br>
دورة الحياة Life cycle: {esc(row["lifecycle_estimate"])}<br>
الأداء Performance: {esc(row["performance_effect"])}<br>
الشغل Work: {esc(row["proposed_work"])}<br>
البرنامج Program: {esc(row["execution_program"])}<br>
بيئي واجتماعي ES: {esc(row["es_information"])}</p>
{correct_form}
<form method='post' action='/value-engineering/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_value_engineering(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_value_engineering(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/value-engineering")
        self.store.audit(contract_id, "value_engineering", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/value-engineering")

    def value_engineering_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_value_engineering(entry_id)
        if not row:
            return error_page(["value engineering entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("pcc_percentage", "reason")}
                self.store.correct_value_engineering(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_value_engineering_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown value engineering action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/value-engineering")
        self.store.audit(row["contract_id"], f"value_engineering_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/value-engineering")

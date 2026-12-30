"""Non-discrimination and equal opportunity page (SPD GCC 9.4.18)."""

from __future__ import annotations

from typing import Any

from ..store_non_discrimination import (
    ASPECTS,
    BASES,
    ENTRY_FIELDS,
    OUTCOMES,
    SPECIAL_GROUPS,
    non_discrimination_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class NonDiscriminationMixin(PageHost):
    def non_discrimination_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_non_discrimination(contract_id)
        totals = self.store.non_discrimination_totals(contract_id)
        blocks = [self._nd_block(row) for row in rows]
        body = f"""
<h1>عدم التمييز وتكافؤ الفرص — Non-discrimination and equal opportunity</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول ماياخدش قرارات تخص تشغيل أفراده أو معاملتهم على أساس
صفات شخصية لا علاقة لها بمتطلبات الشغل الأصيلة، والتشغيل على
أساس تكافؤ الفرص والمعاملة العادلة من غير تمييز في التوظيف
والتعيين أو الأجر والمزايا أو ظروف وشروط الشغل أو الوصول
للتدريب أو إسناد الشغل أو الترقية أو إنهاء الخدمة أو التقاعد
أو الإجراءات التأديبية. الإجراءات الخاصة للحماية أو المساعدة
لعلاج تمييز فات أو للاختيار لشغل معين على أساس متطلباته
الأصيلة مش تمييز، والحماية والمساعدة بتتقدم حسب الحاجة شاملة
النساء وذوي الإعاقة والعمال المهاجرين والأطفال في سن الشغل.
الجانب والأساس والنتيجة بيتختاروا صراحة من غير افتراضي، وقرار
مبني على صفة لا علاقة لها بالشغل ومضى بيترفض مسمّيًا GCC
9.4.18، والتمييز اللي لسه ما اتصلّحش بيتمسّى.
المصدر: World Bank SPD Small Works GCC 9.4.18
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall not make decisions relating to the
employment or treatment of Contractor's Personnel on the basis
of personal characteristics unrelated to inherent job
requirements; equal opportunity and fair treatment, no
discrimination in the aspects listed in GCC 9.4.18; special
measures of protection or assistance shall not be deemed
discrimination.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مضت Proceeded</th>
<th>ما مضتش Not proceeded</th><th>تمييز Discrimination found</th>
<th>اتصلّح Remedied</th><th>لسه Not yet remedied</th>
<th>إجراءات خاصة Special measures</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["proceeded"]}</td>
<td class='num'>{totals["not_proceeded"]}</td>
<td class='num'>{totals["discrimination_found"]}</td>
<td class='num'>{totals["remedied"]}</td>
<td class='num'>{totals["not_yet_remedied"]}</td>
<td class='num'>{totals["special_measures"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش فحوص قرارات — no decision checks yet.</p>"}
<div class='card'><h2>فحص قرار جديد — New decision check</h2>
<form method='post' action='/contracts/{contract_id}/non-discrimination'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الأفراد Personnel *</label><input name='personnel' required></div>
<div><label>الجانب Aspect *</label>
<select name='aspect' required>
<option value=''>اختر — choose</option>{_options(ASPECTS)}
</select></div>
<div><label>القرار Decision *</label><input name='decision' required></div>
<div><label>تاريخ القرار Decision date *</label>
<input name='decision_date' type='date' required></div>
<div><label>الأساس Basis *</label>
<select name='basis' required>
<option value=''>اختر — choose</option>{_options(BASES)}
</select></div>
<div><label>تفصيل الأساس: المتطلب أو الصفة أو الإجراء Basis detail *</label>
<input name='basis_detail' required></div>
<div><label>مجموعة الإجراء الخاص Special group</label>
<select name='special_group'>
<option value=''>اختر — choose</option>{_options(SPECIAL_GROUPS)}
</select></div>
<div><label>اسم المجموعة التانية Other group named</label>
<input name='special_group_detail'></div>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>{_options(OUTCOMES)}
</select></div>
<div><label>تاريخ الإصلاح Remedy date</label>
<input name='remedy_date' type='date'></div>
<div><label>إجراء الإصلاح Remedy action</label>
<input name='remedy_action'></div>
</div>
<button>سجل — Record check</button></form></div>"""
        return page("عدم التمييز وتكافؤ الفرص", body)

    def _nd_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["personnel"])}</h2>
<p>{esc(ASPECTS.get(row["aspect"], row["aspect"]))} |
{esc(BASES.get(row["basis"], row["basis"]))}<br>
القرار Decision: {esc(row["decision"])} ({esc(row["decision_date"])})<br>
تفصيل الأساس Basis detail: {esc(row["basis_detail"])}
{esc(SPECIAL_GROUPS.get(row["special_group"], row["special_group"]))}
{esc(row["special_group_detail"])}<br>
النتيجة Outcome: {esc(OUTCOMES.get(row["outcome"], row["outcome"]))}
{esc(row["remedy_date"])} {esc(row["remedy_action"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(non_discrimination_standing(row))}</strong></p>
<form method='post' action='/non-discrimination/{row["id"]}/correct'>
<div class='grid'>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>{_options(OUTCOMES)}
</select></div>
<div><label>تاريخ الإصلاح Remedy date</label>
<input name='remedy_date' type='date'></div>
<div><label>إجراء الإصلاح Remedy action</label>
<input name='remedy_action'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح النتيجة — Correct outcome</button></form>
<form method='post' action='/non-discrimination/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_non_discrimination(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_non_discrimination(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/non-discrimination")
        self.store.audit(contract_id, "non_discrimination", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/non-discrimination")

    def non_discrimination_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_non_discrimination(entry_id)
        if not row:
            return error_page(["non-discrimination entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("outcome", "remedy_date", "remedy_action", "reason")}
                self.store.correct_non_discrimination(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_non_discrimination_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown non-discrimination action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/non-discrimination")
        self.store.audit(row["contract_id"], f"non_discrimination_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/non-discrimination")

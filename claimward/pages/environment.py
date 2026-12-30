"""Environment protection register page (SPD GCC 18.3)."""

from __future__ import annotations

from typing import Any

from ..store_environment import ENTRY_FIELDS, KINDS, LIMIT_BASES, LOCATIONS, environment_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class EnvironmentMixin(PageHost):
    def environment_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "environment", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_environment(contract_id)
        totals = self.store.environment_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان العلاج المتفق عليه والمتأخر "
                "يتحكم عليه؛ من غيره مفيش حكم بالتأخير. "
                "(Choose an as_of date to judge overdue agreed remedies; "
                "without one no overdue judgement is made.)</p>"
            )
            overdue = "—"
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
            overdue = str(totals["overdue"])
        blocks = [self._environment_block(row) for row in rows]
        body = f"""
<h1>حماية البيئة — Environment protection</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بياخد كل الإجراءات اللازمة لحماية البيئة في الموقع
وبرّه، ويحدّ من الضرر والإزعاج للناس والممتلكات من التلوث
والضوضاء ونتائج شغله؛ والانبعاثات والتصريف السطحي والصرف
السائل وأي ملوثات تانية ماينفعش تتجاوز قيم المواصفات ولا
قيم القوانين المطبقة. ولو حصل ضرر للبيئة أو الممتلكات أو
إزعاج للناس في الموقع أو برّه، المقاول بيتفق مع مدير
المشروع على الإجراءات المناسبة والمدة لعلاج البيئة المتضررة
لرجوعها لحالتها الأولى على قد ما ينفع، وينفّذ العلاج على
حسابه لرضا مدير المشروع (GCC 18.3). سجّل كل واقعة بنوعها
ومكانها مختارين صراحة من غير افتراضي؛ والقياس بيتسجل كامل
(المقاس والحد والوحدة وأساس الحد) أو فاضي كله بمعنى مش
متقاس، ومفيش حد بيتخترع.
المصدر: World Bank SPD Small Works GCC 18.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Protect the environment on and off Site; pollutants shall
exceed neither Specification nor applicable-law values;
damage/nuisance remedies are agreed with the PM and
implemented at the Contractor's cost to PM satisfaction.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/environment'>
<label>تاريخ العرض As of</label>
<input name='as_of' placeholder='YYYY-MM-DD أو DD/MM/YYYY'>
<button class='secondary'>اعرض عند التاريخ — Judge at date</button></form>
<table><tr><th>واقفة Standing</th><th>في الموقع On Site</th>
<th>بره الموقع Off Site</th><th>تجاوزات Exceedances</th>
<th>داخل الحد Within limit</th><th>مش متقاسة Not measured</th>
<th>مستنية اتفاق Awaiting agreement</th>
<th>علاج متفق عليه Remedy agreed</th><th>علاج خلص Remedy done</th>
<th>متأخر Overdue</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["on_site"]}</td>
<td class='num'>{totals["off_site"]}</td>
<td class='num'>{totals["exceedances"]}</td>
<td class='num'>{totals["within_limit"]}</td>
<td class='num'>{totals["not_measured"]}</td>
<td class='num'>{totals["awaiting_agreement"]}</td>
<td class='num'>{totals["remedy_agreed"]}</td>
<td class='num'>{totals["remedy_done"]}</td>
<td class='num'>{overdue}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش وقائع — no entries yet.</p>"}
<div class='card'><h2>واقعة جديدة — New entry</h2>
<form method='post' action='/contracts/{contract_id}/environment'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='emission'>انبعاث — emission</option>
<option value='surface_discharge'>تصريف سطحي — surface discharge</option>
<option value='effluent'>صرف سائل — effluent</option>
<option value='other_pollutant'>ملوث آخر — other pollutant</option>
<option value='damage_nuisance'>ضرر أو إزعاج — damage or nuisance</option>
</select></div>
<div><label>المكان Location *</label>
<select name='location' required>
<option value=''>اختر — choose</option>
<option value='on_site'>في الموقع — on Site</option>
<option value='off_site'>بره الموقع — off Site</option>
</select></div>
<div><label>تاريخ الملاحظة Observed *</label>
<input name='observed_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>القيمة المقاسة Measured value</label><input name='measured_value'></div>
<div><label>قيمة الحد Limit value</label><input name='limit_value'></div>
<div><label>الوحدة Unit</label><input name='unit'></div>
<div><label>أساس الحد Limit basis</label>
<select name='limit_basis'>
<option value=''>اختر — choose</option>
<option value='specification'>قيمة المواصفات — Specification</option>
<option value='applicable_law'>قيمة القانون المطبق — applicable law</option>
</select></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل الواقعة — Record entry</button></form></div>"""
        return page("حماية البيئة", body)

    def _environment_block(self, row: dict[str, Any]) -> str:
        forms = []
        if row["remedy_date"]:
            forms.append(f"""
<form method='post' action='/environment/{row["id"]}/withdraw-completion'>
<input name='reason' placeholder='سبب سحب إتمام العلاج Reason' required>
<button class='secondary'>اسحب إتمام العلاج بسبب — Withdraw completion</button></form>""")
        elif row["agreed_actions"]:
            forms.append(f"""
<form method='post' action='/environment/{row["id"]}/complete-remedy'>
<div class='grid'>
<div><label>تاريخ تنفيذ العلاج Remedy date *</label>
<input name='remedy_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مدير المشروع راضي؟ PM satisfied *</label>
<select name='pm_satisfied' required>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه، لرضاه — yes, to PM satisfaction</option>
<option value='no'>لأ — no</option>
</select></div></div>
<button class='secondary'>سجل تنفيذ العلاج — Record remedy implemented</button></form>
<form method='post' action='/environment/{row["id"]}/withdraw-agreement'>
<input name='reason' placeholder='سبب سحب الاتفاق Reason' required>
<button class='secondary'>اسحب اتفاق العلاج بسبب — Withdraw agreement</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/environment/{row["id"]}/agree-remedy'>
<div class='grid'>
<div><label>الإجراءات المتفق عليها مع مدير المشروع Agreed actions *</label>
<input name='agreed_actions' required></div>
<div><label>ميعاد العلاج Remedy due *</label>
<input name='remedy_due_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<button class='secondary'>سجل اتفاق العلاج — Record remedy agreement</button></form>
<form method='post' action='/environment/{row["id"]}/correct'>
<div class='grid'>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>المقاس Measured</label>
<input name='measured_value' value='{esc(row["measured_value"] or "")}'></div>
<div><label>الحد Limit</label>
<input name='limit_value' value='{esc(row["limit_value"] or "")}'></div>
<div><label>الوحدة Unit</label>
<input name='unit' value='{esc(row["unit"] or "")}'></div>
<div><label>أساس الحد Limit basis</label>
<select name='limit_basis'>
<option value=''>اختر — choose</option>
<option value='specification'>المواصفات — Specification</option>
<option value='applicable_law'>القانون المطبق — applicable law</option>
</select></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الواقعة — Correct entry</button></form>""")
        measurement = (
            f"{esc(row['measured_value'])} {esc(row['unit'])} / limit "
            f"{esc(row['limit_value'])} {esc(row['unit'])} "
            f"({esc(LIMIT_BASES[row['limit_basis']])})"
            if row["measured_value"] is not None
            else "not measured — مش متقاسة"
        )
        return f"""
<div class='card'><h2>واقعة Entry {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(LOCATIONS[row["location"]])} |
observed {esc(row["observed_date"])}<br>
{esc(row["description"])}<br>
القياس Measurement: <strong>{measurement}</strong><br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(environment_standing(row))}</strong></p>
{entry_card_tail("environment", row, forms, "الغِ الواقعة بسبب — Cancel entry", "استرجع الواقعة بسبب — Restore entry")}"""

    def create_environment(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_environment(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/environment")
        self.store.audit(contract_id, "environment", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/environment")

    def environment_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_environment(entry_id)
        if not row:
            return error_page(["environment entry not found"], status=404)
        try:
            if action == "agree-remedy":
                fields = {k: _first(form, k) for k in ("agreed_actions", "remedy_due_date")}
                self.store.agree_environment_remedy(entry_id, fields)
            elif action == "complete-remedy":
                fields = {k: _first(form, k) for k in ("remedy_date", "pm_satisfied")}
                self.store.complete_environment_remedy(entry_id, fields)
            elif action == "withdraw-agreement":
                self.store.withdraw_environment_agreement(entry_id, _first(form, "reason"))
            elif action == "withdraw-completion":
                self.store.withdraw_environment_completion(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in ("description", "measured_value", "limit_value", "unit", "limit_basis", "reason")
                }
                self.store.correct_environment(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_environment_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown environment action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/environment")
        self.store.audit(row["contract_id"], f"environment_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/environment")

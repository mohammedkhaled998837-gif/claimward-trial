"""Risk events register page (SPD GCC 11-12)."""

from __future__ import annotations

from typing import Any

from ..store_risk_events import CAUSES, ENTRY_FIELDS, SUBJECTS, risk_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class RiskEventsMixin(PageHost):
    def risk_events_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_risk_events(contract_id)
        totals = self.store.risk_event_totals(contract_id)
        currency_rows = "".join(
            f"<tr><td>{esc(cur)}</td><td class='num'>{esc(vals['employer'])}</td>"
            f"<td class='num'>{esc(vals['contractor'])}</td></tr>"
            for cur, vals in sorted(totals["currencies"].items())
        )
        blocks = [self._risk_block(row) for row in rows]
        body = f"""
<h1>أحداث المخاطر — Risk events</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>صاحب العمل بيتحمل المخاطر اللي العقد بيقول إنها مخاطر
صاحب العمل، والمقاول بيتحمل اللي العقد بيقول إنها مخاطر
المقاول (GCC 10.1). من تاريخ البدء لحد شهادة فترة
العيوب، مخاطر صاحب العمل (GCC 11.1): (أ) الإصابة أو
الوفاة أو فقد أو تلف الممتلكات — غير الأعمال والمعدات
الثابتة والخامات والمعدات — بسبب استخدام الموقع اللي لا
مفر منه أو إهمال صاحب العمل أو مخالفته؛ (ب) تلف الأعمال
والمعدات الثابتة والخامات والمعدات بسبب خطأ صاحب العمل
أو تصميمه أو الحرب أو التلوث الإشعاعي. ومن تاريخ الإتمام
لحد شهادة فترة العيوب، فقد أو تلف الأعمال والمعدات
الثابتة والخامات مخاطرة صاحب عمل (GCC 11.2) إلا لو
بسبب عيب كان موجودًا عند الإتمام أو حدث قبل الإتمام
مش مخاطرة صاحب عمل أو أنشطة المقاول بعد الإتمام. واللي
مش مخاطرة صاحب عمل فهو مخاطرة مقاول (GCC 12.1). سجّل كل
حدث بموضوعه وسببه المختارين صراحة وتاريخه وتاريخ البدء
وتاريخ الإتمام وشهادة فترة العيوب لو معروفين والتكلفة
المقدرة بعملتها المسماة؛ التوزيع بيتحسب وبيتمسّى ببنده،
والحدث قبل البدء أو بعد شهادة فترة العيوب بره الفترات
المذكورة ومش بيتنسب لحد، والإصلاح واقعة بتتسجل بتاريخها
وتكلفتها الفعلية مرة واحدة.
المصدر: World Bank SPD Small Works GCC 10.1, 11.1, 11.2, 12.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Employer risks GCC 11.1(a)/(b) from Start Date to the
Defects Liability Certificate; Works/Plant/Materials loss
or damage after Completion is Employer risk under GCC 11.2
except its three named exceptions; anything not an Employer
risk is a Contractor risk under GCC 12.1.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>صاحب عمل Employer</th>
<th>مقاول Contractor</th><th>بره الفترة Outside period</th>
<th>اتصلّحت Rectified</th>
<th>مستنية الإصلاح Awaiting rectification</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["employer"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["outside_period"]}</td>
<td class='num'>{totals["rectified"]}</td>
<td class='num'>{totals["awaiting_rectification"]}</td></tr></table>
<table><tr><th>العملة Currency</th>
<th>مقدر صاحب عمل Employer estimated</th>
<th>مقدر مقاول Contractor estimated</th></tr>{currency_rows}</table></div>
{"".join(blocks) or "<p>لسه مفيش أحداث مخاطر — no risk events yet.</p>"}
<div class='card'><h2>حدث مخاطرة جديد — New risk event</h2>
<form method='post' action='/contracts/{contract_id}/risk-events'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الموضوع Subject *</label>
<select name='subject' required>
<option value=''>اختر — choose</option>{_options(SUBJECTS)}
</select></div>
<div><label>السبب Cause *</label>
<select name='cause' required>
<option value=''>اختر — choose</option>{_options(CAUSES)}
</select></div>
<div><label>تاريخ الحدث Event date *</label>
<input name='event_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>تاريخ البدء Start Date *</label>
<input name='start_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>تاريخ الإتمام Completion Date</label>
<input name='completion_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>شهادة فترة العيوب Defects Liability Certificate</label>
<input name='defects_liability_certificate_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
<div><label>التكلفة المقدرة Estimated cost *</label>
<input name='estimated_cost' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل الحدث — Record risk event</button></form></div>"""
        return page("أحداث المخاطر", body)

    def _risk_block(self, row: dict[str, Any]) -> str:
        standing = risk_standing(row)
        forms = []
        if row["rectified_date"]:
            forms.append(f"""
<form method='post' action='/risk-events/{row["id"]}/withdraw-rectification'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب الإصلاح بسبب — Withdraw rectification</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/risk-events/{row["id"]}/rectify'>
<div class='grid'>
<div><label>تاريخ الإصلاح Rectified *</label>
<input name='rectified_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>التكلفة الفعلية Actual cost *</label>
<input name='actual_cost' required></div>
</div>
<button class='secondary'>سجل الإصلاح — Record rectification</button></form>""")
        forms.append(f"""
<form method='post' action='/risk-events/{row["id"]}/correct'>
<div class='grid'>
<div><label>التكلفة المقدرة Estimated cost *</label>
<input name='estimated_cost' value='{esc(row["estimated_cost"])}' required></div>
<div><label>العملة Currency *</label>
<input name='currency' value='{esc(row["currency"])}' required></div>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح التقدير والوصف — Correct estimate &amp; description</button></form>""")
        completion = row["completion_date"] or "لسه — not yet"
        dlc = row["defects_liability_certificate_date"] or "لسه ما صدرتش — not yet issued"
        return f"""
<div class='card'><h2>حدث مخاطرة Risk event {esc(row["reference"])}</h2>
<p>{esc(SUBJECTS[row["subject"]])} | {esc(CAUSES[row["cause"]])}<br>
الحدث Event: {esc(row["event_date"])} |
البدء Start: {esc(row["start_date"])} |
الإتمام Completion: {esc(completion)} |
شهادة فترة العيوب DLC: {esc(dlc)}<br>
المقدر Estimated: {esc(row["estimated_cost"])} {esc(row["currency"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوصف Description: {esc(row["description"])}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("risk-events", row, forms, "الغِ السجل بسبب — Cancel entry", "استرجع السجل بسبب — Restore entry")}"""

    def create_risk_event(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_risk_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/risk-events")
        self.store.audit(contract_id, "risk_event", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/risk-events")

    def risk_event_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_risk_event(entry_id)
        if not row:
            return error_page(["risk event entry not found"], status=404)
        try:
            if action == "rectify":
                fields = {k: _first(form, k) for k in ("rectified_date", "actual_cost")}
                self.store.record_risk_rectification(entry_id, fields)
            elif action == "withdraw-rectification":
                self.store.withdraw_risk_rectification(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("estimated_cost", "currency", "description", "reason")}
                self.store.correct_risk_event(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_risk_event_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown risk event action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/risk-events")
        self.store.audit(row["contract_id"], f"risk_event_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/risk-events")

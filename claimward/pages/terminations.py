"""Termination register page (SPD GCC 61)."""

from __future__ import annotations

from typing import Any

from ..store_terminations import (
    BREACH_CODES,
    DUTIES,
    ENTRY_FIELDS,
    GROUNDS,
    PARTIES,
    termination_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


class TerminationsMixin(PageHost):
    def terminations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_terminations(contract_id)
        totals = self.store.termination_totals(contract_id)
        blocks = [self._termination_block(row) for row in rows]
        body = f"""
<h1>إنهاء العقد — Termination</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المالك أو المقاول يقدر ينهي العقد لو الطرف التاني عمل
إخلال جوهري (GCC 61.1)، والإخلالات الجوهرية مذكورة في
GCC 61.2 (أ)–(ح)، ومنها الغش والفساد (ح) اللي المالك
يقدر بعد إخطار كتابي 14 يوم ينهي ويطرد المقاول. والمالك
يقدر ينهي للملاءمة (GCC 61.3). لو العقد انتهى، المقاول
يوقف الشغل فورًا ويأمّن الموقع ويسيبه بأسرع ما يمكن
(GCC 61.4). إخطار إخلال لسبب غير المذكورين بيروح لمدير
المشروع وهو يقرر إنه جوهري ولا لأ (GCC 61.5). سجّل هنا
كل إخطار إنهاء: مين باعته وأساسه المختار صراحة وتاريخ
الإخطار؛ وقرار مدير المشروع والإنهاء وواجبات GCC 61.4
بيتسجلوا لما يحصلوا.
المصدر: World Bank SPD Small Works GCC 61
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Either party may terminate for the other's fundamental
breach, GCC 61.1-61.2; the Employer may terminate for
convenience, GCC 61.3; on termination the Contractor stops
work immediately, makes the Site safe and secure and
leaves as soon as reasonably possible, GCC 61.4; other
breaches go to the PM to decide, GCC 61.5.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>مالك Employer</th>
<th>مقاول Contractor</th><th>ملاءمة Convenience</th>
<th>مذكورة Listed</th><th>مستنية مدير المشروع Awaiting PM</th>
<th>انتهت Terminated</th><th>واجبات كاملة Duties complete</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["employer"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["convenience"]}</td>
<td class='num'>{totals["listed"]}</td>
<td class='num'>{totals["awaiting_pm"]}</td>
<td class='num'>{totals["terminated"]}</td>
<td class='num'>{totals["duties_complete"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش إخطارات إنهاء — no termination notices recorded yet.</p>"}
<div class='card'><h2>إخطار إنهاء جديد — New termination notice</h2>
<form method='post' action='/contracts/{contract_id}/terminations'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مين بينهي Terminating party *</label>
<select name='party' required>
<option value=''>اختر — choose</option>
<option value='employer'>المالك — Employer</option>
<option value='contractor'>المقاول — Contractor</option>
</select></div>
<div><label>الأساس Ground *</label>
<select name='ground' required>
<option value=''>اختر — choose</option>
<option value='listed_fundamental'>إخلال جوهري مذكور GCC 61.2 — listed fundamental breach</option>
<option value='other_breach'>إخلال آخر، مدير المشروع يقرر GCC 61.5 — other breach</option>
<option value='employer_convenience'>ملاءمة المالك GCC 61.3 — Employer convenience</option>
</select></div>
<div><label>حرف الإخلال Breach code (GCC 61.2)</label>
<select name='breach_code'>
<option value=''>اختر — choose</option>
<option value='a'>(a) contractor stops work 28 days</option>
<option value='b'>(b) PM delay instruction not withdrawn 28 days</option>
<option value='c'>(c) bankruptcy/liquidation</option>
<option value='d'>(d) certified payment unpaid 84 days</option>
<option value='e'>(e) failure to correct a Defect after PM notice</option>
<option value='f'>(f) required Security not maintained</option>
<option value='g'>(g) delay by maximum-LD days (PCC)</option>
<option value='h'>(h) fraud and corruption, 14 days notice</option>
</select></div>
<div><label>تاريخ الإخطار Notice date *</label>
<input name='notice_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل — Record</button></form></div>"""
        return page("إنهاء العقد", body)

    def _termination_block(self, row: dict[str, Any]) -> str:
        standing = termination_standing(row)
        forms = []
        if row["ground"] == "other_breach" and not row["pm_decision"]:
            forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/pm-decide'>
<div class='grid'>
<div><label>قرار مدير المشروع PM decision *</label>
<select name='decision' required>
<option value=''>اختر — choose</option>
<option value='fundamental'>جوهري — fundamental</option>
<option value='not_fundamental'>مش جوهري — not fundamental</option>
</select></div>
<div><label>تاريخ القرار Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مرجع القرار Decision reference *</label>
<input name='decision_reference' required></div>
</div>
<button class='secondary'>سجل قرار مدير المشروع — Record PM decision</button></form>""")
        if row["pm_decision"] and not row["termination_date"]:
            forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/withdraw-pm-decision'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب قرار مدير المشروع بسبب — Withdraw PM decision</button></form>""")
        if not row["termination_date"]:
            forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/terminate'>
<label>تاريخ الإنهاء Termination date *</label>
<input name='termination_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل الإنهاء — Record termination</button></form>""")
        else:
            forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/duty'>
<div class='grid'>
<div><label>واجب GCC 61.4 Duty *</label>
<select name='duty' required>
<option value=''>اختر — choose</option>
<option value='stopped_work'>وقف الشغل — stopped work</option>
<option value='site_safe'>أمّن الموقع — site safe and secure</option>
<option value='left_site'>ساب الموقع — left the Site</option>
</select></div>
<div><label>التاريخ Date *</label>
<input name='duty_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<button class='secondary'>سجل الواجب — Record duty</button></form>
<form method='post' action='/terminations/{row["id"]}/withdraw-duty'>
<div class='grid'>
<div><label>الواجب Duty *</label>
<select name='duty' required>
<option value=''>اختر — choose</option>
<option value='stopped_work'>وقف الشغل — stopped work</option>
<option value='site_safe'>أمّن الموقع — site safe and secure</option>
<option value='left_site'>ساب الموقع — left the Site</option>
</select></div>
<div><label>سبب السحب Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>اسحب الواجب بسبب — Withdraw duty</button></form>
<form method='post' action='/terminations/{row["id"]}/withdraw-termination'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب الإنهاء بسبب — Withdraw termination</button></form>""")
        forms.append(f"""
<form method='post' action='/terminations/{row["id"]}/correct'>
<div class='grid'>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الوصف — Correct description</button></form>""")
        code = BREACH_CODES[row["breach_code"]] if row["breach_code"] else ""
        duties = " | ".join(
            f"{esc(DUTIES[d])}: {esc(row[col] or '—')}"
            for d, col in (
                ("stopped_work", "stopped_work_date"),
                ("site_safe", "site_safe_date"),
                ("left_site", "left_site_date"),
            )
        )
        return f"""
<div class='card'><h2>إنهاء Termination {esc(row["reference"])}</h2>
<p>{esc(PARTIES[row["party"]])} | {esc(GROUNDS[row["ground"]])}<br>
{esc(code)}<br>
تاريخ الإخطار Notice: {esc(row["notice_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوصف Description: {esc(row["description"])}<br>
قرار مدير المشروع PM decision: {esc(row["pm_decision"] or "—")}
{esc(row["pm_decision_date"] or "")} {esc(row["pm_decision_reference"] or "")}<br>
تاريخ الإنهاء Terminated: {esc(row["termination_date"] or "—")}<br>
{duties}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("terminations", row, forms, "الغِ السجل بسبب — Cancel entry", "استرجع السجل بسبب — Restore entry")}"""

    def create_termination(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_termination(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/terminations")
        self.store.audit(contract_id, "termination", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/terminations")

    def termination_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_termination(entry_id)
        if not row:
            return error_page(["termination entry not found"], status=404)
        try:
            if action == "pm-decide":
                fields = {k: _first(form, k) for k in ("decision", "decision_date", "decision_reference")}
                self.store.pm_decide_termination(entry_id, fields)
            elif action == "withdraw-pm-decision":
                self.store.withdraw_pm_decision(entry_id, _first(form, "reason"))
            elif action == "terminate":
                self.store.terminate(entry_id, {"termination_date": _first(form, "termination_date")})
            elif action == "withdraw-termination":
                self.store.withdraw_termination(entry_id, _first(form, "reason"))
            elif action == "duty":
                fields = {k: _first(form, k) for k in ("duty", "duty_date")}
                self.store.record_termination_duty(entry_id, fields)
            elif action == "withdraw-duty":
                fields = {k: _first(form, k) for k in ("duty", "reason")}
                self.store.withdraw_termination_duty(entry_id, fields)
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_termination(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_termination_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown termination action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/terminations")
        self.store.audit(row["contract_id"], f"termination_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/terminations")

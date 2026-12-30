"""Interpretation queries register page (SPD GCC 2.1)."""

from __future__ import annotations

from typing import Any

from ..store_interpretation_queries import BASES, ENTRY_FIELDS, interpretation_queries_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_INSTRUCTION_FIELDS = ENTRY_FIELDS[6:]


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _instruction_inputs() -> str:
    return """
<div><label>حالة تعليمات مدير المشروع Instruction state *</label>
<select name='instruction_state' required>
<option value=''>اختر — choose</option>
<option value='instructed'>أصدر تعليمات — instructed</option>
<option value='not_yet'>لسه ما أصدرش — not yet instructed</option>
</select></div>
<div><label>تاريخ التعليمات Instruction date</label>
<input name='instruction_date' type='date'></div>
<div><label>نص التعليمات Instruction text</label>
<input name='instruction_text'></div>
<div><label>مرجع التعليمات Instruction reference</label>
<input name='instruction_reference'></div>"""


class InterpretationQueriesMixin(PageHost):
    def interpretation_queries_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_interpretation_queries(contract_id)
        totals = self.store.interpretation_queries_totals(contract_id)
        blocks = [self._interpretation_queries_block(row) for row in rows]
        body = f"""
<h1>استفسارات التفسير — Interpretation queries</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>في تفسير الشروط العامة دي: صيغة الجنس تشمل كل الأجناس،
والمفرد يشمل الجمع والجمع يشمل المفرد، والعناوين مالها دلالة،
والكلمات بمعناها العادي بلغة العقد ما لم تكن معرّفة صراحة،
ومدير المشروع بيصدر تعليمات توضّح الاستفسارات عن الشروط دي.
أساس التفسير بيتختار صراحة من قواعد البند نفسه من غير افتراضي،
والبند أو الكلمة محل الاستفسار ونص الاستفسار ومين سأل بيتكتبوا
زي ما هم. حالة التعليمات صريحة (أصدرها بتاريخ مش قبل تاريخ
الاستفسار ونصها ومرجعها زي ما اتكتبوا، أو لسه ما أصدرهاش
ومسمّاة في انتظار تعليماته الموضّحة ومفيش فترة مخترعة).
المصدر: World Bank SPD Small Works GCC 2.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(In interpreting these GCC, words indicating one gender include
all genders, the singular includes the plural and the plural
includes the singular, headings have no significance, words have
their normal meaning under the language of the Contract unless
specifically defined, and the Project Manager shall provide
instructions clarifying queries about these GCC, GCC 2.1.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أصدر تعليمات Instructed</th>
<th>لسه Not yet instructed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["instructed"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش استفسارات تفسير — no interpretation queries yet.</p>"}
<div class='card'><h2>استفسار جديد — New query</h2>
<form method='post' action='/contracts/{contract_id}/interpretation-queries'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>البند أو الكلمة Subject *</label>
<input name='subject' required></div>
<div><label>أساس التفسير Interpretation basis *</label>
<select name='basis' required>
<option value=''>اختر — choose</option>{_options(BASES)}
</select></div>
<div><label>نص الاستفسار Query text *</label>
<input name='query_text' required></div>
<div><label>سأل مين Asked by *</label>
<input name='asked_by' required></div>
<div><label>تاريخ الاستفسار Query date *</label>
<input name='query_date' type='date' required></div>
{_instruction_inputs()}
</div>
<button>سجل — Record query</button></form></div>"""
        return page("استفسارات التفسير", body)

    def _interpretation_queries_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["subject"])}</h2>
<p>أساس التفسير Basis: {esc(row["basis"])}<br>
الاستفسار Query: {esc(row["query_text"])}<br>
سأل Asked by: {esc(row["asked_by"])} | {esc(row["query_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(interpretation_queries_standing(row))}</strong></p>
<form method='post' action='/interpretation-queries/{row["id"]}/correct'>
<div class='grid'>
{_instruction_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح التعليمات — Correct instruction</button></form>
<form method='post' action='/interpretation-queries/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_interpretation_queries(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_interpretation_queries(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/interpretation-queries")
        self.store.audit(contract_id, "interpretation_queries", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/interpretation-queries")

    def interpretation_queries_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_interpretation_queries(entry_id)
        if not row:
            return error_page(["interpretation query entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_INSTRUCTION_FIELDS, "reason")}
                self.store.correct_interpretation_queries(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_interpretation_queries_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown interpretation queries action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/interpretation-queries")
        self.store.audit(row["contract_id"], f"interpretation_queries_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/interpretation-queries")

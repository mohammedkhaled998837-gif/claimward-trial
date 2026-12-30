"""Language, governing law & import prohibitions page (SPD GCC 3)."""

from __future__ import annotations

from typing import Any

from ..store_language_law import ENTRY_FIELDS, language_law_outcome
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail


class LanguageLawMixin(PageHost):
    def language_law_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_language_law(contract_id)
        totals = self.store.language_law_totals(contract_id)
        if totals["language_law"]:
            standing_note = (
                "<p>لغة العقد والقانون الحاكم مسجلين من الشروط الخاصة — "
                "the language and governing law stated in the PCC are "
                "recorded below (GCC 3.1).</p>"
            )
        else:
            standing_note = (
                "<p>لسه مفيش سجل واقف للغة العقد والقانون الحاكم — "
                "no standing language/governing-law entry yet; record "
                "what the PCC states (GCC 3.1). اللي مش مسجل هنا مش "
                "معناه إن الشروط الخاصة ما قالتهوش. (Not recorded "
                "here does not mean the PCC does not state it.)</p>"
            )
        blocks = [self._language_law_block(row) for row in rows]
        body = f"""
<h1>لغة العقد والقانون وحظر الاستيراد — Language, governing law &amp; import prohibitions</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لغة العقد والقانون اللي بيحكمه مكتوبين في الشروط الخاصة
(GCC 3.1) — سجّلهم زي ما هم مكتوبين ومكانهم في الشروط
الخاصة، ومفيش لغة أو قانون بيتلّف أو بيتملى من البرنامج.
وطول تنفيذ العقد المقاول ملتزم بحظر استيراد البضائع
والخدمات في بلد صاحب العمل لما (a) القانون أو اللوائح
الرسمية في بلد المقترض تحظر العلاقات التجارية مع بلد، أو
(b) تنفيذًا لقرار مجلس الأمن تحت الفصل السابع يتحظر
استيراد بضائع من بلد أو أي دفعات لأي بلد أو شخص أو جهة
فيها (GCC 3.2). سجّل كل فحص استيراد: بلد المنشأ والموضوع
والأساس (a) أو (b) ومصدر الحظر المسمّى والنتيجة المختارة
صراحة وتاريخ الفحص؛ البرنامج بيسجّل الفحص ومش بيقرر
القانون. المصدر: World Bank SPD Small Works GCC 3.1–3.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The language of the Contract and the law governing it are
stated in the PCC (GCC 3.1). Throughout execution the Contractor
complies with the import prohibitions in the Employer's country
under GCC 3.2(a) law or official regulations, or 3.2(b) a UN
Security Council Chapter VII decision.)</p>
{standing_note}
<div class='card'><h2>الإجماليات — Totals</h2>
<p>واقفة Standing: <strong>{totals["standing"]}</strong> |
لغة وقانون Language/law: <strong>{totals["language_law"]}</strong> |
فحوص استيراد Import checks: <strong>{totals["import_checks"]}</strong> |
محظور Prohibited: <strong>{totals["prohibited"]}</strong> |
مش محظور في الفحص Not prohibited: <strong>{totals["not_prohibited"]}</strong> |
أساس (a): <strong>{totals["basis_law_or_regulations"]}</strong> |
أساس (b): <strong>{totals["basis_unsc_chapter_vii"]}</strong></p></div>
{"".join(blocks) or "<p>لسه مفيش سجلات — no entries recorded yet.</p>"}
<div class='card'><h2>سجل جديد — New entry</h2>
<form method='post' action='/contracts/{contract_id}/language-law'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='contract_language_law'>لغة العقد والقانون الحاكم — contract language &amp; governing law (GCC 3.1)</option>
<option value='import_check'>فحص حظر استيراد — import prohibition check (GCC 3.2)</option>
</select></div>
<div><label>لغة العقد Language (GCC 3.1)</label><input name='language'></div>
<div><label>القانون الحاكم Governing law (GCC 3.1)</label><input name='governing_law'></div>
<div><label>مكانهم في الشروط الخاصة PCC reference (GCC 3.1)</label><input name='pcc_reference'></div>
<div><label>بلد المنشأ Origin country (GCC 3.2)</label><input name='origin_country'></div>
<div><label>الموضوع Subject (GCC 3.2)</label>
<select name='subject'>
<option value=''>اختر — choose</option>
<option value='goods'>بضائع — goods</option>
<option value='services'>خدمات — services</option>
<option value='payment'>دفعة — payment</option>
</select></div>
<div><label>الأساس Basis (GCC 3.2)</label>
<select name='basis'>
<option value=''>اختر — choose</option>
<option value='law_or_regulations'>(a) قانون أو لوائح رسمية — law or official regulations</option>
<option value='unsc_chapter_vii'>(b) قرار مجلس الأمن فصل سابع — UNSC Chapter VII</option>
</select></div>
<div><label>مصدر الحظر المسمّى Prohibition source (GCC 3.2)</label><input name='prohibition_source'></div>
<div><label>النتيجة Outcome (GCC 3.2)</label>
<select name='outcome'>
<option value=''>اختر — choose</option>
<option value='prohibited'>محظور — prohibited</option>
<option value='not_prohibited'>مش محظور في المصدر المسمّى — not prohibited in the named source</option>
</select></div>
<div><label>تاريخ الفحص Check date (GCC 3.2)</label>
<input name='check_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل — Record</button></form></div>"""
        return page("لغة العقد والقانون", body)

    def _language_law_block(self, row: dict[str, Any]) -> str:
        return f"""
<div class='card'><h2>سجل Entry {esc(row["reference"])}</h2>
<p>النوع Kind: {esc(row["kind"])} | الحالة Status:
<strong>{esc(row["status"])}</strong><br>
<strong>{esc(language_law_outcome(row))}</strong><br>
الوصف Description: {esc(row["description"])}</p>
<form method='post' action='/language-law/{row["id"]}/correct'>
<div class='grid'>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الوصف — Correct description</button></form>
{entry_card_tail("language-law", row, [], "الغِ السجل بسبب — Cancel entry", "استرجع السجل بسبب — Restore entry")}"""

    def create_language_law(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_language_law(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/language-law")
        self.store.audit(contract_id, "language_law", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/language-law")

    def language_law_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_language_law(entry_id)
        if not row:
            return error_page(["language/law entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_language_law(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_language_law_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown language/law action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/language-law")
        self.store.audit(row["contract_id"], f"language_law_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/language-law")

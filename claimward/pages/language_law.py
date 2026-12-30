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
            standing_note = "<p>the language and governing law stated in the PCC are recorded below (GCC 3.1).</p>"
        else:
            standing_note = (
                "<p>no standing language/governing-law entry yet; record "
                "what the PCC states (GCC 3.1). (Not recorded "
                "here does not mean the PCC does not state it.)</p>"
            )
        blocks = [self._language_law_block(row) for row in rows]
        body = f"""
<h1>Language, governing law &amp; import prohibitions</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The language of the Contract and the law governing it are
stated in the PCC (GCC 3.1) — record them as written and where
they are in the PCC, and no language or law is invented or
filled in by the program. Throughout execution of the Contract
the Contractor complies with the prohibitions on importing goods
and services into the Employer's country when (a) the law or
official regulations in the Borrower's country prohibit trade
relations with a country, or (b) in implementation of a Security
Council decision under Chapter VII, importing goods from a
country or any payments to any country, person or entity in it
are prohibited (GCC 3.2). Record each import check: the origin
country, the subject, the basis (a) or (b), the named prohibition
source, the explicitly chosen outcome and the check date; the
program records the check and does not decide the law.
Source: World Bank SPD Small Works GCC 3.1–3.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The language of the Contract and the law governing it are
stated in the PCC (GCC 3.1). Throughout execution the Contractor
complies with the import prohibitions in the Employer's country
under GCC 3.2(a) law or official regulations, or 3.2(b) a UN
Security Council Chapter VII decision.)</p>
{standing_note}
<div class='card'><h2>Totals</h2>
<p>Standing: <strong>{totals["standing"]}</strong> |
Language/law: <strong>{totals["language_law"]}</strong> |
Import checks: <strong>{totals["import_checks"]}</strong> |
Prohibited: <strong>{totals["prohibited"]}</strong> |
Not prohibited: <strong>{totals["not_prohibited"]}</strong> |
Basis (a): <strong>{totals["basis_law_or_regulations"]}</strong> |
Basis (b): <strong>{totals["basis_unsc_chapter_vii"]}</strong></p></div>
{"".join(blocks) or "<p>no entries recorded yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/language-law'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='contract_language_law'>contract language &amp; governing law (GCC 3.1)</option>
<option value='import_check'>import prohibition check (GCC 3.2)</option>
</select></div>
<div><label>Language (GCC 3.1)</label><input name='language'></div>
<div><label>Governing law (GCC 3.1)</label><input name='governing_law'></div>
<div><label>PCC reference (GCC 3.1)</label><input name='pcc_reference'></div>
<div><label>Origin country (GCC 3.2)</label><input name='origin_country'></div>
<div><label>Subject (GCC 3.2)</label>
<select name='subject'>
<option value=''>choose</option>
<option value='goods'>goods</option>
<option value='services'>services</option>
<option value='payment'>payment</option>
</select></div>
<div><label>Basis (GCC 3.2)</label>
<select name='basis'>
<option value=''>choose</option>
<option value='law_or_regulations'>(a) law or official regulations</option>
<option value='unsc_chapter_vii'>(b) UNSC Chapter VII</option>
</select></div>
<div><label>Prohibition source (GCC 3.2)</label><input name='prohibition_source'></div>
<div><label>Outcome (GCC 3.2)</label>
<select name='outcome'>
<option value=''>choose</option>
<option value='prohibited'>prohibited</option>
<option value='not_prohibited'>not prohibited in the named source</option>
</select></div>
<div><label>Check date (GCC 3.2)</label>
<input name='check_date' placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Language and governing law", body)

    def _language_law_block(self, row: dict[str, Any]) -> str:
        return f"""
<div class='card'><h2>Entry {esc(row["reference"])}</h2>
<p>Kind: {esc(row["kind"])} | Status:
<strong>{esc(row["status"])}</strong><br>
<strong>{esc(language_law_outcome(row))}</strong><br>
Description: {esc(row["description"])}</p>
<form method='post' action='/language-law/{row["id"]}/correct'>
<div class='grid'>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct description</button></form>
{entry_card_tail("language-law", row, [], "Cancel entry", "Restore entry")}"""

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

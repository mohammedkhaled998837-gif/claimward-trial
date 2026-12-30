"""SEA/SH Performance Declaration page (Appendix C)."""

from __future__ import annotations

from typing import Any

from ..store_seash_declaration import seash_declaration_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "subcontractor_name",
    "declaration_date",
    "contract_reference",
    "page_number",
    "declaration_kind",
    "award_evidence",
    "disqualification_from",
    "disqualification_to",
    "employer_name",
    "project_name",
    "contract_description",
    "evidence_summary",
    "contact_information",
    "signer_name",
    "signer_title",
    "date_signed",
    "countersignature",
    "countersigner_name",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _inputs() -> str:
    return """
<div><label>Subcontractor name *</label>
<input name='subcontractor_name' required></div>
<div><label>Date *</label><input name='declaration_date' required></div>
<div><label>Contract reference *</label>
<input name='contract_reference' required></div>
<div><label>Page *</label><input name='page_number' required></div>
<div><label>Declaration *</label>
<select name='declaration_kind' required>
<option value=''>choose</option>
<option value='not_disqualified'>(a) not disqualified</option>
<option value='disqualified'>(b) disqualified</option>
<option value='disqualified_award_favour'>(c) award in favour</option>
<option value='disqualified_capacity_demonstrated'>(d) capacity demonstrated</option>
<option value='disqualified_evidence_attached'>(e) evidence attached</option>
</select></div>
<div><label>(c) Arbitral award evidence</label>
<input name='award_evidence'></div>
<div><label>(d/e) Disqualification from</label>
<input name='disqualification_from'></div>
<div><label>(d/e) Disqualification to</label>
<input name='disqualification_to'></div>
<div><label>(d/e) Employer name</label>
<input name='employer_name'></div>
<div><label>(d/e) Project name</label>
<input name='project_name'></div>
<div><label>(d/e) Contract description</label>
<input name='contract_description'></div>
<div><label>(d/e) Evidence summary</label>
<input name='evidence_summary'></div>
<div><label>(d/e) Contact information</label>
<input name='contact_information'></div>
<div><label>Authorized signer *</label>
<input name='signer_name' required></div>
<div><label>Title *</label><input name='signer_title' required></div>
<div><label>Date signed *</label>
<input name='date_signed' required></div>
<div><label>Countersignature *</label>
<select name='countersignature' required>
<option value=''>choose</option>
<option value='signed'>signed</option>
<option value='not_signed'>not signed</option>
</select></div>
<div><label>Countersigner name</label>
<input name='countersigner_name'></div>"""


class SeashDeclarationMixin(PageHost):
    def seash_declarations_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_seash_declarations(contract_id)
        totals = self.store.seash_declaration_totals(contract_id)
        blocks = [self._seash_declaration_block(row) for row in rows]
        body = f"""
<h1>SEA/SH Performance Declaration</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Appendix C table is filled in by each subcontractor
proposed by the Contractor and not named in the Contract:
the subcontractor name, date, contract reference and page,
then one declaration: (a) not subject to disqualification
by the Bank for non-compliance with SEA/SH obligations;
(b) subject to disqualification; (c) had been subject to
disqualification and an arbitral award in the disqualification
case was made in their favour, with evidence of the award
attached; (d) had been subject to disqualification for two
years and subsequently demonstrated adequate capacity and
commitment; or (e) had been subject to disqualification for
two years and attached specific evidence of capacity and
commitment. For (d) and (e) the form asks for the period of
disqualification, employer name, project name, contract
description, evidence summary and contact information. The
person authorized to sign, their title, the date signed and
the Contractor countersignature close the form (Appendix C).
Each record is one declaration form as typed, the kind of
declaration is explicit with no default, and fields belonging
to another kind are refused by name against the clause.
Source: World Bank SPD Small Works Appendix C
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Appendix C table is filled in by each subcontractor
proposed by the Contractor that was not named in the
Contract, Appendix C.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Not disqualified</th>
<th>Disqualified family</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["not_disqualified"]}</td>
<td class='num'>{totals["disqualified_family"]}</td></tr></table></div>
{"".join(blocks) or "<p>no SEA/SH declarations yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/seash-declarations'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
{_inputs()}
</div>
<button>Record SEA/SH declaration</button></form></div>"""
        return page("SEA/SH Performance Declaration", body)

    def _seash_declaration_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Subcontractor: {esc(row["subcontractor_name"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(seash_declaration_standing(row))}</strong></p>
<form method='post' action='/seash-declarations/{row["id"]}/correct'>
<div class='grid'>
{_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct entry</button></form>
<form method='post' action='/seash-declarations/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_seash_declaration(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_seash_declaration(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/seash-declarations")
        self.store.audit(contract_id, "seash_declaration", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/seash-declarations")

    def seash_declaration_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_seash_declaration(entry_id)
        if not row:
            return error_page(["SEA/SH declaration entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_seash_declaration(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_seash_declaration_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown SEA/SH declaration action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/seash-declarations")
        self.store.audit(row["contract_id"], f"seash_declaration_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/seash-declarations")

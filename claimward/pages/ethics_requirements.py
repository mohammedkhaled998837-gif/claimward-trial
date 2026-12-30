"""Ethics requirement page (Appendix A 2.1)."""

from __future__ import annotations

from typing import Any

from ..store_ethics_requirements import ENTRY_FIELDS, ethics_requirements_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _entry_inputs() -> str:
    return """
<div><label>Party *</label>
<input name='party' required></div>
<div><label>Party kind *</label>
<select name='party_kind' required>
<option value=''>choose</option>
<option value='borrower'>borrower</option>
<option value='beneficiary'>beneficiary of Bank financing</option>
<option value='bidder'>bidder / applicant / proposer</option>
<option value='consultant'>consultant</option>
<option value='contractor'>contractor</option>
<option value='supplier'>supplier</option>
<option value='subcontractor'>sub-contractor</option>
<option value='subconsultant'>sub-consultant</option>
<option value='service_provider'>service provider</option>
<option value='agent_declared'>declared agent</option>
<option value='agent_undeclared'>undeclared agent</option>
<option value='personnel'>personnel</option>
</select></div>
<div><label>Phase *</label>
<select name='phase' required>
<option value=''>choose</option>
<option value='procurement'>procurement process</option>
<option value='selection'>selection</option>
<option value='contract_execution'>contract execution</option>
</select></div>
<div><label>Standing *</label>
<select name='standing_kind' required>
<option value=''>choose</option>
<option value='observed'>observed</option>
<option value='concern'>concern</option>
</select></div>
<div><label>Statement</label>
<input name='statement'></div>
<div><label>Concern detail</label>
<input name='concern_detail'></div>"""


class EthicsRequirementsMixin(PageHost):
    def ethics_requirements_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_ethics_requirements(contract_id)
        totals = self.store.ethics_requirements_totals(contract_id)
        blocks = [self._ethics_requirements_block(row) for row in rows]
        body = f"""
<h1>Ethics requirement</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Bank requires Borrowers (including beneficiaries of Bank
financing) and bidders, consultants, contractors, suppliers,
sub-contractors, sub-consultants, service providers and any
agents (declared or undeclared) and their personnel to observe
the highest standard of ethics during the procurement process,
selection and execution of Bank-financed contracts, and to
refrain from Fraud and Corruption (Appendix A 2.1). Each record
is one party undertaking: the reference, date and party are
written as they are. The party kind, phase and standing are
explicit with no default: observed compliance with its statement
and no concern text, or a concern with its detail and no
statement, named so against the clause, and crossed fields are
refused.
Source: World Bank SPD Small Works Appendix A 2.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Bank requires the parties named in Appendix A 2.1 to
observe the highest standard of ethics during procurement,
selection and contract execution, and refrain from Fraud
and Corruption.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Observed</th>
<th>Concern</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["observed"]}</td>
<td class='num'>{totals["concern"]}</td></tr></table></div>
{"".join(blocks) or "<p>no ethics requirement records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/ethics-requirements'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Recorded on *</label>
<input name='recorded_on' required></div>
{_entry_inputs()}
</div>
<button>Record ethics requirement</button></form></div>"""
        return page("Ethics requirement", body)

    def _ethics_requirements_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Recorded on: {esc(row["recorded_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(ethics_requirements_standing(row))}</strong></p>
<form method='post' action='/ethics-requirements/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct ethics requirement</button></form>
<form method='post' action='/ethics-requirements/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_ethics_requirements(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_ethics_requirements(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/ethics-requirements")
        self.store.audit(contract_id, "ethics_requirements", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/ethics-requirements")

    def ethics_requirements_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_ethics_requirements(entry_id)
        if not row:
            return error_page(["ethics requirement entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_ethics_requirements(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_ethics_requirements_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown ethics requirement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/ethics-requirements")
        self.store.audit(row["contract_id"], f"ethics_requirements_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/ethics-requirements")

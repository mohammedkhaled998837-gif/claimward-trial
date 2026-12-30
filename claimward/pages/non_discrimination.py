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
<h1>Non-discrimination and equal opportunity</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall not make decisions relating to the
employment or treatment of Contractor's Personnel on the basis
of personal characteristics unrelated to inherent job
requirements, and employment shall be based on equal
opportunity and fair treatment, with no discrimination in
recruitment and hiring, or in compensation and benefits, or
in working conditions and terms of employment, or in access
to training, or in job assignment, or in promotion, or in
termination of employment or retirement, or in disciplinary
practices. Special measures of protection or assistance to
remedy past discrimination, or selection for a particular job
based on its inherent requirements, are not discrimination,
and protection and assistance are provided as needed,
including for women, people with disabilities, migrant
workers and children of working age. Aspect, basis and
outcome are chosen explicitly, with no default; a decision
based on a characteristic unrelated to the job that proceeded
is rejected, naming GCC 9.4.18, and discrimination that has
not yet been remedied is named.
Source: World Bank SPD Small Works GCC 9.4.18
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Proceeded</th>
<th>Not proceeded</th><th>Discrimination found</th>
<th>Remedied</th><th>Not yet remedied</th>
<th>Special measures</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["proceeded"]}</td>
<td class='num'>{totals["not_proceeded"]}</td>
<td class='num'>{totals["discrimination_found"]}</td>
<td class='num'>{totals["remedied"]}</td>
<td class='num'>{totals["not_yet_remedied"]}</td>
<td class='num'>{totals["special_measures"]}</td></tr></table></div>
{"".join(blocks) or "<p>no decision checks yet.</p>"}
<div class='card'><h2>New decision check</h2>
<form method='post' action='/contracts/{contract_id}/non-discrimination'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Personnel *</label><input name='personnel' required></div>
<div><label>Aspect *</label>
<select name='aspect' required>
<option value=''>choose</option>{_options(ASPECTS)}
</select></div>
<div><label>Decision *</label><input name='decision' required></div>
<div><label>Decision date *</label>
<input name='decision_date' type='date' required></div>
<div><label>Basis *</label>
<select name='basis' required>
<option value=''>choose</option>{_options(BASES)}
</select></div>
<div><label>Basis detail *</label>
<input name='basis_detail' required></div>
<div><label>Special group</label>
<select name='special_group'>
<option value=''>choose</option>{_options(SPECIAL_GROUPS)}
</select></div>
<div><label>Other group named</label>
<input name='special_group_detail'></div>
<div><label>Outcome *</label>
<select name='outcome' required>
<option value=''>choose</option>{_options(OUTCOMES)}
</select></div>
<div><label>Remedy date</label>
<input name='remedy_date' type='date'></div>
<div><label>Remedy action</label>
<input name='remedy_action'></div>
</div>
<button>Record check</button></form></div>"""
        return page("Non-discrimination and equal opportunity", body)

    def _nd_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["personnel"])}</h2>
<p>{esc(ASPECTS.get(row["aspect"], row["aspect"]))} |
{esc(BASES.get(row["basis"], row["basis"]))}<br>
Decision: {esc(row["decision"])} ({esc(row["decision_date"])})<br>
Basis detail: {esc(row["basis_detail"])}
{esc(SPECIAL_GROUPS.get(row["special_group"], row["special_group"]))}
{esc(row["special_group_detail"])}<br>
Outcome: {esc(OUTCOMES.get(row["outcome"], row["outcome"]))}
{esc(row["remedy_date"])} {esc(row["remedy_action"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(non_discrimination_standing(row))}</strong></p>
<form method='post' action='/non-discrimination/{row["id"]}/correct'>
<div class='grid'>
<div><label>Outcome *</label>
<select name='outcome' required>
<option value=''>choose</option>{_options(OUTCOMES)}
</select></div>
<div><label>Remedy date</label>
<input name='remedy_date' type='date'></div>
<div><label>Remedy action</label>
<input name='remedy_action'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct outcome</button></form>
<form method='post' action='/non-discrimination/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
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

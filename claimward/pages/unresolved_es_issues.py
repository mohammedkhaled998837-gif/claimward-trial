"""Unresolved ES issues page (Appendix B(n)(v))."""

from __future__ import annotations

from typing import Any

from ..store_unresolved_es_issues import ENTRY_FIELDS, unresolved_es_issues_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _entry_inputs() -> str:
    return """
<div><label>Unresolved issue *</label>
<input name='issue' required></div>
<div><label>Cross-reference *</label>
<input name='cross_reference' required></div>
<div><label>Issue kind *</label>
<select name='issue_kind' required>
<option value=''>choose</option>
<option value='continued_violation'>continued violation</option>
<option value='equipment_failure'>continued failure of equipment</option>
<option value='vehicle_covers'>continued lack of vehicle covers</option>
<option value='spill_not_dealt'>spill not dealt with</option>
<option value='compensation'>continued compensation</option>
<option value='blasting'>continued blasting</option>
<option value='other'>other</option>
</select></div>
<div><label>Other detail</label>
<input name='other_detail'></div>"""


class UnresolvedEsIssuesMixin(PageHost):
    def unresolved_es_issues_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_unresolved_es_issues(contract_id)
        totals = self.store.unresolved_es_issues_totals(contract_id)
        blocks = [self._unresolved_es_issues_block(row) for row in rows]
        body = f"""
<h1>Unresolved ES issues</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include, under compliance, other unresolved
issues from previous reporting periods related to environmental
and social matters: continued violations, continued failure of
equipment, continued lack of vehicle covers, spills not dealt
with, continued compensation or blasting issues, and others,
with cross-reference to other sections where needed
(Appendix B(n)(v)). Each record is one carried-over issue: the
reference, reporting period, issue and cross-reference are
written as they are. The kind is explicit with no default: a
kind named in the clause, or other with its detail as written,
named as such against the clause, and detail on a named kind is
rejected.
Source: World Bank SPD Small Works Appendix B(n)(v)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under compliance, other unresolved
issues from previous reporting periods related to
environmental and social, Appendix B(n)(v).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Named kind</th>
<th>Other</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["named_kind"]}</td>
<td class='num'>{totals["other"]}</td></tr></table></div>
{"".join(blocks) or "<p>no unresolved ES issue records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/unresolved-es-issues'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_entry_inputs()}
</div>
<button>Record unresolved issue</button></form></div>"""
        return page("Unresolved ES issues", body)

    def _unresolved_es_issues_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(unresolved_es_issues_standing(row))}</strong></p>
<form method='post' action='/unresolved-es-issues/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct unresolved issue</button></form>
<form method='post' action='/unresolved-es-issues/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_unresolved_es_issues(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_unresolved_es_issues(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/unresolved-es-issues")
        self.store.audit(contract_id, "unresolved_es_issues", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/unresolved-es-issues")

    def unresolved_es_issues_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_unresolved_es_issues(entry_id)
        if not row:
            return error_page(["unresolved ES issue entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_unresolved_es_issues(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_unresolved_es_issues_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown unresolved ES issue action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/unresolved-es-issues")
        self.store.audit(row["contract_id"], f"unresolved_es_issues_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/unresolved-es-issues")

"""SEA/SH action plan compliance page (Appendix B(n)(iii))."""

from __future__ import annotations

from typing import Any

from ..store_fields import COMPLIANCE_FIELDS
from ..store_seash_compliance import seash_compliance_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import COMPLIANCE_CORRECT_FIELDS, compliance_entry_inputs

_entry_inputs = compliance_entry_inputs
_FIELDS = COMPLIANCE_FIELDS
_CORRECT_FIELDS = COMPLIANCE_CORRECT_FIELDS


class SeashComplianceMixin(PageHost):
    def seash_compliance_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_seash_compliance(contract_id)
        totals = self.store.seash_compliance_totals(contract_id)
        blocks = [self._seash_compliance_block(row) for row in rows]
        body = f"""
<h1>SEA/SH action plan compliance</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include, under compliance, the compliance
status of the SEA/SH prevention and response action plan:
a statement of compliance or a listing of the issues and
the actions taken (or to be taken) to reach compliance
(Appendix B(n)(iii)). Each record is one requirement in a
reporting period: the reference, reporting period and
requirement are recorded as typed. The status is explicit,
with no default: compliant, with the statement of compliance
as typed, or issues, with the listing of issues and actions
as typed and named as such against the clause, and fields
belonging to the other status are refused.
Source: World Bank SPD Small Works Appendix B(n)(iii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under compliance, the compliance
status of SEA and SH prevention and response action plan requirements: statement of
compliance or listing of issues and actions taken (or to
be taken) to reach compliance, Appendix B(n)(iii).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Compliant</th>
<th>Issues</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["compliant"]}</td>
<td class='num'>{totals["issues"]}</td></tr></table></div>
{"".join(blocks) or "<p>no SEA/SH action plan compliance records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/seash-compliance'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_entry_inputs()}
</div>
<button>Record compliance status</button></form></div>"""
        return page("SEA/SH action plan compliance", body)

    def _seash_compliance_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(seash_compliance_standing(row))}</strong></p>
<form method='post' action='/seash-compliance/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct compliance status</button></form>
<form method='post' action='/seash-compliance/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_seash_compliance(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_seash_compliance(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/seash-compliance")
        self.store.audit(contract_id, "seash_compliance", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/seash-compliance")

    def seash_compliance_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_seash_compliance(entry_id)
        if not row:
            return error_page(["SEA/SH action plan compliance entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_seash_compliance(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_seash_compliance_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown SEA/SH action plan compliance action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/seash-compliance")
        self.store.audit(row["contract_id"], f"seash_compliance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/seash-compliance")

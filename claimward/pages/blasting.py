"""Blasting page (Appendix B(m)(iv))."""

from __future__ import annotations

from typing import Any

from ..store_blasting import ENTRY_FIELDS, blasting_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _blasting_inputs() -> str:
    return """
<div><label>Number of blasts *</label>
<input name='blasts_count' required></div>
<div><label>Locations</label>
<input name='locations'></div>
<div><label>Status of implementation of blasting plan (including notices, evacuations) *</label>
<input name='plan_status' required></div>
<div><label>Off-site damage or complaints state *</label>
<select name='incidents_state' required>
<option value=''>choose</option>
<option value='occurred'>incidents occurred</option>
<option value='none'>none</option>
</select></div>
<div><label>Incidents of off-site damage or complaints</label>
<input name='incidents'></div>
<div><label>Cross-reference to other sections</label>
<input name='cross_reference'></div>"""


class BlastingMixin(PageHost):
    def blasting_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_blasting(contract_id)
        totals = self.store.blasting_totals(contract_id)
        blocks = [self._blasting_block(row) for row in rows]
        body = f"""
<h1>Blasting</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include, under environmental
mitigations and issues: blasting: the number of blasts
(and their locations), the status of implementation of
the blasting plan (including notices, evacuations, etc.),
and incidents of off-site damage or complaints (with
cross-reference to other sections as needed)
(Appendix B(m)(iv)). Each record is one reporting period:
the reference and reporting period are written exactly as
they are and nothing is invented. The number of blasts is
a whole number and zero is allowed; locations are
required above zero and must be empty at zero, and it is
named as no blasting in the period. The off-site
incidents state is explicit, with no default: occurred,
with the incidents and cross-reference to other sections
exactly as written; or none, with no text, and it is
named as no incidents of off-site damage or complaints
against the item.
Source: World Bank SPD Small Works Appendix B(m)(iv)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports give, under environmental mitigations
and issues, blasting: number of blasts (and locations),
status of implementation of blasting plan (including
notices, evacuations, etc.), incidents of off-site damage
or complaints (cross-reference other sections as needed),
Appendix B(m)(iv).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Blasts</th>
<th>Incidents occurred</th><th>None</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["blasts"]}</td>
<td class='num'>{totals["occurred"]}</td>
<td class='num'>{totals["none"]}</td></tr></table></div>
{"".join(blocks) or "<p>no blasting records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/blasting'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_blasting_inputs()}
</div>
<button>Record blasting</button></form></div>"""
        return page("Blasting", body)

    def _blasting_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(blasting_standing(row))}</strong></p>
<form method='post' action='/blasting/{row["id"]}/correct'>
<div class='grid'>
{_blasting_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct blasting</button></form>
<form method='post' action='/blasting/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_blasting(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_blasting(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/blasting")
        self.store.audit(contract_id, "blasting", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/blasting")

    def blasting_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_blasting(entry_id)
        if not row:
            return error_page(["blasting entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_blasting(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_blasting_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown blasting action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/blasting")
        self.store.audit(row["contract_id"], f"blasting_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/blasting")

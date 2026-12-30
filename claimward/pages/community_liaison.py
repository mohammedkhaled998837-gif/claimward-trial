"""Community liaison supervision page (Appendix B(j)(iii))."""

from __future__ import annotations

from typing import Any

from ..store_community_liaison import ENTRY_FIELDS, community_liaison_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _liaison_inputs() -> str:
    return """
<div><label>Community liaison person(s) *</label>
<input name='liaison_persons' required></div>
<div><label>Days worked *</label>
<input name='days_worked' required></div>
<div><label>Hours community center open *</label>
<input name='center_hours' required></div>
<div><label>Number of people met *</label>
<input name='people_met' required></div>
<div><label>Highlights of activities (issues raised) *</label>
<input name='highlights' required></div>
<div><label>Reports state *</label>
<select name='reports_state' required>
<option value=''>choose</option>
<option value='reported'>reported</option>
<option value='not_reported'>not yet recorded</option>
</select></div>
<div><label>Reports to environmental and/or social specialist/construction/site management</label>
<input name='reports'></div>"""


class CommunityLiaisonMixin(PageHost):
    def community_liaison_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_community_liaison(contract_id)
        totals = self.store.community_liaison_totals(contract_id)
        blocks = [self._community_liaison_block(row) for row in rows]
        body = f"""
<h1>Community liaison supervision</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>For environmental and social supervision, progress reports
include the community liaison person(s): days worked (hours
the community center is open), number of people met,
highlights of activities (issues raised, etc.), and reports
to the environmental and/or social specialist or
construction/site management (Appendix B(j)(iii)). Each
record is one reporting period: the reference, reporting
period and liaison person(s) are written as they are and
nothing is invented. Days worked, center hours and people
met are whole numbers as written (zero is allowed, negative
and non-whole values are refused by name, and no relationship
between them is invented). Highlights are recorded as
written. Reports state is explicit with no default: reported,
with the reports as written; or not yet recorded, with no
reports text, named not yet recorded against the clause, and
as the clause states no period, no period is invented.
Source: World Bank SPD Small Works September 2025 Appendix B(j)(iii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Days worked</th>
<th>Center hours</th><th>People met</th>
<th>Reported</th><th>Not yet</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["days_worked"]}</td>
<td class='num'>{totals["center_hours"]}</td>
<td class='num'>{totals["people_met"]}</td>
<td class='num'>{totals["reported"]}</td>
<td class='num'>{totals["not_reported"]}</td></tr></table></div>
{"".join(blocks) or "<p>no community liaison records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/community-liaison'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_liaison_inputs()}
</div>
<button>Record community liaison</button></form></div>"""
        return page("Community liaison supervision", body)

    def _community_liaison_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Community liaison person(s): {esc(row["liaison_persons"])}<br>
Highlights: {esc(row["highlights"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(community_liaison_standing(row))}</strong></p>
<form method='post' action='/community-liaison/{row["id"]}/correct'>
<div class='grid'>
{_liaison_inputs()}
<div><label>Correction reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct liaison</button></form>
<form method='post' action='/community-liaison/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_community_liaison(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_community_liaison(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/community-liaison")
        self.store.audit(contract_id, "community_liaison", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/community-liaison")

    def community_liaison_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_community_liaison(entry_id)
        if not row:
            return error_page(["community liaison entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_community_liaison(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_community_liaison_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown community liaison action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/community-liaison")
        self.store.audit(row["contract_id"], f"community_liaison_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/community-liaison")

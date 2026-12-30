"""Area permits and consents register page (SPD Appendix B(d)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_area_permits import ENTRY_FIELDS, area_permit_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_ISSUED_FIELDS = ENTRY_FIELDS[5:]


def _issued_inputs() -> str:
    return """
<div><label>Issued state *</label>
<select name='issued_state' required>
<option value=''>choose</option>
<option value='issued'>permit issued</option>
<option value='not_issued'>not issued</option>
</select></div>
<div><label>Issued date</label>
<input name='issued_date' type='date'></div>
<div><label>Submitted to resident engineer</label>
<input name='submitted_date' type='date'></div>
<div><label>Actions to follow up</label>
<input name='follow_up'></div>"""


class AreaPermitsMixin(PageHost):
    def area_permits_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_area_permits(contract_id)
        totals = self.store.area_permit_totals(contract_id)
        blocks = [self._area_permit_block(row) for row in rows]
        body = f"""
<h1>Area permits and consents</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports list the areas and facilities that need
permits (quarries, asphalt plants and concrete plants), the
dates of application and of issue (and the actions to follow
up if not issued), the dates submitted to the resident
engineer, and the status of the area (Appendix B(d)(ii)).
Each record is one area permit: the area, the permit
required, the application date and the area status are
written as they are, and nothing is invented. The issued
state is explicit with no default: issued, with its issued
date, which is not before the application, and its date
submitted to the resident engineer if it was submitted, and
if the field is empty it is named as not yet submitted and
no date is invented; or not yet issued, with the actions to
follow up and with no issued or submitted dates at all.
Source: World Bank SPD Small Works Appendix B(d)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Progress reports list areas/facilities with permits required,
dates of application, dates issued — actions to follow up if
not issued — dates submitted to the resident engineer and the
status of the area, Appendix B(d)(ii).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Issued</th>
<th>Not issued</th><th>Submitted</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["issued"]}</td>
<td class='num'>{totals["not_issued"]}</td>
<td class='num'>{totals["submitted"]}</td></tr></table></div>
{"".join(blocks) or "<p>no area permits recorded yet.</p>"}
<div class='card'><h2>New area permit</h2>
<form method='post' action='/contracts/{contract_id}/area-permits'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Area/facility *</label>
<input name='area' required></div>
<div><label>Permit required *</label>
<input name='permit_required' required></div>
<div><label>Application date *</label>
<input name='application_date' type='date' required></div>
<div><label>Area status *</label>
<input name='area_status' required></div>
{_issued_inputs()}
</div>
<button>Record area permit</button></form></div>"""
        return page("Area permits and consents", body)

    def _area_permit_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["area"])}</h2>
<p>Permit: {esc(row["permit_required"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(area_permit_standing(row))}</strong></p>
<form method='post' action='/area-permits/{row["id"]}/correct'>
<div class='grid'>
{_issued_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct issued state</button></form>
<form method='post' action='/area-permits/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_area_permit(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_area_permit(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/area-permits")
        self.store.audit(contract_id, "area_permits", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/area-permits")

    def area_permit_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_area_permit(entry_id)
        if not row:
            return error_page(["area permit entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_ISSUED_FIELDS, "reason")}
                self.store.correct_area_permit(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_area_permit_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown area permit action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/area-permits")
        self.store.audit(row["contract_id"], f"area_permits_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/area-permits")

"""Landowner agreements register page (SPD Appendix B(d)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_landowner_agreements import ENTRY_FIELDS, landowner_agreement_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_AGREEMENT_FIELDS = ENTRY_FIELDS[3:]


def _agreement_inputs() -> str:
    return """
<div><label>Agreement state</label>
<select name='agreement_state'>
<option value=''>choose</option>
<option value='agreement_made'>agreement made</option>
<option value='not_yet'>not yet made</option>
</select></div>
<div><label>Agreement date</label>
<input name='agreement_date' type='date'></div>
<div><label>Submitted to resident engineer</label>
<input name='submitted_date' type='date'></div>"""


class LandownerAgreementsMixin(PageHost):
    def landowner_agreements_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_landowner_agreements(contract_id)
        totals = self.store.landowner_agreement_totals(contract_id)
        blocks = [self._landowner_agreement_block(row) for row in rows]
        body = f"""
<h1>Landowner agreements</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports list the areas needing landowner agreements
(borrow and spoil areas and camp sites), the dates of the
agreements, and the dates they were submitted to the resident
engineer or equivalent (Appendix B(d)(ii)). Each entry is one
area: the reference, the area and its kind are written as they
are and nothing is invented. The agreement state is explicit
with no default: made, with its date and an optional date
submitted to the resident engineer — a blank is named not yet
submitted and no date is invented, and submission before the
agreement is refused; or not yet made, with no dates at all and
named landowner agreement not yet made, and the appendix stated
no period so no period is invented.
Source: World Bank SPD Small Works Appendix B(d)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Areas with landowner agreements required — borrow and
spoil areas, camp sites — dates of agreements, dates
submitted to resident engineer, Appendix B(d)(ii).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Agreement made</th>
<th>Not yet</th><th>Submitted</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["agreement_made"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["submitted"]}</td></tr></table></div>
{"".join(blocks) or "<p>no landowner agreements recorded yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/landowner-agreements'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Area *</label><input name='area' required></div>
<div><label>Area kind *</label><input name='area_kind' required></div>
{_agreement_inputs()}
</div>
<button>Record entry</button></form></div>"""
        return page("Landowner agreements", body)

    def _landowner_agreement_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["area"])}</h2>
<p>Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(landowner_agreement_standing(row))}</strong></p>
<form method='post' action='/landowner-agreements/{row["id"]}/correct'>
<div class='grid'>
{_agreement_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct agreement state</button></form>
<form method='post' action='/landowner-agreements/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_landowner_agreement(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_landowner_agreement(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/landowner-agreements")
        self.store.audit(contract_id, "landowner_agreements", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/landowner-agreements")

    def landowner_agreement_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_landowner_agreement(entry_id)
        if not row:
            return error_page(["landowner agreement entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_AGREEMENT_FIELDS, "reason")}
                self.store.correct_landowner_agreement(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_landowner_agreement_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown landowner agreement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/landowner-agreements")
        self.store.audit(row["contract_id"], f"landowner_agreements_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/landowner-agreements")

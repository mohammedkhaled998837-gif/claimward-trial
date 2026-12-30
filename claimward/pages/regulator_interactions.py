"""Regulator interactions register page (SPD Appendix B(c))."""

from __future__ import annotations

from typing import Any

from ..store_regulator_interactions import ENTRY_FIELDS, regulator_interaction_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_OUTCOME_FIELDS = (
    "outcome_state",
    "outcome",
)


def _outcome_inputs() -> str:
    return """
<div><label>Outcome state</label>
<select name='outcome_state'>
<option value=''>choose</option>
<option value='recorded'>outcome recorded</option>
<option value='not_yet'>outcome not yet</option>
</select></div>
<div><label>Outcome</label>
<input name='outcome'></div>"""


class RegulatorInteractionsMixin(PageHost):
    def regulator_interactions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_regulator_interactions(contract_id)
        totals = self.store.regulator_interaction_totals(contract_id)
        blocks = [self._regulator_interaction_block(row) for row in rows]
        body = f"""
<h1>Regulator interactions</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include interactions with regulators:
identify the agency, dates, subjects and outcomes, and if
there are no interactions, report the negative (Appendix B(c)
— report the negative if none). Each record is one reporting
period: the reference and reporting period are written as
they are and nothing is invented. The interaction state is
explicit with no default: an interaction with its agency,
date and subject and an explicit outcome state — recorded,
with its outcome as typed, or no outcome yet, named as
awaiting the outcome, and the appendix stated no period so
no period is invented; or a negative, with no agency, date,
subject or outcome fields at all, named as the reported
negative for the period as the appendix requires.
Source: World Bank SPD Small Works Appendix B(c)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Interactions</th>
<th>Negative</th><th>Outcome recorded</th>
<th>Awaiting outcome</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["interactions"]}</td>
<td class='num'>{totals["negative"]}</td>
<td class='num'>{totals["outcome_recorded"]}</td>
<td class='num'>{totals["awaiting_outcome"]}</td></tr></table></div>
{"".join(blocks) or "<p>no regulator interactions recorded yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/regulator-interactions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
<div><label>Interaction state *</label>
<select name='interaction_state' required>
<option value=''>choose</option>
<option value='interaction'>interaction</option>
<option value='negative'>negative, none</option>
</select></div>
<div><label>Agency</label><input name='agency'></div>
<div><label>Interaction date</label>
<input name='interaction_date' type='date'></div>
<div><label>Subject</label><input name='subject'></div>
{_outcome_inputs()}
</div>
<button>Record entry</button></form></div>"""
        return page("Regulator interactions", body)

    def _regulator_interaction_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(regulator_interaction_standing(row))}</strong></p>
<form method='post' action='/regulator-interactions/{row["id"]}/correct'>
<div class='grid'>
{_outcome_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct outcome state</button></form>
<form method='post' action='/regulator-interactions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_regulator_interaction(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_regulator_interaction(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/regulator-interactions")
        self.store.audit(contract_id, "regulator_interactions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/regulator-interactions")

    def regulator_interaction_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_regulator_interaction(entry_id)
        if not row:
            return error_page(["regulator interaction entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_OUTCOME_FIELDS, "reason")}
                self.store.correct_regulator_interaction(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_regulator_interaction_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown regulator interaction action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/regulator-interactions")
        self.store.audit(row["contract_id"], f"regulator_interactions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/regulator-interactions")

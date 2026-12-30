"""Completion certificate request register page (SPD GCC 57.1)."""

from __future__ import annotations

from typing import Any

from ..store_completion_requests import ENTRY_FIELDS, completion_requests_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_DECISION_FIELDS = ENTRY_FIELDS[3:]


def _decision_inputs() -> str:
    return """
<div><label>Decision state *</label>
<select name='decision_state' required>
<option value=''>choose</option>
<option value='issued'>issued</option>
<option value='not_yet'>not yet issued</option>
</select></div>
<div><label>Certificate reference</label>
<input name='certificate_reference'></div>
<div><label>Certificate date</label>
<input name='certificate_date' type='date'></div>"""


class CompletionRequestsMixin(PageHost):
    def completion_requests_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_completion_requests(contract_id)
        totals = self.store.completion_requests_totals(contract_id)
        blocks = [self._completion_requests_block(row) for row in rows]
        body = f"""
<h1>Completion certificate requests</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor requests the Project Manager to issue a
Certificate of Completion of the Works (GCC 57.1), and the Project
Manager issues it when the Project Manager decides that all
the Works are complete. The scope and request date are
written as they are, and the decision state is explicit with
no default (issued, with the certificate reference and its
date not before the request date and the number of days from
the request calculated, or not yet issued, named as awaiting
the Project Manager's decision that all the Works are
complete, with no period invented because the clause states
no period). Correction of the decision state and cancellation
and restoration are with a reason, and the history is kept.
Source: World Bank SPD Small Works GCC 57.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Issued</th>
<th>Not yet issued</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["issued"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no requests yet.</p>"}
<div class='card'><h2>New request</h2>
<form method='post' action='/contracts/{contract_id}/completion-requests'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Scope *</label>
<input name='scope' required></div>
<div><label>Request date *</label>
<input name='request_date' type='date' required></div>
{_decision_inputs()}
</div>
<button>Record request</button></form></div>"""
        return page("Completion certificate requests", body)

    def _completion_requests_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["scope"])}</h2>
<p>Requested: {esc(row["request_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(completion_requests_standing(row))}</strong></p>
<form method='post' action='/completion-requests/{row["id"]}/correct'>
<div class='grid'>
{_decision_inputs()}
<div><label>Correction reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct decision</button></form>
<form method='post' action='/completion-requests/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_completion_requests(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_completion_requests(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/completion-requests")
        self.store.audit(contract_id, "completion_requests", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/completion-requests")

    def completion_requests_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_completion_requests(entry_id)
        if not row:
            return error_page(["completion request entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_DECISION_FIELDS, "reason")}
                self.store.correct_completion_requests(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_completion_requests_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown completion requests action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/completion-requests")
        self.store.audit(row["contract_id"], f"completion_requests_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/completion-requests")

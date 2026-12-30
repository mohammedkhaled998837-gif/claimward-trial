"""Stakeholder engagement register page (SPD GCC 26.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_stakeholders import ENTRY_FIELDS, KINDS, REQUESTERS, STAKEHOLDERS, stakeholder_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class StakeholdersMixin(PageHost):
    def stakeholders_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "stakeholders", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_stakeholder_requests(contract_id)
        totals = self.store.stakeholder_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge awaiting and overdue; "
                "without one, requested and due dates are named with "
                "no day-count judgement.</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        blocks = [self._stakeholder_block(row, as_of) for row in rows]
        body = f"""
<h1>Stakeholder engagement</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor provides the contract-related information
that the Employer and/or the Project Manager may reasonably
request in order to conduct engagements with stakeholders,
who are the individuals or groups affected or likely to be
affected by the Contract and who may have an interest in it;
the Contractor may also participate directly in those
engagements as the Employer and/or the Project Manager may
reasonably request (GCC 26.1). Record each request here with
its kind, who requested it and the explicitly chosen
stakeholder group, and the requested date and the due date
as they are written in the request — the program invents no
date — and then the fulfilment when it happens; fulfilment
after the due date is a recorded fact, named with its days
late, and is not refused.
Source: World Bank SPD Small Works GCC 26.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/stakeholders'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Information requests</th>
<th>Participations</th><th>Fulfilled</th>
<th>Fulfilled late</th><th>Awaiting</th>
<th>Overdue</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["information_requests"]}</td>
<td class='num'>{totals["participations"]}</td>
<td class='num'>{totals["fulfilled"]}</td>
<td class='num'>{totals["fulfilled_late"]}</td>
<td class='num'>{totals["awaiting"]}</td>
<td class='num'>{totals["overdue"]}</td></tr></table></div>
{"".join(blocks) or "<p>no stakeholder requests yet.</p>"}
<div class='card'><h2>New stakeholder request</h2>
<form method='post' action='/contracts/{contract_id}/stakeholders'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='information_request'>information to provide</option>
<option value='participation'>direct participation</option>
</select></div>
<div><label>Requested by *</label>
<select name='requester' required>
<option value=''>choose</option>
<option value='employer'>Employer</option>
<option value='project_manager'>Project Manager</option>
</select></div>
<div><label>Stakeholder *</label>
<select name='stakeholder' required>
<option value=''>choose</option>
<option value='affected'>affected or likely affected</option>
<option value='interested'>may have an interest</option>
</select></div>
<div><label>Party *</label><input name='party' required></div>
<div><label>Requested *</label>
<input name='requested_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Due *</label>
<input name='due_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record request</button></form></div>"""
        return page("Stakeholder engagement", body)

    def _stakeholder_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = stakeholder_standing(row, as_of)
        forms = []
        if row["fulfilled_date"]:
            fact = f"Fulfilled: {esc(row['fulfilled_date'])}"
            forms.append(f"""
<form method='post' action='/stakeholders/{row["id"]}/withdraw-fulfilment'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw fulfilment</button></form>""")
        else:
            fact = "not fulfilled yet"
            forms.append(f"""
<form method='post' action='/stakeholders/{row["id"]}/fulfil'>
<label>Fulfilled *</label>
<input name='fulfilled_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record fulfilment</button></form>""")
        forms.append(f"""
<form method='post' action='/stakeholders/{row["id"]}/correct'>
<div class='grid'>
<div><label>Party *</label><input name='party' value='{esc(row["party"])}' required></div>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct party &amp; description</button></form>""")
        return f"""
<div class='card'><h2>Stakeholder request {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(REQUESTERS[row["requester"]])} |
{esc(STAKEHOLDERS[row["stakeholder"]])} | {esc(row["party"])}<br>
Requested: {esc(row["requested_date"])} |
Due: {esc(row["due_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
{fact}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("stakeholders", row, forms, "Cancel entry", "Restore entry")}"""

    def create_stakeholder_request(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_stakeholder_request(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/stakeholders")
        self.store.audit(contract_id, "stakeholder_request", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/stakeholders")

    def stakeholder_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_stakeholder_request(entry_id)
        if not row:
            return error_page(["stakeholder entry not found"], status=404)
        try:
            if action == "fulfil":
                self.store.fulfil_stakeholder_request(entry_id, {"fulfilled_date": _first(form, "fulfilled_date")})
            elif action == "withdraw-fulfilment":
                self.store.withdraw_stakeholder_fulfilment(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("party", "description", "reason")}
                self.store.correct_stakeholder_request(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_stakeholder_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown stakeholder action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/stakeholders")
        self.store.audit(row["contract_id"], f"stakeholder_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/stakeholders")

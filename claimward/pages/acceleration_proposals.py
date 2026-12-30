"""Acceleration proposals register page (SPD GCC 32.1-32.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_acceleration_proposals import ENTRY_FIELDS, acceleration_proposals_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[6:]


def _decision_inputs() -> str:
    return """
<div><label>Decision state *</label>
<select name='decision_state' required>
<option value=''>choose</option>
<option value='accepted'>accepted</option>
<option value='not_accepted'>not accepted</option>
<option value='not_yet'>not yet decided</option>
</select></div>
<div><label>Decision date</label>
<input name='decision_date' type='date'></div>
<div><label>Decision reference</label>
<input name='decision_reference'></div>
<div><label>Variation reference</label>
<input name='variation_reference'></div>"""


class AccelerationProposalsMixin(PageHost):
    def acceleration_proposals_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_acceleration_proposals(contract_id)
        totals = self.store.acceleration_proposals_totals(contract_id)
        blocks = [self._acceleration_proposals_block(row) for row in rows]

        def money(by_currency: dict[str, Decimal]) -> str:
            return "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}" for currency, amount in sorted(by_currency.items())
            )

        body = f"""
<h1>Acceleration proposals</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>When the Employer wants the Contractor to finish before the
Intended Completion Date, the Project Manager asks the Contractor
for priced proposals for the necessary acceleration; and if the
Employer accepts them, the Intended Completion Date is adjusted
and confirmed by both parties. Each record is one priced proposal:
the reference and scope as written, the proposal date, the priced
amount as a Decimal in a named currency, with no amount or currency
invented, and the proposed earlier finish date, which is not before
the proposal date. The decision state is explicit, with no default:
accepted, with an acceptance date not before the proposal, its
reference, and the reference of the Variation it is treated as, and
it is called incorporated in the Contract Price and treated as a
Variation; or not accepted, with a date and a reference and without
a variation reference; or not yet decided, with no fields filled in,
and it is called awaiting the Employer's acceptance, and the clause
gives no period for the decision and no period is invented. Totals
are kept for each currency separately and are not mixed.
Source: World Bank SPD Small Works GCC 32.1-32.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(If the Contractor's priced proposals for an acceleration are
accepted by the Employer, they are incorporated in the Contract
Price and treated as a Variation, GCC 32.2.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Accepted</th>
<th>Not accepted</th><th>Not yet decided</th>
<th>Proposed by currency</th>
<th>Incorporated by currency</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["accepted"]}</td>
<td class='num'>{totals["not_accepted"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td>{money(totals["proposed_by_currency"]) or "—"}</td>
<td>{money(totals["incorporated_by_currency"]) or "—"}</td></tr></table></div>
{"".join(blocks) or "<p>no acceleration proposals yet.</p>"}
<div class='card'><h2>New proposal</h2>
<form method='post' action='/contracts/{contract_id}/acceleration-proposals'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Scope *</label><input name='scope' required></div>
<div><label>Proposal date *</label>
<input name='proposal_date' type='date' required></div>
<div><label>Priced amount *</label>
<input name='priced_amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Proposed earlier finish *</label>
<input name='target_date' type='date' required></div>
{_decision_inputs()}
</div>
<button>Record proposal</button></form></div>"""
        return page("Acceleration proposals", body)

    def _acceleration_proposals_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        priced = f"{row['currency']} {format(Decimal(row['priced_amount']), 'f')}"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["scope"])}</h2>
<p>Priced: {esc(priced)}<br>
Proposed on: {esc(row["proposal_date"])}<br>
Proposed earlier finish: {esc(row["target_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(acceleration_proposals_standing(row))}</strong></p>
<form method='post' action='/acceleration-proposals/{row["id"]}/correct'>
<div class='grid'>
{_decision_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct decision</button></form>
<form method='post' action='/acceleration-proposals/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_acceleration_proposals(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_acceleration_proposals(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/acceleration-proposals")
        self.store.audit(contract_id, "acceleration_proposals", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/acceleration-proposals")

    def acceleration_proposals_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_acceleration_proposals(entry_id)
        if not row:
            return error_page(["acceleration proposal entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_acceleration_proposals(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_acceleration_proposals_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown acceleration proposal action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/acceleration-proposals")
        self.store.audit(row["contract_id"], f"acceleration_proposals_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/acceleration-proposals")

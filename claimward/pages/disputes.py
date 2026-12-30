"""Dispute procedure register page (SPD GCC 24.1-24.4)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_disputes import ENTRY_FIELDS, GROUNDS, OUTCOMES, PARTIES, dispute_cost, dispute_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_RECORD_ACTIONS = {
    "refer": ("record_dispute_referral", ("referral_date",)),
    "decide": ("record_dispute_decision", ("decision_date", "outcome", "summary")),
    "arbitrate": ("record_dispute_arbitration", ("party", "arbitration_date", "institution")),
    "cost": ("record_dispute_cost", ("hours", "hourly_rate", "expenses", "currency")),
}

_WITHDRAW_ACTIONS = {
    "withdraw-referral": "referral",
    "withdraw-decision": "decision",
    "withdraw-arbitration": "arbitration",
    "withdraw-cost": "cost",
}


class DisputesMixin(PageHost):
    def disputes_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(self.store, contract_id, query, "disputes", parse=True)
        if error is not None:
            return error
        rows = self.store.list_disputes(contract_id)
        totals = self.store.dispute_totals(contract_id)
        costs = self.store.dispute_cost_totals(contract_id)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge overdue and "
                "finality; without one, deadlines are named with no "
                "overdue day count.</p>"
            )
        else:
            as_of_note = f"<p>Judged at {as_of.isoformat()}.</p>"
        cost_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{bucket['total']}</td>"
            f"<td class='num'>{bucket['each_half']}</td></tr>"
            for currency, bucket in sorted(costs.items())
        )
        blocks = []
        for row in rows:
            blocks.append(self._dispute_block(row, as_of))
        body = f"""
<h1>Procedure for disputes</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If the Contractor believes a Project Manager decision is
outside the PM's authority or was wrongly taken, the decision
is referred to the Adjudicator within 14 days of notification
of the PM's decision (GCC 24.1), and the Adjudicator decides
in writing within 28 days of receiving notification of the
dispute (GCC 24.2). The Adjudicator is paid hourly at the PCC
rate plus reimbursable expenses, and the cost is divided
equally between the Employer and the Contractor whatever the
decision; either party may refer the Adjudicator's decision
to arbitration within 28 days, and if neither does, the
decision is final and binds both parties (GCC 24.3), with
arbitration at
the institution and place named in the PCC (GCC 24.4). Record
each dispute here with its explicitly chosen ground, then the
referral, decision, arbitration and cost as they happen; a
late step is named with its days of delay as a recorded fact,
not refused.
Source: World Bank SPD Small Works GCC 24.1–24.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/disputes'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Not referred</th>
<th>Awaiting decision</th><th>Decided</th>
<th>In arbitration</th><th>Late referral</th>
<th>Late decision</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["not_referred"]}</td>
<td class='num'>{totals["awaiting_decision"]}</td>
<td class='num'>{totals["decided"]}</td>
<td class='num'>{totals["in_arbitration"]}</td>
<td class='num'>{totals["late_referral"]}</td>
<td class='num'>{totals["late_decision"]}</td></tr></table>
<table><tr><th>Cost currency</th>
<th>Total</th><th>Each party half</th></tr>
{cost_rows or "<tr><td colspan='3'>No cost recorded yet.</td></tr>"}
</table></div>
{"".join(blocks) or "<p>No disputes yet.</p>"}
<div class='card'><h2>New dispute</h2>
<form method='post' action='/contracts/{contract_id}/disputes'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>PM decision reference *</label>
<input name='pm_decision_reference' required></div>
<div><label>PM decision notified *</label>
<input name='pm_decision_notified_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Ground *</label>
<select name='ground' required>
<option value=''>Choose</option>
<option value='outside_authority'>Outside the PM's authority</option>
<option value='wrongly_taken'>Wrongly taken</option>
</select></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record dispute</button></form></div>"""
        return page("Procedure for disputes", body)

    def _dispute_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = dispute_standing(row, as_of)
        facts = []
        forms = []
        if row["referral_date"]:
            facts.append(f"Referred to the Adjudicator: {esc(row['referral_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-referral", "Withdraw referral"))
        else:
            facts.append("Not referred to the Adjudicator yet")
            forms.append(f"""
<form method='post' action='/disputes/{row["id"]}/refer'>
<label>Referral date *</label>
<input name='referral_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record referral</button></form>""")
        if row["decision_date"]:
            facts.append(
                f"Adjudicator decision: {esc(row['decision_date'])} "
                f"({esc(OUTCOMES[row['outcome']])}) — {esc(row['summary'])}"
            )
            forms.append(self._withdraw_form(row, "withdraw-decision", "Withdraw decision"))
        else:
            facts.append("No Adjudicator decision yet")
            forms.append(f"""
<form method='post' action='/disputes/{row["id"]}/decide'>
<div class='grid'>
<div><label>Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Outcome *</label>
<select name='outcome' required>
<option value=''>Choose</option>
<option value='pm_decision_upheld'>PM decision upheld</option>
<option value='pm_decision_overturned'>PM decision overturned</option>
<option value='other'>Other outcome</option>
</select></div>
</div>
<label>Written decision summary *</label>
<textarea name='summary' rows='2' required></textarea>
<button class='secondary'>Record decision</button></form>""")
        if row["arbitration_date"]:
            facts.append(
                f"Referred to arbitration: {esc(row['arbitration_date'])} "
                f"by {esc(PARTIES[row['arbitration_party']])} "
                f"at {esc(row['arbitration_institution'])}"
            )
            forms.append(self._withdraw_form(row, "withdraw-arbitration", "Withdraw arbitration"))
        else:
            facts.append("No arbitration referral yet")
            forms.append(f"""
<form method='post' action='/disputes/{row["id"]}/arbitrate'>
<div class='grid'>
<div><label>Referring party *</label>
<select name='party' required>
<option value=''>Choose</option>
<option value='employer'>Employer</option>
<option value='contractor'>Contractor</option>
</select></div>
<div><label>Arbitration referral date *</label>
<input name='arbitration_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Institution &amp; place (PCC) *</label>
<input name='institution' required></div>
</div>
<button class='secondary'>Record arbitration referral</button></form>""")
        cost = dispute_cost(row)
        if cost is not None:
            total, half = cost
            facts.append(
                f"Adjudicator cost: {esc(row['cost_hours'])} h × "
                f"{esc(row['cost_hourly_rate'])} + {esc(row['cost_expenses'])} "
                f"expenses = {total} {esc(row['cost_currency'])}, "
                f"each party half {half} {esc(row['cost_currency'])}"
            )
            forms.append(self._withdraw_form(row, "withdraw-cost", "Withdraw cost"))
        else:
            facts.append("No Adjudicator cost recorded yet")
            forms.append(f"""
<form method='post' action='/disputes/{row["id"]}/cost'>
<div class='grid'>
<div><label>Hours *</label><input name='hours' required></div>
<div><label>Hourly rate (PCC) *</label>
<input name='hourly_rate' required></div>
<div><label>Expenses (write 0 if none) *</label>
<input name='expenses' required></div>
<div><label>Currency *</label><input name='currency' required></div>
</div>
<button class='secondary'>Record cost</button></form>""")
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel dispute" if action_name == "cancel" else "Restore dispute"
        return f"""
<div class='card'><h2>Dispute {esc(row["reference"])}</h2>
<p>PM decision {esc(row["pm_decision_reference"])} |
Notified: {esc(row["pm_decision_notified_date"])} |
{esc(GROUNDS[row["ground"]])} |
Status: <strong>{esc(row["status"])}</strong><br>
{esc(row["description"])}<br>
{"<br>".join(facts)}<br>
Standing: <strong>{esc(standing)}</strong></p>
{"".join(forms)}
<form method='post' action='/disputes/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return f"""
<form method='post' action='/disputes/{row["id"]}/{action}'>
<input name='reason' placeholder='Withdrawal reason' required>
<button class='secondary'>{label}</button></form>"""

    def create_dispute(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_dispute(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/disputes")
        self.store.audit(contract_id, "dispute", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/disputes")

    def dispute_action(self, dispute_id: int, form: Form, action: str) -> Response:
        row = self.store.get_dispute(dispute_id)
        if not row:
            return error_page(["dispute not found"], status=404)
        try:
            if action in _RECORD_ACTIONS:
                method, keys = _RECORD_ACTIONS[action]
                fields = {k: _first(form, k) for k in keys}
                getattr(self.store, method)(dispute_id, fields)
            elif action in _WITHDRAW_ACTIONS:
                self.store.withdraw_dispute_fact(dispute_id, _WITHDRAW_ACTIONS[action], _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_dispute_status(dispute_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown dispute action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/disputes")
        self.store.audit(row["contract_id"], f"dispute_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/disputes")

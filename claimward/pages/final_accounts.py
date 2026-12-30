"""Final account submissions register page (SPD GCC 59.1)."""

from __future__ import annotations

from typing import Any

from ..store_final_accounts import RESPONSE_STATES, final_account_standing, response_deadline
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "submitted_date",
    "dlp_end_date",
    "claimed_amount",
    "currency",
    "response_state",
    "response_date",
    "dlc_reference",
    "final_amount",
    "schedule_reference",
    "schedule_scope",
    "resubmitted_date",
    "payment_certificate_reference",
)

_CORRECT_FIELDS = _FIELDS[5:] + ("reason",)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _response_inputs() -> str:
    return f"""
<div><label>Response state *</label>
<select name='response_state' required>
<option value=''>Choose</option>{_options(RESPONSE_STATES)}
</select></div>
<div><label>Response date</label>
<input name='response_date' type='date'></div>
<div><label>Defects Liability Certificate reference</label>
<input name='dlc_reference'></div>
<div><label>Final amount</label>
<input name='final_amount'></div>
<div><label>Schedule reference</label>
<input name='schedule_reference'></div>
<div><label>Schedule scope</label>
<input name='schedule_scope'></div>
<div><label>Resubmitted date</label>
<input name='resubmitted_date' type='date'></div>
<div><label>Payment certificate reference</label>
<input name='payment_certificate_reference'></div>"""


class FinalAccountsMixin(PageHost):
    def final_accounts_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_final_accounts(contract_id)
        totals = self.store.final_account_totals(contract_id)
        blocks = [self._account_block(row) for row in rows]
        claimed = "; ".join(
            f"{esc(currency)} {esc(str(amount))}" for currency, amount in sorted(totals["claimed_by_currency"].items())
        )
        final = "; ".join(
            f"{esc(currency)} {esc(str(amount))}" for currency, amount in sorted(totals["final_by_currency"].items())
        )
        body = f"""
<h1>Final account submissions</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor supplies the Project Manager with a detailed
account of the total amount he considers payable under the
Contract before the end of the Defects Liability Period. The
Project Manager issues a Defects Liability Certificate and
certifies any final payment due within 56 days of receiving
the Contractor's account if the account is correct and
complete; otherwise he issues within 56 days a schedule
specifying the scope of the corrections or additions
necessary. If the final account is still unsatisfactory after
resubmission, the Project Manager decides the amount payable
and issues a payment certificate (GCC 59.1). The response
state is chosen explicitly with no default, and submission
after the end of the period and response after the 56-day
deadline are named against the clause with the exact days.
Source: World Bank SPD Small Works GCC 59.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Awaiting</th>
<th>Certified</th><th>Corrections</th>
<th>PM decided</th>
<th>Submitted late</th>
<th>Response late</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["awaiting"]}</td>
<td class='num'>{totals["certified"]}</td>
<td class='num'>{totals["corrections_schedule"]}</td>
<td class='num'>{totals["pm_decided"]}</td>
<td class='num'>{totals["submitted_late"]}</td>
<td class='num'>{totals["response_late"]}</td></tr></table>
<p>Claimed by currency: {claimed or "—"}<br>
Final by currency: {final or "—"}</p></div>
{"".join(blocks) or "<p>No final account submissions yet.</p>"}
<div class='card'><h2>New final account submission</h2>
<form method='post' action='/contracts/{contract_id}/final-accounts'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Submitted date *</label>
<input name='submitted_date' type='date' required></div>
<div><label>Defects Liability Period end *</label>
<input name='dlp_end_date' type='date' required></div>
<div><label>Claimed total *</label>
<input name='claimed_amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
{_response_inputs()}
</div>
<button>Record submission</button></form></div>"""
        return page("Final account submissions", body)

    def _account_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Submitted: {esc(row["submitted_date"])} — Defects Liability
Period end: {esc(row["dlp_end_date"])}<br>
Claimed: {esc(row["claimed_amount"])}
{esc(row["currency"])}<br>
Response deadline (56 days):
{esc(response_deadline(row["submitted_date"]))}<br>
Response:
{esc(RESPONSE_STATES.get(row["response_state"], row["response_state"]))}
{esc(row["response_date"])}<br>
Defects Liability Certificate:
{esc(row["dlc_reference"])}<br>
Final amount: {esc(row["final_amount"])}
{esc(row["currency"])}<br>
Schedule: {esc(row["schedule_reference"])}
— {esc(row["schedule_scope"])}<br>
Resubmitted: {esc(row["resubmitted_date"])} —
Payment certificate:
{esc(row["payment_certificate_reference"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(final_account_standing(row))}</strong></p>
<form method='post' action='/final-accounts/{row["id"]}/correct'>
<div class='grid'>
{_response_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct response state</button></form>
<form method='post' action='/final-accounts/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_final_account(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_final_account(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/final-accounts")
        self.store.audit(contract_id, "final_account", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/final-accounts")

    def final_account_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_final_account(entry_id)
        if not row:
            return error_page(["final account entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_final_account(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_final_account_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown final account action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/final-accounts")
        self.store.audit(row["contract_id"], f"final_account_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/final-accounts")

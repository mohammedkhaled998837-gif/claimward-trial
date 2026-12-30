"""Beneficial ownership disclosure page (SPD Section X)."""

from __future__ import annotations

from typing import Any

from ..store_beneficial_ownership import _COLUMNS, beneficial_ownership_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = _COLUMNS
_FIELDS = ("reference", *_METRIC_FIELDS)


def _yes_no(name: str, label: str) -> str:
    return f"""
<div><label>{label}</label>
<select name='{name}'>
<option value=''>choose</option>
<option value='yes'>yes</option>
<option value='no'>no</option>
</select></div>"""


def _metric_inputs() -> str:
    return f"""
<div><label>Bidder / JV member *</label>
<input name='bidder' required></div>
<div><label>Submitted on *</label>
<input name='submitted_on' required></div>
<div><label>Option *</label>
<select name='option' required>
<option value=''>choose</option>
<option value='owners_provided'>(i) owners provided</option>
<option value='no_beneficial_owner'>(ii) no beneficial owner</option>
<option value='unable_to_identify'>(iii) unable to identify</option>
</select></div>
<div><label>Owner identity (full name, nationality, country of residence)</label>
<input name='owner_identity'></div>
{_yes_no("shares_25", "Shares 25%+")}
{_yes_no("voting_25", "Voting rights 25%+")}
{_yes_no("board_appoint", "Board majority appointment")}
<div><label>Declaration basis</label>
<input name='declaration_basis'></div>
<div><label>Unable explanation</label>
<input name='unable_explanation'></div>
<div><label>Signer name *</label>
<input name='signer_name' required></div>
<div><label>Signer title *</label>
<input name='signer_title' required></div>
<div><label>Date signed *</label>
<input name='date_signed' required></div>"""


class BeneficialOwnershipMixin(PageHost):
    def beneficial_ownership_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_beneficial_ownership(contract_id)
        totals = self.store.beneficial_ownership_totals(contract_id)
        blocks = [self._beneficial_ownership_block(row) for row in rows]
        body = f"""
<h1>Beneficial ownership disclosure</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Beneficial Ownership Disclosure Form is completed
by the successful Bidder, with a separate form for each
JV member, and the information is current as of the date
of submission. A Beneficial Owner is a natural person who
owns or controls the Bidder by meeting one or more
conditions: holding, directly or indirectly, 25% or more
of the shares, or 25% or more of the voting rights, or
having the right to appoint a majority of the board of
directors or its equivalent (Section X). Each record is
one form: the reference, Bidder, date of submission,
signer, signer's title and date signed are written
exactly as they are. The option is explicit, with no
default: (i) owner details with the owner's identity and
a yes/no answer for each condition, with at least one
condition answered yes, or (ii) a declaration that there
is no beneficial owner, with its basis and with no owner
fields, or (iii) a declaration of inability to identify,
with its explanation and with no owner fields, and
cross-filled fields are rejected.
Source: World Bank SPD Small Works Section X Beneficial
Ownership Disclosure Form
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The form is completed by the successful Bidder, a
separate form for each JV member, current as of
submission; a Beneficial Owner meets the 25% shares,
25% voting rights, or board-majority appointment
condition, Section X.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Owners provided</th>
<th>No beneficial owner</th>
<th>Unable to identify</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["owners_provided"]}</td>
<td class='num'>{totals["no_beneficial_owner"]}</td>
<td class='num'>{totals["unable_to_identify"]}</td></tr></table></div>
{"".join(blocks) or "<p>no disclosure forms yet.</p>"}
<div class='card'><h2>New form</h2>
<form method='post' action='/contracts/{contract_id}/beneficial-ownership'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
{_metric_inputs()}
</div>
<button>Record disclosure</button></form></div>"""
        return page("Beneficial ownership disclosure", body)

    def _beneficial_ownership_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["submitted_on"])}</h2>
<p>Bidder: {esc(row["bidder"])},
Option: {esc(row["option"])},
Signer: {esc(row["signer_name"])} ({esc(row["signer_title"])}),
Date signed: {esc(row["date_signed"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(beneficial_ownership_standing(row))}</strong></p>
<form method='post' action='/beneficial-ownership/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct record</button></form>
<form method='post' action='/beneficial-ownership/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_beneficial_ownership(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_beneficial_ownership(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/beneficial-ownership")
        self.store.audit(contract_id, "beneficial_ownership", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/beneficial-ownership")

    def beneficial_ownership_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_beneficial_ownership(entry_id)
        if not row:
            return error_page(["beneficial ownership entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_beneficial_ownership(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_beneficial_ownership_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown beneficial ownership action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/beneficial-ownership")
        self.store.audit(row["contract_id"], f"beneficial_ownership_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/beneficial-ownership")

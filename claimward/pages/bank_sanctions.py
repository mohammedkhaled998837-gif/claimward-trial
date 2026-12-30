"""Bank sanctions/ineligibility page (Appendix A 2.2(d))."""

from __future__ import annotations

from typing import Any

from ..store_bank_sanctions import ENTRY_FIELDS, bank_sanction_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import practice_select

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _sanction_inputs() -> str:
    return (
        """
<div><label>Party name *</label>
<input name='party_name' required></div>
<div><label>Party kind *</label>
<select name='party_kind' required>
<option value=''>choose</option>
<option value='firm'>firm</option>
<option value='individual'>individual</option>
</select></div>
"""
        + practice_select()
        + "\n"
        + """<div><label>Period *</label>
<select name='period_kind' required>
<option value=''>choose</option>
<option value='indefinite'>indefinite</option>
<option value='stated'>stated period</option>
</select></div>
<div><label>Stated period as typed</label>
<input name='stated_period'></div>
<div><label>Ineligibility scope *</label>
<select name='scope' required>
<option value=''>choose</option>
<option value='award_benefit'>award/benefit from a Bank-financed contract</option>
<option value='nominated_role'>nominated sub-contractor/consultant/manufacturer/supplier/service provider</option>
<option value='loan_proceeds_participation'>loan proceeds / project participation</option>
</select></div>"""
    )


class BankSanctionsMixin(PageHost):
    def bank_sanctions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_bank_sanctions(contract_id)
        totals = self.store.bank_sanctions_totals(contract_id)
        blocks = [self._bank_sanction_block(row) for row in rows]
        body = f"""
<h1>Bank sanctions and ineligibility</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Bank may sanction a firm or individual, indefinitely or
for a stated period, including publicly declaring them
ineligible: (i) to be awarded or otherwise benefit from a
Bank-financed contract, (ii) to be a nominated sub-contractor,
consultant, manufacturer, supplier or service provider of an
otherwise eligible firm, (iii) to receive loan proceeds or
otherwise participate in the preparation or execution of a
Bank-financed project (Appendix A 2.2(d)). The practices are
defined in Appendix A 2.2(a): corrupt, fraudulent, collusive,
coercive and obstructive. Each record is one sanction
declaration: the reference, declared-on date and party name as
typed. Party kind, practice, period and scope are explicit
with no default; a stated period carries its period as typed
and is named as such against the clause, and indefinite
carries no period text.
Source: World Bank SPD Small Works Appendix A 2.2(d)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Indefinite</th>
<th>Stated period</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["indefinite"]}</td>
<td class='num'>{totals["stated"]}</td></tr></table></div>
{"".join(blocks) or "<p>No bank sanction records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/bank-sanctions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Declared on *</label>
<input name='declared_on' required></div>
{_sanction_inputs()}
</div>
<button>Record bank sanction</button></form></div>"""
        return page("Bank sanctions and ineligibility", body)

    def _bank_sanction_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Declared on: {esc(row["declared_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(bank_sanction_standing(row))}</strong></p>
<form method='post' action='/bank-sanctions/{row["id"]}/correct'>
<div class='grid'>
{_sanction_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct bank sanction</button></form>
<form method='post' action='/bank-sanctions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_bank_sanction(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_bank_sanction(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/bank-sanctions")
        self.store.audit(contract_id, "bank_sanctions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/bank-sanctions")

    def bank_sanctions_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_bank_sanction(entry_id)
        if not row:
            return error_page(["bank sanction entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_bank_sanction(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_bank_sanction_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown bank sanction action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/bank-sanctions")
        self.store.audit(row["contract_id"], f"bank_sanctions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/bank-sanctions")

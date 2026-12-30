"""Retention guarantee substitution register page (SPD GCC 50.2)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from ..store_retention_substitutions import ENTRY_FIELDS, retention_substitutions_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = _FIELDS[4:]


def _state_inputs() -> str:
    return """
<div><label>Substitution state *</label>
<select name='substitution_state' required>
<option value=''>choose</option>
<option value='substituted'>substituted with a guarantee</option>
<option value='not_yet'>not yet</option>
</select></div>
<div><label>Guarantee reference</label>
<input name='guarantee_reference'></div>
<div><label>Bank</label><input name='bank'></div>
<div><label>Guarantee amount</label>
<input name='guarantee_amount'></div>
<div><label>Guarantee date</label>
<input name='guarantee_date' type='date'></div>"""


class RetentionSubstitutionsMixin(PageHost):
    def retention_substitutions_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_retention_substitutions(contract_id)
        totals = self.store.retention_substitutions_totals(contract_id)
        blocks = [self._retention_substitutions_block(row) for row in rows]

        def money(by_currency: dict[str, Decimal]) -> str:
            return "; ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}" for currency, amount in sorted(by_currency.items())
            )

        body = f"""
<h1>Retention guarantee substitution</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor may substitute retention money with an
"on demand" bank guarantee. Each entry is one retention
amount: the amount is a Decimal in a named currency, and no
amount or currency is invented. The substitution state is
explicit, with no default: substituted, with the guarantee
reference and bank as written and the guarantee amount and
its date, which is not before the record date — if the
guarantee is less than the retention, the uncovered
remainder is named, and if it is greater, the excess is
named, and the clause does not say an equal amount, so
there is no refusal; or not yet, with no guarantee fields,
and the retention is named as still held and may be
substituted under the clause, and no period is invented.
Totals are per currency separately and are not mixed.
Source: World Bank SPD Small Works GCC 50.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor may substitute retention money with an
"on demand" Bank guarantee, GCC 50.2.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Substituted</th>
<th>Not yet</th>
<th>Retention by currency</th>
<th>Guarantee by currency</th>
<th>Still held by currency</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["substituted"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td>{money(totals["retention_by_currency"]) or "—"}</td>
<td>{money(totals["guarantee_by_currency"]) or "—"}</td>
<td>{money(totals["not_yet_by_currency"]) or "—"}</td></tr></table></div>
{"".join(blocks) or "<p>No retention substitutions yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/retention-substitutions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Retention amount *</label>
<input name='retention_amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Record date *</label>
<input name='record_date' type='date' required></div>
{_state_inputs()}
</div>
<button>Record entry</button></form></div>"""
        return page("Retention guarantee substitution", body)

    def _retention_substitutions_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with a reason" if action_name == "cancel" else "Restore entry with a reason"
        retention = f"{row['currency']} {format(Decimal(row['retention_amount']), 'f')}"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Retention: {esc(retention)}<br>
Recorded: {esc(row["record_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(retention_substitutions_standing(row))}</strong></p>
<form method='post' action='/retention-substitutions/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>Correction reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct substitution state</button></form>
<form method='post' action='/retention-substitutions/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_retention_substitutions(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_retention_substitutions(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/retention-substitutions")
        self.store.audit(contract_id, "retention_substitutions", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/retention-substitutions")

    def retention_substitutions_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_retention_substitutions(entry_id)
        if not row:
            return error_page(["retention substitution entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_retention_substitutions(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_retention_substitutions_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown retention substitution action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/retention-substitutions")
        self.store.audit(row["contract_id"], f"retention_substitutions_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/retention-substitutions")

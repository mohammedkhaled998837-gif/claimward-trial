"""Personnel leave register page (SPD GCC 9.4.7)."""

from __future__ import annotations

from typing import Any

from ..store_personnel_leave import ENTRY_FIELDS, LEAVE_BASES, LEAVE_TYPES, personnel_leave_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class PersonnelLeaveMixin(PageHost):
    def personnel_leave_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_personnel_leave(contract_id)
        totals = self.store.personnel_leave_totals(contract_id)
        blocks = [self._leave_block(row) for row in rows]
        body = f"""
<h1>Personnel leave</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall, in all dealings with the Contractor's
Personnel, pay due regard to all recognized festivals and official
holidays, religious or other customs, and all local laws and
regulations relating to the employment of labour, and shall provide
the Contractor's Personnel with annual holiday and sick, maternity
and family leave as required by the applicable Laws or as stated in
the Specification. The leave type and its basis are chosen
explicitly with no default, and the basis reference and the
festivals and customs regarded are written as they are and no law
is invented; taken days above the entitlement are refused naming
GCC 9.4.7, the remaining days are calculated, and exhausted leave
is named.
Source: World Bank SPD Small Works GCC 9.4.7
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Annual</th>
<th>Sick</th><th>Maternity</th><th>Family</th>
<th>Entitlement days</th><th>Taken days</th>
<th>Remaining days</th><th>Exhausted</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["annual"]}</td>
<td class='num'>{totals["sick"]}</td>
<td class='num'>{totals["maternity"]}</td>
<td class='num'>{totals["family"]}</td>
<td class='num'>{esc(totals["entitlement_days"])}</td>
<td class='num'>{esc(totals["taken_days"])}</td>
<td class='num'>{esc(totals["remaining_days"])}</td>
<td class='num'>{totals["exhausted"]}</td></tr></table></div>
{"".join(blocks) or "<p>no personnel leave yet.</p>"}
<div class='card'><h2>New leave entitlement</h2>
<form method='post' action='/contracts/{contract_id}/personnel-leave'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Person name *</label><input name='person_name' required></div>
<div><label>Leave type *</label>
<select name='leave_type' required>
<option value=''>choose</option>{_options(LEAVE_TYPES)}
</select></div>
<div><label>Basis *</label>
<select name='basis' required>
<option value=''>choose</option>{_options(LEAVE_BASES)}
</select></div>
<div><label>Basis reference *</label>
<input name='basis_reference' required></div>
<div><label>Festivals/customs regarded *</label>
<input name='festival_custom' required></div>
<div><label>Period start *</label>
<input name='period_start' type='date' required></div>
<div><label>Period end *</label>
<input name='period_end' type='date' required></div>
<div><label>Entitlement days *</label>
<input name='entitlement_days' required></div>
<div><label>Taken days *</label>
<input name='taken_days' required></div>
</div>
<button>Record leave</button></form></div>"""
        return page("Personnel leave", body)

    def _leave_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["person_name"])}</h2>
<p>{esc(LEAVE_TYPES.get(row["leave_type"], row["leave_type"]))} |
{esc(LEAVE_BASES.get(row["basis"], row["basis"]))}<br>
Basis reference: {esc(row["basis_reference"])}<br>
Festivals/customs: {esc(row["festival_custom"])}<br>
From: {esc(row["period_start"])} | To: {esc(row["period_end"])}<br>
Entitlement: {esc(row["entitlement_days"])} |
Taken: {esc(row["taken_days"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(personnel_leave_standing(row))}</strong></p>
<form method='post' action='/personnel-leave/{row["id"]}/correct'>
<div class='grid'>
<div><label>Taken days *</label>
<input name='taken_days' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct taken days</button></form>
<form method='post' action='/personnel-leave/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_personnel_leave(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_personnel_leave(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/personnel-leave")
        self.store.audit(contract_id, "personnel_leave", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/personnel-leave")

    def personnel_leave_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_personnel_leave(entry_id)
        if not row:
            return error_page(["personnel leave entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("taken_days", "reason")}
                self.store.correct_personnel_leave(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_personnel_leave_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown personnel leave action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/personnel-leave")
        self.store.audit(row["contract_id"], f"personnel_leave_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/personnel-leave")

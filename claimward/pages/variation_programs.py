"""Variation in updated Program register page (SPD GCC 42.1)."""

from __future__ import annotations

from typing import Any

from ..store_variation_programs import ENTRY_FIELDS, variation_programs_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_INCLUSION_FIELDS = ENTRY_FIELDS[3:]


def _inclusion_inputs() -> str:
    return """
<div><label>Inclusion state *</label>
<select name='inclusion_state' required>
<option value=''>choose</option>
<option value='included'>included</option>
<option value='not_yet'>not yet included</option>
</select></div>
<div><label>Updated Program reference</label>
<input name='program_reference'></div>
<div><label>Updated Program date</label>
<input name='program_date' type='date'></div>"""


class VariationProgramsMixin(PageHost):
    def variation_programs_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_variation_programs(contract_id)
        totals = self.store.variation_programs_totals(contract_id)
        blocks = [self._variation_programs_block(row) for row in rows]
        body = f"""
<h1>Variations in updated Program</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>All Variations must be included in the updated Programs produced
by the Contractor. The Variation and its ordered date are recorded
exactly as written, and the inclusion state is explicit with no
default (included, with the updated Program reference and its date,
which is not before the ordered date, exactly as written; or not
yet included, named against the clause with no invented period
because the clause states no period). Correcting the inclusion
state, cancelling and restoring with a reason, and the history are
kept.
Source: World Bank SPD Small Works GCC 42.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(All Variations shall be included in updated Programs produced
by the Contractor, GCC 42.1.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Included</th>
<th>Not yet included</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["included"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no variations yet.</p>"}
<div class='card'><h2>New variation</h2>
<form method='post' action='/contracts/{contract_id}/variation-programs'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Variation *</label>
<input name='variation' required></div>
<div><label>Ordered date *</label>
<input name='ordered_date' type='date' required></div>
{_inclusion_inputs()}
</div>
<button>Record variation</button></form></div>"""
        return page("Variations in updated Program", body)

    def _variation_programs_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["variation"])}</h2>
<p>Ordered: {esc(row["ordered_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(variation_programs_standing(row))}</strong></p>
<form method='post' action='/variation-programs/{row["id"]}/correct'>
<div class='grid'>
{_inclusion_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct inclusion</button></form>
<form method='post' action='/variation-programs/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_variation_programs(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_variation_programs(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/variation-programs")
        self.store.audit(contract_id, "variation_programs", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/variation-programs")

    def variation_programs_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_variation_programs(entry_id)
        if not row:
            return error_page(["variation program entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_INCLUSION_FIELDS, "reason")}
                self.store.correct_variation_programs(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_variation_programs_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown variation programs action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/variation-programs")
        self.store.audit(row["contract_id"], f"variation_programs_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/variation-programs")

"""Supply of water register page (SPD GCC 9.4.9)."""

from __future__ import annotations

from typing import Any

from ..store_water_supply import ENTRY_FIELDS, WATER_KINDS, water_supply_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "supply_state",
    "provided_date",
    "quantity",
    "unit",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class WaterSupplyMixin(PageHost):
    def water_supply_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_water_supply(contract_id)
        totals = self.store.water_supply_totals(contract_id)
        blocks = [self._water_supply_block(row) for row in rows]
        quantities = (
            "; ".join(f"{esc(amount)} {esc(unit)}" for unit, amount in totals["quantity_by_unit"].items()) or "—"
        )
        body = f"""
<h1>Supply of water</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor must, having regard to local conditions,
provide on the Site an adequate supply of drinking and other
water for the use of the Contractor's Personnel (GCC 9.4.9).
Each record is one supply point: the kind is chosen explicitly
from the clause's two words with no default, and the source,
place and local conditions taken into account are written as
they are, with nothing invented. The supply state is chosen
explicitly: provided, with a date, a positive quantity and a
named unit, or not yet provided and named as such, with no
quantity invented for the meaning of "adequate". Provided
quantities are totalled for each unit separately, without
mixing them.
Source: World Bank SPD Small Works GCC 9.4.9
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall, having regard to local conditions,
provide on the Site an adequate supply of drinking and other
water for the use of the Contractor's Personnel, GCC 9.4.9.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Provided</th>
<th>Not yet provided</th>
<th>Drinking</th><th>Other</th>
<th>Provided quantity</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["drinking"]}</td>
<td class='num'>{totals["other"]}</td>
<td class='num'>{quantities}</td></tr></table></div>
{"".join(blocks) or "<p>no supply points yet.</p>"}
<div class='card'><h2>New supply point</h2>
<form method='post' action='/contracts/{contract_id}/water-supply'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>{_options(WATER_KINDS)}
</select></div>
<div><label>Source *</label><input name='source' required></div>
<div><label>Place *</label><input name='place' required></div>
<div><label>Local conditions *</label>
<input name='local_conditions' required></div>
<div><label>Supply state *</label>
<select name='supply_state' required>
<option value=''>choose</option>
<option value='provided'>provided</option>
<option value='not_yet'>not yet provided</option></select></div>
<div><label>Provided date</label>
<input name='provided_date' type='date'></div>
<div><label>Quantity</label><input name='quantity'></div>
<div><label>Unit</label><input name='unit'></div>
</div>
<button>Record supply point</button></form></div>"""
        return page("Supply of water", body)

    def _water_supply_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>Supply point {esc(row["reference"])} — {esc(row["source"])}</h2>
<p>Kind: {esc(WATER_KINDS[row["kind"]])} |
{esc(row["place"])}<br>
Local conditions: {esc(row["local_conditions"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(water_supply_standing(row))}</strong></p>
<form method='post' action='/water-supply/{row["id"]}/correct'>
<div class='grid'>
<div><label>Supply state *</label>
<select name='supply_state' required>
<option value=''>choose</option>
<option value='provided'>provided</option>
<option value='not_yet'>not yet provided</option></select></div>
<div><label>Provided date</label>
<input name='provided_date' type='date'></div>
<div><label>Quantity</label><input name='quantity'></div>
<div><label>Unit</label><input name='unit'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct supply state</button></form>
<form method='post' action='/water-supply/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_water_supply(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_water_supply(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/water-supply")
        self.store.audit(contract_id, "water_supply", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/water-supply")

    def water_supply_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_water_supply(entry_id)
        if not row:
            return error_page(["water supply entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_water_supply(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_water_supply_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown water supply action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/water-supply")
        self.store.audit(row["contract_id"], f"water_supply_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/water-supply")

"""Funeral arrangements register page (SPD GCC 9.4.13)."""

from __future__ import annotations

from typing import Any

from ..store_funeral_arrangements import (
    ARRANGEMENT_STATES,
    REQUIREMENT_STATES,
    funeral_arrangements_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "employee_name",
    "personnel_group",
    "death_date",
    "death_place",
    "local_regulations",
    "requirement_state",
    "arrangement_state",
    "arrangement_date",
    "arranger",
    "arrangement_place",
    "cost_amount",
    "currency",
)
_ARRANGEMENT_FIELDS = (
    "arrangement_state",
    "arrangement_date",
    "arranger",
    "arrangement_place",
    "cost_amount",
    "currency",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _arrangement_inputs() -> str:
    return f"""
<div><label>Arrangement state *</label>
<select name='arrangement_state' required>
<option value=''>choose</option>{_options(ARRANGEMENT_STATES)}
</select></div>
<div><label>Arrangement date</label>
<input name='arrangement_date' type='date'></div>
<div><label>Arranged by</label><input name='arranger'></div>
<div><label>Arrangement place</label>
<input name='arrangement_place'></div>
<div><label>Cost</label><input name='cost_amount'></div>
<div><label>Currency</label><input name='currency'></div>"""


class FuneralArrangementsMixin(PageHost):
    def funeral_arrangements_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_funeral_arrangements(contract_id)
        totals = self.store.funeral_arrangements_totals(contract_id)
        blocks = [self._funeral_arrangements_block(row) for row in rows]
        costs = (
            ", ".join(
                f"{esc(currency)} {esc(format(amount, 'f'))}" for currency, amount in sorted(totals["costs"].items())
            )
            or "-"
        )
        body = f"""
<h1>Funeral arrangements</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor is responsible, to the extent required by
local regulations, for making funeral arrangements for any
of its local employees who may die while engaged upon the
Works. The local regulations checked are written as they are
and no regulation is invented, and the requirement state and
arrangement state are chosen explicitly with no default:
made, with its date (not before the death date), who arranged
it and where, and an optional Decimal cost in a named
currency together, or not yet made and named against the
clause if the regulations require it.
Source: World Bank SPD Small Works GCC 9.4.13
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall be responsible, to the extent required by
local regulations, for making any funeral arrangements for any
of its local employees who may die while engaged upon the
Works, GCC 9.4.13.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Made</th>
<th>Not yet made</th><th>Required, not yet</th>
<th>Cost</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["made"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["required_not_yet"]}</td>
<td>{costs}</td></tr></table></div>
{"".join(blocks) or "<p>no funeral arrangements yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/funeral-arrangements'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Employee name *</label>
<input name='employee_name' required></div>
<div><label>Personnel group *</label>
<input name='personnel_group' required></div>
<div><label>Death date *</label>
<input name='death_date' type='date' required></div>
<div><label>Death place *</label>
<input name='death_place' required></div>
<div><label>Local regulations checked *</label>
<input name='local_regulations' required></div>
<div><label>Requirement state *</label>
<select name='requirement_state' required>
<option value=''>choose</option>{_options(REQUIREMENT_STATES)}
</select></div>
{_arrangement_inputs()}
</div>
<button>Record entry</button></form></div>"""
        return page("Funeral arrangements", body)

    def _funeral_arrangements_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["employee_name"])}</h2>
<p>{esc(row["personnel_group"])}<br>
Death: {esc(row["death_date"])} | {esc(row["death_place"])}<br>
Local regulations: {esc(row["local_regulations"])}<br>
Requirement: {esc(REQUIREMENT_STATES.get(row["requirement_state"], row["requirement_state"]))}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(funeral_arrangements_standing(row))}</strong></p>
<form method='post' action='/funeral-arrangements/{row["id"]}/correct'>
<div class='grid'>
{_arrangement_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct arrangements</button></form>
<form method='post' action='/funeral-arrangements/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_funeral_arrangements(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_funeral_arrangements(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/funeral-arrangements")
        self.store.audit(contract_id, "funeral_arrangements", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/funeral-arrangements")

    def funeral_arrangements_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_funeral_arrangements(entry_id)
        if not row:
            return error_page(["funeral arrangements entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_ARRANGEMENT_FIELDS, "reason")}
                self.store.correct_funeral_arrangements(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_funeral_arrangements_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown funeral arrangements action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/funeral-arrangements")
        self.store.audit(row["contract_id"], f"funeral_arrangements_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/funeral-arrangements")

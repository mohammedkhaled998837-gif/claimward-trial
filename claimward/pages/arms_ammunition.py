"""Arms and ammunition register page (SPD GCC 9.4.12)."""

from __future__ import annotations

from typing import Any

from ..store_arms_ammunition import ACTS, ENTRY_FIELDS, ITEM_KINDS, arms_ammunition_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import incident_inputs

_FIELDS = ENTRY_FIELDS
_REVIEW_FIELDS = ("review_state", "review_date", "review_outcome")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _review_inputs() -> str:
    return """
<div><label>Review state *</label>
<select name='review_state' required>
<option value=''>choose</option>
<option value='reviewed'>reviewed</option>
<option value='not_yet'>not yet reviewed</option>
</select></div>
<div><label>Review date</label>
<input name='review_date' type='date'></div>
<div><label>Review outcome</label>
<input name='review_outcome'></div>"""


class ArmsAmmunitionMixin(PageHost):
    def arms_ammunition_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_arms_ammunition(contract_id)
        totals = self.store.arms_ammunition_totals(contract_id)
        blocks = [self._arms_ammunition_block(row) for row in rows]
        body = f"""
<h1>Arms and ammunition</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall not give, barter, or otherwise dispose
of, to any person, any arms or ammunition of any kind, nor
allow the Contractor's Personnel to do so. Each record is one
prohibition control: the item kind and the act are chosen
explicitly from the words of the clause with no default, and
the actor group, the place and the control measure are
written as they are. The review state is explicit (reviewed,
with a date and an outcome, or not yet reviewed, and no
review period is invented), and the incident state is
explicit (none, or occurred, with a date, a description and
an action taken, and it is named against the clause).
Source: World Bank SPD Small Works GCC 9.4.12
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall not give, barter, or otherwise dispose of,
to any person, any arms or ammunition of any kind, or allow
Contractor's Personnel to do so, GCC 9.4.12.)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Arms</th>
<th>Ammunition</th><th>Reviewed</th>
<th>Not yet reviewed</th><th>No incident</th>
<th>Occurred</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["arms"]}</td>
<td class='num'>{totals["ammunition"]}</td>
<td class='num'>{totals["reviewed"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["occurred"]}</td></tr></table></div>
{"".join(blocks) or "<p>no arms and ammunition controls yet.</p>"}
<div class='card'><h2>New control</h2>
<form method='post' action='/contracts/{contract_id}/arms-ammunition'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Item kind *</label>
<select name='item_kind' required>
<option value=''>choose</option>{_options(ITEM_KINDS)}
</select></div>
<div><label>Act *</label>
<select name='act' required>
<option value=''>choose</option>{_options(ACTS)}
</select></div>
<div><label>Actor group *</label>
<input name='actor_group' required></div>
<div><label>Place *</label><input name='place' required></div>
<div><label>Control measure *</label>
<input name='control_measure' required></div>
<div><label>Effective date *</label>
<input name='effective_date' type='date' required></div>
{_review_inputs()}
{incident_inputs("Incident state")}
</div>
<button>Record control</button></form></div>"""
        return page("Arms and ammunition", body)

    def _arms_ammunition_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["item_kind"])} / {esc(row["act"])}</h2>
<p>{esc(row["actor_group"])} | Place: {esc(row["place"])}<br>
Control measure: {esc(row["control_measure"])}<br>
From: {esc(row["effective_date"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(arms_ammunition_standing(row))}</strong></p>
<form method='post' action='/arms-ammunition/{row["id"]}/correct'>
<div class='grid'>
{_review_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct review</button></form>
<form method='post' action='/arms-ammunition/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_arms_ammunition(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_arms_ammunition(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/arms-ammunition")
        self.store.audit(contract_id, "arms_ammunition", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/arms-ammunition")

    def arms_ammunition_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_arms_ammunition(entry_id)
        if not row:
            return error_page(["arms and ammunition entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_REVIEW_FIELDS, "reason")}
                self.store.correct_arms_ammunition(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_arms_ammunition_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown arms and ammunition action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/arms-ammunition")
        self.store.audit(row["contract_id"], f"arms_ammunition_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/arms-ammunition")

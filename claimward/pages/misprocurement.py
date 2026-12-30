"""Misprocurement declaration page (Appendix A 2.2(c))."""

from __future__ import annotations

from typing import Any

from ..store_misprocurement import misprocurement_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import practice_select

_FIELDS = (
    "reference",
    "determined_on",
    "representative",
    "representative_of",
    "practice",
    "phase",
    "borrower_action",
    "action_details",
    "failure_details",
    "outcome",
    "bank_action",
    "basis",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _entry_inputs() -> str:
    return (
        """
<div><label>Determined on *</label>
<input name='determined_on' required></div>
<div><label>Representative *</label>
<input name='representative' required></div>
<div><label>Representative of *</label>
<select name='representative_of' required>
<option value=''>choose</option>
<option value='borrower'>Borrower</option>
<option value='proceeds_recipient'>recipient of loan proceeds</option>
</select></div>
"""
        + practice_select()
        + "\n"
        + """<div><label>Phase *</label>
<select name='phase' required>
<option value=''>choose</option>
<option value='procurement'>procurement process</option>
<option value='selection'>selection</option>
<option value='execution'>contract execution</option>
</select></div>
<div><label>Borrower action *</label>
<select name='borrower_action' required>
<option value=''>choose</option>
<option value='timely_appropriate'>timely and appropriate</option>
<option value='not_taken'>not taken</option>
</select></div>
<div><label>Action details</label>
<input name='action_details'></div>
<div><label>Failure details</label>
<input name='failure_details'></div>
<div><label>Outcome *</label>
<select name='outcome' required>
<option value=''>choose</option>
<option value='declared'>misprocurement declared</option>
<option value='not_declared'>not declared</option>
</select></div>
<div><label>Bank action</label>
<input name='bank_action'></div>
<div><label>Basis</label>
<input name='basis'></div>"""
    )


class MisprocurementMixin(PageHost):
    def misprocurement_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_misprocurement(contract_id)
        totals = self.store.misprocurement_totals(contract_id)
        blocks = [self._misprocurement_block(row) for row in rows]
        body = f"""
<h1>Misprocurement declaration</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>In addition to the legal remedies in the Legal Agreement,
the Bank may take other appropriate actions, including
declaring misprocurement, if it determines at any time that
representatives of the Borrower or of a recipient of any part
of the loan proceeds engaged in corrupt, fraudulent,
collusive, coercive, or obstructive practices during
procurement, selection and/or contract execution, without
timely and appropriate Borrower action satisfactory to the
Bank, including failing to inform the Bank in a timely manner
when it became aware of the practices (Appendix A 2.2(c)).
Each record is one determination: the reference, date and
representative are written as they are. Representative of,
practice, phase, Borrower action and outcome are explicit,
with no default; the fields for the other choice are
rejected, and a declaration is made only when Borrower action
was not taken.
Source: World Bank SPD Small Works Appendix A 2.2(c)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Declared</th>
<th>Not declared</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["declared"]}</td>
<td class='num'>{totals["not_declared"]}</td></tr></table></div>
{"".join(blocks) or "<p>no misprocurement records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/misprocurement'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
{_entry_inputs()}
</div>
<button>Record determination</button></form></div>"""
        return page("Misprocurement", body)

    def _misprocurement_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Determined on: {esc(row["determined_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(misprocurement_standing(row))}</strong></p>
<form method='post' action='/misprocurement/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct determination</button></form>
<form method='post' action='/misprocurement/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_misprocurement(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_misprocurement(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/misprocurement")
        self.store.audit(contract_id, "misprocurement", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/misprocurement")

    def misprocurement_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_misprocurement(entry_id)
        if not row:
            return error_page(["misprocurement entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_misprocurement(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_misprocurement_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown misprocurement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/misprocurement")
        self.store.audit(row["contract_id"], f"misprocurement_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/misprocurement")

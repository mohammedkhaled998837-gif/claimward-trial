"""Toolbox talks page (Appendix B(i)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_toolbox_talks import ENTRY_FIELDS, toolbox_talk_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS
_CORRECT_FIELDS = ENTRY_FIELDS[2:]


def _count_inputs() -> str:
    return """
<div><label>Number of toolbox talks *</label>
<input name='talks' required></div>
<div><label>Workers receiving Occupational Health and Safety (OHS), environmental and social training *</label>
<input name='workers_trained' required></div>"""


def _state_inputs() -> str:
    return """
<div><label>Toolbox talks state *</label>
<select name='talks_state' required>
<option value=''>choose</option>
<option value='held'>toolbox talks held</option>
<option value='not_yet'>toolbox talks not yet held</option>
</select></div>
<div><label>Dates of toolbox talks</label>
<input name='talk_dates'></div>"""


class ToolboxTalksMixin(PageHost):
    def toolbox_talks_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_toolbox_talks(contract_id)
        totals = self.store.toolbox_talk_totals(contract_id)
        blocks = [self._toolbox_talk_block(row) for row in rows]
        body = f"""
<h1>Toolbox talks and training</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Progress reports include training: the number and dates of
toolbox talks, and the number of workers who received
occupational health and safety, environmental and social
training (Appendix B(i)(ii)). Each record is one reporting
period: the reference and reporting period are written exactly
as they are, and the numbers of talks and workers are whole
numbers exactly as written (zero is allowed, and negative and
non-whole numbers are refused by name). The talks state is
explicit with no default: held, with at least one and its
dates exactly as written and every date valid; or not yet
held, with zero and no dates, and named as such against the
clause, and the clause stated no period so no period is
invented.
Source: World Bank SPD Small Works Appendix B(i)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Training: number and dates of toolbox talks, number of
workers receiving Occupational Health and Safety (OHS),
environmental and social training, Appendix B(i)(ii).)</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Toolbox talks</th>
<th>Workers trained</th><th>Held</th>
<th>Not yet</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["talks"]}</td>
<td class='num'>{totals["workers_trained"]}</td>
<td class='num'>{totals["held"]}</td>
<td class='num'>{totals["not_yet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no toolbox talks records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/toolbox-talks'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_count_inputs()}
{_state_inputs()}
</div>
<button>Record toolbox talks</button></form></div>"""
        return page("Toolbox talks", body)

    def _toolbox_talk_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(toolbox_talk_standing(row))}</strong></p>
<form method='post' action='/toolbox-talks/{row["id"]}/correct'>
<div class='grid'>
{_count_inputs()}
{_state_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct counts and state</button></form>
<form method='post' action='/toolbox-talks/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_toolbox_talk(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_toolbox_talk(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/toolbox-talks")
        self.store.audit(contract_id, "toolbox_talks", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/toolbox-talks")

    def toolbox_talk_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_toolbox_talk(entry_id)
        if not row:
            return error_page(["toolbox talks entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_toolbox_talk(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_toolbox_talk_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown toolbox talks action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/toolbox-talks")
        self.store.audit(row["contract_id"], f"toolbox_talks_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/toolbox-talks")

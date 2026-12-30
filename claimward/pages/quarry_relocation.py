"""Quarry relocation and compensation page (Appendix B(d)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_quarry_relocation import quarry_relocation_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "quarry",
    "reporting_period",
    "relocation_state",
    "details",
)
_CORRECT_FIELDS = (
    "relocation_state",
    "details",
)


def _state_inputs() -> str:
    return """
<div><label>Relocation and compensation state *</label>
<select name='relocation_state' required>
<option value=''>choose</option>
<option value='completed'>relocation and compensation completed</option>
<option value='not_completed'>not completed</option>
</select></div>
<div><label>Details of activities and current status</label>
<input name='details'></div>"""


class QuarryRelocationMixin(PageHost):
    def quarry_relocation_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_quarry_relocation(contract_id)
        totals = self.store.quarry_relocation_totals(contract_id)
        blocks = [self._quarry_relocation_block(row) for row in rows]
        body = f"""
<h1>Quarry relocation and compensation</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>For quarries, progress reports give the status of
relocation and compensation: completed, or details of
activities and current status in the reporting period
(Appendix B(d)(ii)). Each record is one quarry in one
reporting period: the reference, quarry and reporting period
are written as they are and nothing is invented. The
relocation and compensation state is explicit with no
default: completed, with no details text, and named as
relocation and compensation completed; or not completed yet,
with the details of activities and current status in the
reporting period as typed, and named as not completed yet
against the item, and the item stated no period so no period
is invented.
Source: World Bank SPD Small Works Appendix B(d)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Completed</th>
<th>Not completed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["completed"]}</td>
<td class='num'>{totals["not_completed"]}</td></tr></table></div>
{"".join(blocks) or "<p>no quarry relocation records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/quarry-relocation'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Quarry *</label><input name='quarry' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_state_inputs()}
</div>
<button>Record quarry relocation</button></form></div>"""
        return page("Quarry relocation and compensation", body)

    def _quarry_relocation_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["quarry"])}</h2>
<p>Reporting period: {esc(row["reporting_period"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(quarry_relocation_standing(row))}</strong></p>
<form method='post' action='/quarry-relocation/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct state</button></form>
<form method='post' action='/quarry-relocation/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_quarry_relocation(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_quarry_relocation(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/quarry-relocation")
        self.store.audit(contract_id, "quarry_relocation", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/quarry-relocation")

    def quarry_relocation_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_quarry_relocation(entry_id)
        if not row:
            return error_page(["quarry relocation entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_quarry_relocation(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_quarry_relocation_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown quarry relocation action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/quarry-relocation")
        self.store.audit(row["contract_id"], f"quarry_relocation_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/quarry-relocation")

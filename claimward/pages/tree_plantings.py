"""Tree plantings register page (SPD Appendix B(m)(vii))."""

from __future__ import annotations

from typing import Any

from ..store_tree_plantings import tree_plantings_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = (
    "location",
    "details",
    "kind",
    "species",
    "trees_planted",
    "mitigation_required",
)
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>Location *</label>
<input name='location' required></div>
<div><label>Details *</label>
<input name='details' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='tree_planting'>tree planting</option>
<option value='other_mitigation'>other mitigation required</option>
</select></div>
<div><label>Species</label>
<input name='species'></div>
<div><label>Trees planted</label>
<input name='trees_planted'></div>
<div><label>Mitigation required</label>
<input name='mitigation_required'></div>"""


class TreePlantingsMixin(PageHost):
    def tree_plantings_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_tree_plantings(contract_id)
        totals = self.store.tree_plantings_totals(contract_id)
        blocks = [self._tree_plantings_block(row) for row in rows]
        body = f"""
<h1>Tree plantings</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Environmental mitigation measures and problems in
progress reports: details of tree plantings and other
mitigations required undertaken in the reporting period
(Appendix B(m)(vii)). Each record is one mitigation
undertaken in a reporting period: the reference,
reporting period, location and details are written as
they stand. The kind is explicit, with no default: tree
planting, with the species and the number of trees
planted as a whole number — zero is refused by name —
or other mitigation required, with its text as written
and named as such against the clause.
Source: World Bank SPD Small Works Appendix B(m)(vii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Tree planting</th>
<th>Other mitigation</th>
<th>Trees planted</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["tree_planting"]}</td>
<td class='num'>{totals["other_mitigation"]}</td>
<td class='num'>{totals["trees_planted"]}</td></tr></table></div>
{"".join(blocks) or "<p>No tree plantings records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/tree-plantings'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>Record tree plantings</button></form></div>"""
        return page("Tree plantings", body)

    def _tree_plantings_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>Location: {esc(row["location"])}, Kind:
{esc(row["kind"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(tree_plantings_standing(row))}</strong></p>
<form method='post' action='/tree-plantings/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct record</button></form>
<form method='post' action='/tree-plantings/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_tree_plantings(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_tree_plantings(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/tree-plantings")
        self.store.audit(contract_id, "tree_plantings", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/tree-plantings")

    def tree_plantings_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_tree_plantings(entry_id)
        if not row:
            return error_page(["tree plantings entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_tree_plantings(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_tree_plantings_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown tree plantings action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/tree-plantings")
        self.store.audit(row["contract_id"], f"tree_plantings_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/tree-plantings")

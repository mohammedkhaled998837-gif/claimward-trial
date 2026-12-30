"""Progress report ES metrics register page (SPD GCC 30.4)."""

from __future__ import annotations

from typing import Any

from ..store_progress_es_metrics import (
    CYBER_PCC_STATES,
    ENTRY_FIELDS,
    ES_BASES,
    ES_STATES,
    progress_es_metrics_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "es_state",
    "es_detail",
    "cyber_pcc_state",
    "cyber_compliance_status",
    "cyber_foreseeable_risk",
    "cyber_mitigation",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class ProgressEsMetricsMixin(PageHost):
    def progress_es_metrics_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_progress_es_metrics(contract_id)
        totals = self.store.progress_es_metrics_totals(contract_id)
        blocks = [self._report_block(row) for row in rows]
        body = f"""
<h1>Progress report ES metrics</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Unless otherwise stated in the Specification, each
progress report shall include the environmental and
social (ES) metrics set out in Appendix B. If stated in
the PCC, the report shall also include the cyber
security risk management compliance status and any
foreseeable cyber risk and its mitigation. The basis is
chosen explicitly, with no default; the Specification
reference is written as it stands; no metric is
invented; and "not yet included" is named against
GCC 30.4.
Source: World Bank SPD Small Works GCC 30.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Appendix B</th>
<th>Specification otherwise</th>
<th>Included</th><th>Not yet</th>
<th>Cyber stated</th>
<th>Cyber not stated</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["appendix_b"]}</td>
<td class='num'>{totals["specification_otherwise"]}</td>
<td class='num'>{totals["included"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["cyber_stated"]}</td>
<td class='num'>{totals["cyber_not_stated"]}</td></tr></table></div>
{"".join(blocks) or "<p>No progress reports yet.</p>"}
<div class='card'><h2>New progress report check</h2>
<form method='post' action='/contracts/{contract_id}/progress-es-metrics'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Report period *</label>
<input name='report_period' required></div>
<div><label>Report date *</label>
<input name='report_date' type='date' required></div>
<div><label>ES basis *</label>
<select name='es_basis' required>
<option value=''>choose</option>{_options(ES_BASES)}
</select></div>
<div><label>Specification reference</label>
<input name='specification_reference'></div>
<div><label>ES state *</label>
<select name='es_state' required>
<option value=''>choose</option>{_options(ES_STATES)}
</select></div>
<div><label>Metrics detail</label>
<input name='es_detail'></div>
<div><label>Cyber in PCC *</label>
<select name='cyber_pcc_state' required>
<option value=''>choose</option>{_options(CYBER_PCC_STATES)}
</select></div>
<div><label>Compliance status</label>
<input name='cyber_compliance_status'></div>
<div><label>Foreseeable risk</label>
<input name='cyber_foreseeable_risk'></div>
<div><label>Mitigation</label>
<input name='cyber_mitigation'></div>
</div>
<button>Record report</button></form></div>"""
        return page("Progress report ES metrics", body)

    def _report_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["report_period"])}</h2>
<p>{esc(ES_BASES.get(row["es_basis"], row["es_basis"]))}
{esc(row["specification_reference"])}<br>
Report date: {esc(row["report_date"])}<br>
ES: {esc(ES_STATES.get(row["es_state"], row["es_state"]))}
{esc(row["es_detail"])}<br>
Cyber: {esc(CYBER_PCC_STATES.get(row["cyber_pcc_state"], row["cyber_pcc_state"]))}
{esc(row["cyber_compliance_status"])} {esc(row["cyber_foreseeable_risk"])}
{esc(row["cyber_mitigation"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(progress_es_metrics_standing(row))}</strong></p>
<form method='post' action='/progress-es-metrics/{row["id"]}/correct'>
<div class='grid'>
<div><label>ES state *</label>
<select name='es_state' required>
<option value=''>choose</option>{_options(ES_STATES)}
</select></div>
<div><label>Metrics detail</label>
<input name='es_detail'></div>
<div><label>Cyber in PCC *</label>
<select name='cyber_pcc_state' required>
<option value=''>choose</option>{_options(CYBER_PCC_STATES)}
</select></div>
<div><label>Compliance status</label>
<input name='cyber_compliance_status'></div>
<div><label>Foreseeable risk</label>
<input name='cyber_foreseeable_risk'></div>
<div><label>Mitigation</label>
<input name='cyber_mitigation'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct states</button></form>
<form method='post' action='/progress-es-metrics/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_progress_es_metrics(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_progress_es_metrics(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/progress-es-metrics")
        self.store.audit(contract_id, "progress_es_metrics", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/progress-es-metrics")

    def progress_es_metrics_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_progress_es_metrics(entry_id)
        if not row:
            return error_page(["progress ES metrics entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_progress_es_metrics(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_progress_es_metrics_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown progress ES metrics action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/progress-es-metrics")
        self.store.audit(row["contract_id"], f"progress_es_metrics_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/progress-es-metrics")

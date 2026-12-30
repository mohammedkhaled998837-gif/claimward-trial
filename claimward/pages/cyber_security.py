"""Cyber security measures register page (SPD GCC 66.1)."""

from __future__ import annotations

from typing import Any

from ..store_cyber_security import (
    CONTROL_AREAS,
    ENTRY_FIELDS,
    MEASURE_KINDS,
    PARTY_KINDS,
    STAGES,
    THREATS,
    cyber_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _select(name: str, label: str, choices: dict[str, str]) -> str:
    return (
        f"<div><label>{esc(label)} *</label>"
        f"<select name='{name}' required>"
        f"<option value=''>choose</option>{_options(choices)}"
        "</select></div>"
    )


class CyberSecurityMixin(PageHost):
    def cyber_security_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_cyber_security(contract_id)
        totals = self.store.cyber_security_totals(contract_id)
        blocks = [self._cyber_block(row) for row in rows]
        body = f"""
<h1>Cyber security measures</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Pursuant to the PCC, the Contractor — including its
Subcontractors, suppliers and manufacturers — shall take all
technical and organizational measures necessary to protect the
information technology systems and data used in connection with
the Contract, and shall use all reasonable endeavours to
establish, maintain, implement and comply with reasonable
information technology, information security, cyber security and
data protection controls, policies and procedures, including
oversight, access controls, encryption, technological and
physical safeguards, and business continuity, disaster recovery
and security plans, designed to protect against intrusion,
destruction, loss, distribution, unauthorized use or access,
disruption, seizure, alteration or any other interference or
misuse (GCC 66.1). Each measure is recorded with its party, kind,
control area, stage and stage date, threat and PCC reference, and
nothing is guessed.
Source: World Bank SPD Small Works GCC 66.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Contractor</th>
<th>Subcontractor</th><th>Supplier</th>
<th>Manufacturer</th><th>Technical</th>
<th>Organizational</th><th>Areas covered</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["contractor"]}</td>
<td class='num'>{totals["subcontractor"]}</td>
<td class='num'>{totals["supplier"]}</td>
<td class='num'>{totals["manufacturer"]}</td>
<td class='num'>{totals["technical"]}</td>
<td class='num'>{totals["organizational"]}</td>
<td class='num'>{totals["areas_covered"]} / {totals["areas_listed"]}</td></tr></table></div>
{"".join(blocks) or "<p>no cyber security measures yet.</p>"}
<div class='card'><h2>New measure</h2>
<form method='post' action='/contracts/{contract_id}/cyber-security'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
{_select("party_kind", "Party kind", PARTY_KINDS)}
<div><label>Party name *</label><input name='party_name' required></div>
<div><label>System or data *</label>
<input name='system_or_data' required></div>
{_select("measure_kind", "Measure kind", MEASURE_KINDS)}
{_select("control_area", "Control area", CONTROL_AREAS)}
<div><label>Other area name</label>
<input name='other_area_name'></div>
{_select("stage", "Stage", STAGES)}
<div><label>Stage date *</label>
<input name='stage_date' type='date' required></div>
{_select("threat", "Threat", THREATS)}
<div><label>PCC reference *</label>
<input name='pcc_reference' required></div>
<div><label>Description *</label><input name='description' required></div>
</div>
<button>Record measure</button></form></div>"""
        return page("Cyber security measures", body)

    def _cyber_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with reason" if action_name == "cancel" else "Restore entry with reason"
        return f"""
<div class='card'><h2>Measure {esc(row["reference"])} — {esc(row["party_name"])}</h2>
<p>{esc(row["system_or_data"])} | {esc(row["description"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(cyber_standing(row))}</strong></p>
<form method='post' action='/cyber-security/{row["id"]}/correct'>
<div class='grid'>
{_select("stage", "Stage", STAGES)}
<div><label>Stage date *</label>
<input name='stage_date' type='date' required></div>
<div><label>Description *</label><input name='description' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct stage</button></form>
<form method='post' action='/cyber-security/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_cyber_security(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_cyber_security(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/cyber-security")
        self.store.audit(contract_id, "cyber_security", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/cyber-security")

    def cyber_security_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_cyber_security(entry_id)
        if not row:
            return error_page(["cyber security entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("stage", "stage_date", "description", "reason")}
                self.store.correct_cyber_security(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_cyber_security_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown cyber security action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/cyber-security")
        self.store.audit(row["contract_id"], f"cyber_security_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/cyber-security")

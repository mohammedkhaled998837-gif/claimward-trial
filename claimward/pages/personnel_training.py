"""Training of Contractor's Personnel page (SPD GCC 9.4.20)."""

from __future__ import annotations

from typing import Any

from ..store_personnel_training import (
    AUDIENCES,
    BASES,
    ENTRY_FIELDS,
    TRAINING_KINDS,
    personnel_training_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = ("provided_date", "attendees", "reason")


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class PersonnelTrainingMixin(PageHost):
    def personnel_training_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_personnel_training(contract_id)
        totals = self.store.personnel_training_totals(contract_id)
        blocks = [self._personnel_training_block(row) for row in rows]
        body = f"""
<h1>Training of Contractor's Personnel</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor provides appropriate training to relevant
personnel on the environmental and social aspects of the
contract, including appropriate awareness-raising on the
prohibition of SEA and SH, and the health and safety training
referred to in GCC 18.2; as stated in the Specification or as
instructed by the Project Manager, provides opportunities for
relevant personnel to be trained on the environmental and
social aspects by the Employer's Personnel; and provides
training on SEA and SH, including its prevention, to any
person who has a supervisory role over other personnel
(GCC 9.4.20). The kind and audience are chosen explicitly and
there is no default, supervisor training for a non-supervisor
audience is rejected, the basis for training by the
Employer's Personnel and its reference are required and are
rejected for other kinds, and the provided date and the
number of attendees are given together or both are absent
(awaiting provision). Source: World Bank SPD
Small Works GCC 9.4.20
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Provided</th>
<th>Awaiting</th><th>Attendees</th>
<th>ES aspects</th>
<th>SEA/SH for supervisors</th><th>Employer personnel</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["provided"]}</td>
<td class='num'>{totals["awaiting"]}</td>
<td class='num'>{totals["attendees"]}</td>
<td class='num'>{totals["es_aspects"]}</td>
<td class='num'>{totals["sea_sh_supervisors"]}</td>
<td class='num'>{totals["employer_personnel"]}</td></tr></table></div>
{"".join(blocks) or "<p>no personnel training entries yet.</p>"}
<div class='card'><h2>New training entry</h2>
<form method='post' action='/contracts/{contract_id}/personnel-training'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Training kind *</label>
<select name='training_kind' required><option value=''>— Choose —</option>
{_options(TRAINING_KINDS)}</select></div>
<div><label>Audience *</label>
<select name='audience' required><option value=''>— Choose —</option>
{_options(AUDIENCES)}</select></div>
<div><label>Topic *</label><input name='topic' required></div>
<div><label>Trainer *</label><input name='trainer' required></div>
<div><label>Scheduled date *</label>
<input name='scheduled_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Basis (training by the Employer's Personnel only)</label>
<select name='basis'><option value=''>—</option>{_options(BASES)}</select></div>
<div><label>Basis reference</label><input name='basis_reference'></div>
<div><label>Provided date</label>
<input name='provided_date' placeholder='YYYY-MM-DD'></div>
<div><label>Attendees</label><input name='attendees'></div>
</div>
<button>Record training</button></form></div>"""
        return page("Training of Contractor's Personnel", body)

    def _personnel_training_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        basis = (
            f" | Basis: {esc(BASES.get(row['basis'], row['basis']))} {esc(row['basis_reference'])}"
            if row["basis"]
            else ""
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["topic"])}</h2>
<p>{esc(TRAINING_KINDS.get(row["training_kind"], row["training_kind"]))}<br>
Audience: {esc(AUDIENCES.get(row["audience"], row["audience"]))} |
Trainer: {esc(row["trainer"])} | Scheduled {esc(row["scheduled_date"])}{basis}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(personnel_training_standing(row))}</strong></p>
<form method='post' action='/personnel-training/{row["id"]}/correct'>
<div class='grid'>
<div><label>Provided date</label>
<input name='provided_date' placeholder='YYYY-MM-DD'></div>
<div><label>Attendees</label><input name='attendees'></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct provision</button></form>
<form method='post' action='/personnel-training/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_personnel_training(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_personnel_training(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/personnel-training")
        self.store.audit(contract_id, "personnel_training", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/personnel-training")

    def personnel_training_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_personnel_training(entry_id)
        if not row:
            return error_page(["personnel training entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_personnel_training(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_personnel_training_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown personnel training action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/personnel-training")
        self.store.audit(row["contract_id"], f"personnel_training_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/personnel-training")

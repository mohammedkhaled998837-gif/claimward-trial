"""Foreign personnel register page (SPD GCC 9.4.3)."""

from __future__ import annotations

from typing import Any

from ..store_foreign_personnel import (
    ASSISTANCE_STATES,
    DOCUMENT_STATES,
    foreign_personnel_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_DOCUMENT_FIELDS = tuple(
    f"{prefix}_{suffix}"
    for prefix in ("visa", "permit")
    for suffix in ("state", "number", "issued", "expiry", "applied")
)
_FIELDS = (
    "reference",
    "person_name",
    "home_country",
    "role",
    "necessity",
    "law_reference",
    "start_date",
    "end_date",
    *_DOCUMENT_FIELDS,
    "assistance_state",
    "assistance_requested",
    "assistance_given",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _document_inputs(prefix: str, english: str) -> str:
    return f"""
<div><label>{english} state *</label>
<select name='{prefix}_state' required>
<option value=''>choose</option>{_options(DOCUMENT_STATES)}
</select></div>
<div><label>{english} number</label>
<input name='{prefix}_number'></div>
<div><label>{english} issued</label>
<input name='{prefix}_issued' type='date'></div>
<div><label>{english} expiry</label>
<input name='{prefix}_expiry' type='date'></div>
<div><label>{english} applied</label>
<input name='{prefix}_applied' type='date'></div>"""


def _assistance_inputs() -> str:
    return f"""
<div><label>Employer assistance *</label>
<select name='assistance_state' required>
<option value=''>choose</option>{_options(ASSISTANCE_STATES)}
</select></div>
<div><label>Assistance requested</label>
<input name='assistance_requested' type='date'></div>
<div><label>Assistance given</label>
<input name='assistance_given' type='date'></div>"""


class ForeignPersonnelMixin(PageHost):
    def foreign_personnel_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        as_of = str(query.get("as_of") or "").strip()
        rows = self.store.list_foreign_personnel(contract_id)
        totals = self.store.foreign_personnel_totals(contract_id)
        blocks = [self._foreign_block(row, as_of) for row in rows]
        body = f"""
<h1>Foreign personnel</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor may bring into the Country foreign personnel who
are necessary for the execution of the Works to the extent allowed
by the applicable Laws, and shall ensure that they have the required
residence visas and work permits. The Employer shall, if the
Contractor requests, use its best endeavours in a timely and
expeditious manner to assist in obtaining any permission required
for bringing in the Contractor's personnel. Why the person is
necessary and the law reference are written as they are and no law
is invented, the visa and permit states are chosen explicitly with
no default, and expiry of any document is judged only at a chosen
as-of date.
Source: World Bank SPD Small Works GCC 9.4.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<form method='get' action='/contracts/{contract_id}/foreign-personnel'>
<label>As-of date</label>
<input name='as_of' type='date' value='{esc(as_of)}'>
<button class='secondary'>Show</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Visa issued</th>
<th>Visa not yet</th><th>Permit issued</th>
<th>Permit applied</th>
<th>Permit not yet</th>
<th>Both in place</th>
<th>Assistance requested</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["visa_issued"]}</td>
<td class='num'>{totals["visa_not_yet"]}</td>
<td class='num'>{totals["permit_issued"]}</td>
<td class='num'>{totals["permit_applied"]}</td>
<td class='num'>{totals["permit_not_yet"]}</td>
<td class='num'>{totals["both_in_place"]}</td>
<td class='num'>{totals["assistance_requested"]}</td></tr></table></div>
{"".join(blocks) or "<p>no foreign personnel yet.</p>"}
<div class='card'><h2>New foreign person</h2>
<form method='post' action='/contracts/{contract_id}/foreign-personnel'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Person name *</label><input name='person_name' required></div>
<div><label>Home country *</label><input name='home_country' required></div>
<div><label>Role *</label><input name='role' required></div>
<div><label>Why necessary *</label>
<input name='necessity' required></div>
<div><label>Applicable-law reference *</label>
<input name='law_reference' required></div>
<div><label>Start date *</label>
<input name='start_date' type='date' required></div>
<div><label>End date</label>
<input name='end_date' type='date'></div>
{_document_inputs("visa", "Residence visa")}
{_document_inputs("permit", "Work permit")}
{_assistance_inputs()}
</div>
<button>Record person</button></form></div>"""
        return page("Foreign personnel", body)

    def _foreign_block(self, row: dict[str, Any], as_of: str) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["person_name"])}</h2>
<p>{esc(row["home_country"])} | {esc(row["role"])}<br>
Necessary: {esc(row["necessity"])}<br>
Law: {esc(row["law_reference"])}<br>
From: {esc(row["start_date"])} | To:
{esc(row["end_date"] or "-")}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(foreign_personnel_standing(row, as_of))}</strong></p>
<form method='post' action='/foreign-personnel/{row["id"]}/correct'>
<div class='grid'>
{_document_inputs("visa", "Residence visa")}
{_document_inputs("permit", "Work permit")}
{_assistance_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct documents</button></form>
<form method='post' action='/foreign-personnel/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_foreign_personnel(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_foreign_personnel(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/foreign-personnel")
        self.store.audit(contract_id, "foreign_personnel", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/foreign-personnel")

    def foreign_personnel_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_foreign_personnel(entry_id)
        if not row:
            return error_page(["foreign personnel entry not found"], status=404)
        try:
            if action == "correct":
                fields = {
                    k: _first(form, k)
                    for k in (
                        *_DOCUMENT_FIELDS,
                        "assistance_state",
                        "assistance_requested",
                        "assistance_given",
                        "reason",
                    )
                }
                self.store.correct_foreign_personnel(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_foreign_personnel_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown foreign personnel action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/foreign-personnel")
        self.store.audit(row["contract_id"], f"foreign_personnel_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/foreign-personnel")

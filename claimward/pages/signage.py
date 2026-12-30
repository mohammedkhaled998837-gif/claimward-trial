"""Signage register page (SPD GCC 15.3)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_signage import BASES, ENTRY_FIELDS, LOCATION_KINDS, POSTER_KINDS, SIGNAGE_KINDS, signage_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class SignageMixin(PageHost):
    def signage_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(self.store, contract_id, query, "signage", parse=True)
        if error is not None:
            return error
        rows = self.store.list_signage(contract_id)
        totals = self.store.signage_totals(contract_id)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge the age of a sign "
                "standing with no basis; without one, the posted "
                "date is named with no day-count judgement.</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        blocks = [self._signage_block(row, as_of) for row in rows]
        body = f"""
<h1>Signage</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall not post, and shall ensure that
Subcontractors, suppliers, manufacturers and the Contractor's
Personnel do not post, any signage on the Site or in any
other place where the Works will be carried out, except
signage required under the Contract (including by the Laws
of the Country) or approved by the Employer; signage
includes flags, billboards, advertising materials and any
other similar item separately posted on the Site (GCC 15.3).
Record here every standing sign: who posted it, its kind,
its location, its explicitly chosen basis, the basis
reference and the posted date; a sign with no basis is named
prohibited and its age is judged only at a chosen as-of
date, and employer approval or removal is recorded when it
happens.
Source: World Bank SPD Small Works GCC 15.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/signage'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>With basis</th><th>Without basis</th>
<th>Removed</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["with_basis"]}</td>
<td class='num'>{totals["without_basis"]}</td>
<td class='num'>{totals["removed"]}</td></tr></table></div>
{"".join(blocks) or "<p>no signage recorded yet.</p>"}
<div class='card'><h2>New signage</h2>
<form method='post' action='/contracts/{contract_id}/signage'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Poster *</label>
<select name='poster_kind' required>
<option value=''>choose</option>
<option value='contractor'>contractor</option>
<option value='subcontractor'>subcontractor</option>
<option value='supplier'>supplier</option>
<option value='manufacturer'>manufacturer</option>
<option value='personnel'>contractor's personnel</option>
</select></div>
<div><label>Poster name *</label><input name='poster_name' required></div>
<div><label>Signage kind *</label>
<select name='signage_kind' required>
<option value=''>choose</option>
<option value='flag'>flag</option>
<option value='billboard'>billboard</option>
<option value='advertising'>advertising material</option>
<option value='other'>other similar item</option>
</select></div>
<div><label>Other kind name</label><input name='other_kind_name'></div>
<div><label>Location kind *</label>
<select name='location_kind' required>
<option value=''>choose</option>
<option value='site'>on the Site</option>
<option value='other_works_place'>other works place</option>
</select></div>
<div><label>Location *</label><input name='location' required></div>
<div><label>Basis *</label>
<select name='basis' required>
<option value=''>choose</option>
<option value='required_contract'>required under the Contract</option>
<option value='required_law'>required by the Laws of the Country</option>
<option value='employer_approved'>approved by the Employer</option>
<option value='no_basis'>no basis</option>
</select></div>
<div><label>Basis reference</label><input name='basis_reference'></div>
<div><label>Posted *</label>
<input name='posted_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Signage", body)

    def _signage_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = signage_standing(row, as_of)
        kind_label = SIGNAGE_KINDS[row["signage_kind"]]
        if row["other_kind_name"]:
            kind_label = f"{kind_label}: {row['other_kind_name']}"
        forms = []
        if row["removed_date"]:
            fact = f"Removed: {esc(row['removed_date'])}"
            forms.append(f"""
<form method='post' action='/signage/{row["id"]}/withdraw-removal'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw removal</button></form>""")
        else:
            fact = "still standing"
            forms.append(f"""
<form method='post' action='/signage/{row["id"]}/remove'>
<label>Removed *</label>
<input name='removed_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record removal</button></form>""")
        if row["basis"] == "no_basis" and not row["removed_date"]:
            forms.append(f"""
<form method='post' action='/signage/{row["id"]}/approve'>
<div class='grid'>
<div><label>Approval date *</label>
<input name='approval_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>Approval reference *</label>
<input name='approval_reference' required></div>
</div>
<button class='secondary'>Record employer approval</button></form>""")
        if row["basis"] == "employer_approved":
            forms.append(f"""
<form method='post' action='/signage/{row["id"]}/withdraw-approval'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw approval</button></form>""")
        forms.append(f"""
<form method='post' action='/signage/{row["id"]}/correct'>
<div class='grid'>
<div><label>Location *</label><input name='location' value='{esc(row["location"])}' required></div>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct location &amp; description</button></form>""")
        return f"""
<div class='card'><h2>Signage {esc(row["reference"])}</h2>
<p>{esc(kind_label)} | {esc(POSTER_KINDS[row["poster_kind"]])}:
{esc(row["poster_name"])}<br>
{esc(LOCATION_KINDS[row["location_kind"]])}: {esc(row["location"])}<br>
Basis: {esc(BASES[row["basis"]])}
{esc(row["basis_reference"] or "")}<br>
Posted: {esc(row["posted_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
{fact}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("signage", row, forms, "Cancel entry", "Restore entry")}"""

    def create_signage(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_signage(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/signage")
        self.store.audit(contract_id, "signage", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/signage")

    def signage_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_signage(entry_id)
        if not row:
            return error_page(["signage entry not found"], status=404)
        try:
            if action == "approve":
                fields = {k: _first(form, k) for k in ("approval_date", "approval_reference")}
                self.store.approve_signage(entry_id, fields)
            elif action == "withdraw-approval":
                self.store.withdraw_signage_approval(entry_id, _first(form, "reason"))
            elif action == "remove":
                self.store.remove_signage(entry_id, {"removed_date": _first(form, "removed_date")})
            elif action == "withdraw-removal":
                self.store.withdraw_signage_removal(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("location", "description", "reason")}
                self.store.correct_signage(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_signage_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown signage action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/signage")
        self.store.audit(row["contract_id"], f"signage_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/signage")

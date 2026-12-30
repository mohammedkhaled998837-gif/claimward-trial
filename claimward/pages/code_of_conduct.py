"""Code of conduct register page (SPD GCC 28.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_code_of_conduct import ENTRY_FIELDS, KINDS, code_of_conduct_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class CodeOfConductMixin(PageHost):
    def code_of_conduct_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "code-of-conduct", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_code_of_conduct_records(contract_id)
        totals = self.store.code_of_conduct_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>Choose an as_of date to judge the age of an "
                "awaited signature; without one, the awareness "
                "date is named with no day-count judgement.</p>"
            )
        else:
            as_of_note = f"<p>judged at {as_of.isoformat()}.</p>"
        blocks = [self._code_of_conduct_block(row, as_of) for row in rows]
        body = f"""
<h1>Code of conduct</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor has a Code of Conduct for its Personnel and
takes all necessary measures so each person knows it,
including the prohibited behaviors, and understands the
consequences, gives instructions and documentation the person
can understand and seeks the person's signature acknowledging
receipt, displays the code visibly in multiple locations on
Site and anywhere the Works are carried out and also outside
Site in places the local community and project affected
people can reach, in languages the Contractor's Personnel,
the Employer's personnel and the local community understand;
and the Management Strategy and Implementation Plans include
processes to verify compliance (GCC 28.1). Record each event
here: personnel made aware, a visible display, or a
compliance verification, with its explicitly chosen kind,
subject, language and date, and then the signature when it
is obtained; a signature belongs to an awareness entry only,
and an unsigned entry is named awaiting signature and its
age is judged only at a chosen as-of date.
Source: World Bank SPD Small Works GCC 28.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Have a Code of Conduct for the Contractor's Personnel,
make each person aware of it including prohibited behaviors
and consequences, provide understandable instructions and
documentation and seek the person's signature acknowledging
receipt, display it visibly in multiple locations on Site,
where Works are carried out, and outside Site where the
local community and project affected people can reach it,
in comprehensible languages, and verify compliance through
the Management Strategy and Implementation Plans.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/code-of-conduct'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show at date</button></form>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th>
<th>Awareness</th><th>Displays</th>
<th>Verifications</th><th>Signed</th>
<th>Awaiting signature</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["awareness"]}</td>
<td class='num'>{totals["displays"]}</td>
<td class='num'>{totals["verifications"]}</td>
<td class='num'>{totals["signed"]}</td>
<td class='num'>{totals["awaiting_signature"]}</td></tr></table></div>
{"".join(blocks) or "<p>no code of conduct records yet.</p>"}
<div class='card'><h2>New code of conduct record</h2>
<form method='post' action='/contracts/{contract_id}/code-of-conduct'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='personnel_awareness'>personnel made aware</option>
<option value='display'>visibly displayed</option>
<option value='compliance_verification'>compliance verification</option>
</select></div>
<div><label>Subject *</label><input name='subject' required></div>
<div><label>Language *</label><input name='language' required></div>
<div><label>Date *</label>
<input name='event_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Code of conduct", body)

    def _code_of_conduct_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = code_of_conduct_standing(row, as_of)
        forms = []
        if row["kind"] == "personnel_awareness":
            if row["signed_date"]:
                fact = f"Signature: {esc(row['signed_date'])}"
                forms.append(f"""
<form method='post' action='/code-of-conduct/{row["id"]}/withdraw-signature'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw signature</button></form>""")
            else:
                fact = "no signature yet"
                forms.append(f"""
<form method='post' action='/code-of-conduct/{row["id"]}/sign'>
<label>Signed *</label>
<input name='signed_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required>
<button class='secondary'>Record signature</button></form>""")
        else:
            fact = "signature belongs to awareness entries"
        forms.append(f"""
<form method='post' action='/code-of-conduct/{row["id"]}/correct'>
<div class='grid'>
<div><label>Subject *</label><input name='subject' value='{esc(row["subject"])}' required></div>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct subject &amp; description</button></form>""")
        return f"""
<div class='card'><h2>Code of conduct {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(row["subject"])} |
{esc(row["language"])}<br>
Date: {esc(row["event_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Description: {esc(row["description"])}<br>
{fact}<br>
Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("code-of-conduct", row, forms, "Cancel entry", "Restore entry")}"""

    def create_code_of_conduct_record(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_code_of_conduct_record(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/code-of-conduct")
        self.store.audit(contract_id, "code_of_conduct_record", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/code-of-conduct")

    def code_of_conduct_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_code_of_conduct_record(entry_id)
        if not row:
            return error_page(["code of conduct entry not found"], status=404)
        try:
            if action == "sign":
                self.store.record_code_of_conduct_signature(entry_id, {"signed_date": _first(form, "signed_date")})
            elif action == "withdraw-signature":
                self.store.withdraw_code_of_conduct_signature(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("subject", "description", "reason")}
                self.store.correct_code_of_conduct_record(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_code_of_conduct_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown code of conduct action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/code-of-conduct")
        self.store.audit(row["contract_id"], f"code_of_conduct_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/code-of-conduct")

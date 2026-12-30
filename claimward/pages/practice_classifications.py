"""Practice classification page (Appendix A 2.2(a))."""

from __future__ import annotations

from typing import Any

from ..store_practice_classifications import practice_classification_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "classified_on",
    "party",
    "conduct",
    "practice",
    "obstructive_form",
    "outcome",
    "meets_basis",
    "not_meet_basis",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _entry_inputs() -> str:
    return """
<div><label>Classified on *</label>
<input name='classified_on' required></div>
<div><label>Party *</label>
<input name='party' required></div>
<div><label>Conduct as typed *</label>
<input name='conduct' required></div>
<div><label>Practice *</label>
<select name='practice' required>
<option value=''>choose</option>
<option value='corrupt'>corrupt 2.2(a)(i)</option>
<option value='fraudulent'>fraudulent 2.2(a)(ii)</option>
<option value='collusive'>collusive 2.2(a)(iii)</option>
<option value='coercive'>coercive 2.2(a)(iv)</option>
<option value='obstructive'>obstructive 2.2(a)(v)</option>
</select></div>
<div><label>Obstructive form</label>
<select name='obstructive_form'>
<option value=''>choose (obstructive only)</option>
<option value='investigation_impeding'>(a) investigation/disclosure</option>
<option value='audit_impeding'>(b) inspection/audit 2.2(e)</option>
</select></div>
<div><label>Outcome *</label>
<select name='outcome' required>
<option value=''>choose</option>
<option value='meets_definition'>meets definition</option>
<option value='does_not_meet'>does not meet</option>
</select></div>
<div><label>Meets basis</label>
<input name='meets_basis'></div>
<div><label>Does-not-meet basis</label>
<input name='not_meet_basis'></div>"""


class PracticeClassificationsMixin(PageHost):
    def practice_classifications_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_practice_classifications(contract_id)
        totals = self.store.practice_classification_totals(contract_id)
        blocks = [self._practice_classification_block(row) for row in rows]
        body = f"""
<h1>Practice classification</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Bank defines corrupt, fraudulent, collusive, coercive
and obstructive practices (Appendix A 2.2(a)(i)–(v)), and
obstructive practice is either (a) destroying, falsifying,
altering or concealing evidence, or false statements, or
threatening, harassing or intimidating, to impede an
investigation or disclosure, or (b) acts intended to materially
impede the Bank's inspection and audit rights 2.2(e). Each
record classifies one item of conduct: the reference, date,
party and conduct as typed. Practice and outcome are explicit
with no default, the obstructive form is for obstructive
practice only, and the other state's fields are rejected.
Source: World Bank SPD Small Works Appendix A 2.2(a)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Standing</th><th>Meets</th>
<th>Does not meet</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["meets_definition"]}</td>
<td class='num'>{totals["does_not_meet"]}</td></tr></table></div>
{"".join(blocks) or "<p>no practice classifications yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/practice-classifications'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
{_entry_inputs()}
</div>
<button>Record classification</button></form></div>"""
        return page("Practice classification", body)

    def _practice_classification_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry" if action_name == "cancel" else "Restore entry"
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>Classified on: {esc(row["classified_on"])}<br>
Status: <strong>{esc(row["status"])}</strong><br>
Standing: <strong>{esc(practice_classification_standing(row))}</strong></p>
<form method='post' action='/practice-classifications/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct classification</button></form>
<form method='post' action='/practice-classifications/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_practice_classification(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_practice_classification(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/practice-classifications")
        self.store.audit(contract_id, "practice_classification", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/practice-classifications")

    def practice_classification_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_practice_classification(entry_id)
        if not row:
            return error_page(["Practice classification entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_practice_classification(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_practice_classification_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown practice classification action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/practice-classifications")
        self.store.audit(row["contract_id"], f"practice_classification_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/practice-classifications")
